#!/usr/bin/env python3
"""Layout and accessibility checks for a Power BI report saved as PBIR (the folder format of a .pbip project).

Usage:
    python layout_check.py <Report folder> [--format md|json] [--fail-on error|warning]

It reads every page.json and visual.json and looks at geometry (overlaps, off-canvas, near-miss alignment, uneven
gaps, tiny charts), clutter (too many visuals or slicers) and accessibility (alt text, default titles, small text).
Shapes, text boxes, images, buttons and navigators count as decoration, so a chart sitting on a background shape is
not an overlap. Rule IDs are explained in references/rules.md.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}
DECORATION = {"shape", "basicShape", "textbox", "image", "actionButton", "pageNavigator", "bookmarkNavigator"}
SLICERS = {"slicer", "advancedSlicerVisual", "listSlicer", "textSlicer"}
CARDS = {"card", "cardVisual", "multiRowCard", "kpi"}
MAX_VISUALS, MAX_SLICERS = 15, 4
MIN_CHART_W, MIN_CHART_H = 200, 150
NEAR_MISS = range(1, 5)          # edges 1-4 px apart were almost certainly meant to line up
GAP_SPREAD = 8                   # px of variation allowed between gaps in one row


@dataclass
class Finding:
    rule: str
    severity: str
    page: str
    object: str
    message: str


@dataclass
class Visual:
    name: str
    vtype: str
    x: float
    y: float
    w: float
    h: float
    alt_text: str
    title_shown: bool
    title_text: str
    font_sizes: list[float]

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def is_data(self):
        return self.vtype not in DECORATION

    def label(self):
        return f"{self.vtype} '{self.title_text}'" if self.title_text else f"{self.vtype} ({self.name[:8]})"


def literal(obj, *path):
    for key in path:
        if isinstance(obj, list):
            obj = obj[0] if obj else None
        if not isinstance(obj, dict):
            return None
        obj = obj.get(key)
    if isinstance(obj, dict) and "expr" in obj:
        value = obj["expr"].get("Literal", {}).get("Value")
        if isinstance(value, str) and value.startswith("'") and value.endswith("'"):
            return value[1:-1]
        return value
    return obj


def load_visual(path: Path) -> Visual | None:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if "visual" not in data:
        return None                      # visual groups have no geometry of their own to judge
    pos = data.get("position", {})
    vco = data["visual"].get("visualContainerObjects", {})
    title_show = literal(vco, "title", "properties", "show")
    font_sizes = [float(m) for m in re.findall(r'"fontSize":\s*"(\d+(?:\.\d+)?)px"', path.read_text(encoding="utf-8-sig"))]
    return Visual(name=data.get("name", path.parent.name), vtype=data["visual"].get("visualType", "?"),
                  x=pos.get("x", 0), y=pos.get("y", 0), w=pos.get("width", 0), h=pos.get("height", 0),
                  alt_text=literal(vco, "general", "properties", "altText") or "",
                  title_shown=title_show != "false", title_text=literal(vco, "title", "properties", "text") or "",
                  font_sizes=font_sizes)


def overlap(a: Visual, b: Visual) -> float:
    w = min(a.right, b.right) - max(a.x, b.x)
    h = min(a.bottom, b.bottom) - max(a.y, b.y)
    return w * h if w > 0 and h > 0 else 0.0


def contains(outer: Visual, inner: Visual) -> bool:
    return outer.x <= inner.x and outer.y <= inner.y and outer.right >= inner.right and outer.bottom >= inner.bottom


def check_page(page_name: str, width: float, height: float, visuals: list[Visual]) -> list[Finding]:
    out: list[Finding] = []
    data = [v for v in visuals if v.is_data]
    # a visual drawn inside another data visual (a chip on a card) is part of it, not a neighbour
    top_level = [v for v in data if not any(o is not v and contains(o, v) for o in data)]

    for i, a in enumerate(data):
        for b in data[i + 1:]:
            area = overlap(a, b)
            if area > 0 and not contains(a, b) and not contains(b, a):
                out.append(Finding("LAY001", "warning", page_name, f"{a.label()} / {b.label()}",
                                   f"These two visuals overlap by {area:,.0f} px². One will hide part of the other, "
                                   "and click targets get confusing."))

    for v in visuals:
        if v.x < 0 or v.y < 0 or v.right > width + 0.5 or v.bottom > height + 0.5:
            out.append(Finding("LAY002", "error", page_name, v.label(),
                               f"Visual runs off the {width:.0f} x {height:.0f} page (it ends at {v.right:.0f}, {v.bottom:.0f}). "
                               "Part of it will be cut off for viewers."))

    seen = set()
    for i, a in enumerate(top_level):
        for b in top_level[i + 1:]:
            for edge, va, vb in (("left", a.x, b.x), ("top", a.y, b.y)):
                diff = abs(va - vb)
                key = (edge, min(va, vb), max(va, vb))
                if round(diff) in NEAR_MISS and key not in seen:
                    seen.add(key)
                    out.append(Finding("LAY003", "info", page_name, f"{a.label()} / {b.label()}",
                                       f"{edge.capitalize()} edges are {diff:.0f} px apart ({va:.0f} vs {vb:.0f}). "
                                       "That looks like a near miss; snap them to the same value."))

    rows: list[list[Visual]] = []
    for v in sorted(top_level, key=lambda v: (v.y, v.x)):
        for row in rows:
            ref = row[0]
            shared = min(ref.bottom, v.bottom) - max(ref.y, v.y)
            if shared > 0.5 * min(ref.h, v.h):
                row.append(v)
                break
        else:
            rows.append([v])
    gaps = []
    for row in rows:
        row.sort(key=lambda v: v.x)
        gaps += [round(b.x - a.right) for a, b in zip(row, row[1:]) if b.x - a.right >= 0]
    if len(gaps) >= 2 and max(gaps) - min(gaps) > GAP_SPREAD:
        out.append(Finding("LAY004", "info", page_name, "page",
                           f"Gaps between side-by-side visuals vary from {min(gaps)} to {max(gaps)} px. "
                           "Pick one gutter and use it everywhere."))

    for v in data:
        if not v.alt_text:
            reads_itself = v.vtype in SLICERS | CARDS   # screen readers read a slicer header or a card value
            out.append(Finding("LAY005", "info" if reads_itself else "warning", page_name, v.label(),
                               "No alt text. Screen readers announce only the visual type; say what the visual shows."))
        if v.vtype not in SLICERS | CARDS and v.title_shown and not v.title_text:
            out.append(Finding("LAY006", "info", page_name, v.label(),
                               "Title is the auto-generated one (field names). Write a title that says what the chart answers."))
        if v.vtype not in SLICERS | CARDS and (v.w < MIN_CHART_W or v.h < MIN_CHART_H):
            out.append(Finding("LAY009", "warning", page_name, v.label(),
                               f"Only {v.w:.0f} x {v.h:.0f} px. Axis labels and data labels will be cramped or dropped."))

    charts = [v for v in top_level if v.vtype not in SLICERS]
    if len(charts) > MAX_VISUALS:
        out.append(Finding("LAY007", "warning", page_name, "page",
                           f"{len(charts)} visuals on one page. Each one is a separate query and more to read; "
                           "split the page or drop the weakest visuals."))
    slicers = [v for v in data if v.vtype in SLICERS]
    if len(slicers) > MAX_SLICERS:
        out.append(Finding("LAY008", "info", page_name, "page",
                           f"{len(slicers)} slicers on the page. Keep the two or three most used and move the rest to "
                           "the filter pane or a collapsible panel."))

    for v in visuals:
        small = [s for s in v.font_sizes if s < 11]
        if v.vtype == "textbox" and small:
            out.append(Finding("LAY010", "info", page_name, v.label(),
                               f"Text at {min(small):g}px is hard to read on a laptop screen. Use 11px (8pt) or larger."))
    return out


def check_report(report: Path) -> tuple[list[Finding], int]:
    definition = report / "definition" if (report / "definition").is_dir() else report
    pages_dir = definition / "pages"
    if not pages_dir.is_dir():
        raise FileNotFoundError(f"No PBIR pages folder under {report}")
    findings, count = [], 0
    for page_file in sorted(pages_dir.glob("*/page.json")):
        page = json.loads(page_file.read_text(encoding="utf-8-sig"))
        if page.get("visibility") == "HiddenInViewMode" and page.get("pageBinding", {}).get("type") == "Tooltip":
            continue
        visuals = [v for v in (load_visual(p) for p in sorted(page_file.parent.glob("visuals/*/visual.json"))) if v]
        count += 1
        findings += check_page(page.get("displayName", page_file.parent.name), page.get("width", 1280),
                               page.get("height", 720), visuals)
    findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.page, f.rule, f.object))
    return findings, count


def to_markdown(report: Path, findings: list[Finding], pages: int) -> str:
    counts = {s: sum(1 for f in findings if f.severity == s) for s in SEVERITY_ORDER}
    lines = [f"# Layout check: {report.name}", "",
             f"{pages} page(s) checked. Errors: {counts['error']}, warnings: {counts['warning']}, info: {counts['info']}.", ""]
    if not findings:
        lines.append("No findings.")
    else:
        lines += ["| Severity | Rule | Page | Object | Finding |", "|---|---|---|---|---|"]
        lines += [f"| {f.severity} | {f.rule} | {f.page} | {f.object} | {f.message} |" for f in findings]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", help="the .Report folder of a PBIP project")
    parser.add_argument("--format", choices=["md", "json"], default="md")
    parser.add_argument("--fail-on", choices=["error", "warning"])
    args = parser.parse_args(argv)
    report = Path(args.report)
    findings, pages = check_report(report)
    if args.format == "json":
        print(json.dumps({"report": str(report), "pages": pages, "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(to_markdown(report, findings, pages))
    if args.fail_on:
        return 1 if any(SEVERITY_ORDER[f.severity] <= SEVERITY_ORDER[args.fail_on] for f in findings) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
