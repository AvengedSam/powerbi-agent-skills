#!/usr/bin/env python3
"""Layout, accessibility and hygiene checks for a Power BI report saved as PBIR (the .Report folder of a .pbip project).

Usage:
    python layout_check.py <Report folder> [--format md|json] [--fail-on error|warning]

It reads page.json, visual.json, report.json, the custom theme and, when the report points at a local semantic model,
the model's TMDL table names. Findings cover geometry (overlaps, off-page, near-miss alignment, gaps, cramped charts),
clutter (visuals, slicers, fields per visual, tall pages), accessibility (alt text, titles, small text, contrast,
tab order, red and green together, sort order), navigation (drillthrough and tooltip pages, hidden pages, slicer
positions, legends) and hygiene (fields missing from the model, show items with no data, off-theme colours, unused
custom visuals, report-level measures). Shapes, text boxes, images, buttons and navigators count as decoration, so a
chart sitting on a background shape is not an overlap. Rule IDs are explained in references/rules.md.
"""
from __future__ import annotations

import argparse
import colorsys
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}
DECORATION = {"shape", "basicShape", "textbox", "image", "actionButton", "pageNavigator", "bookmarkNavigator"}
SLICERS = {"slicer", "advancedSlicerVisual", "listSlicer", "textSlicer"}
CARDS = {"card", "cardVisual", "multiRowCard", "kpi", "gauge"}
TABLES = {"tableEx", "pivotTable", "table", "matrix"}
SORTABLE = {"barChart", "clusteredBarChart", "columnChart", "clusteredColumnChart", "stackedBarChart",
            "stackedColumnChart", "pieChart", "donutChart", "funnel", "treemap", "tableEx", "pivotTable"}
MULTI_SERIES = {"lineChart", "areaChart", "stackedAreaChart", "clusteredBarChart", "clusteredColumnChart", "barChart",
                "columnChart", "lineClusteredColumnComboChart", "lineStackedColumnComboChart", "hundredPercentStackedBarChart",
                "hundredPercentStackedColumnChart", "ribbonChart", "scatterChart"}
BUILT_IN_TYPES = DECORATION | SLICERS | CARDS | TABLES | SORTABLE | MULTI_SERIES | {
    "map", "filledMap", "azureMap", "shapeMap", "waterfallChart", "decompositionTreeVisual", "keyDriversVisual",
    "qnaVisual", "scriptVisual", "pythonVisual", "aiNarratives", "paginator", "rdlVisual"}
CHARTS = (SORTABLE | MULTI_SERIES | {"waterfallChart", "map", "filledMap", "shapeMap"}) - TABLES
MAX_VISUALS, MAX_SLICERS = 15, 4
MAX_CHART_FIELDS, MAX_TABLE_FIELDS = 6, 12
MIN_CHART_W, MIN_CHART_H = 200, 150
NEAR_MISS = range(1, 5)          # edges 1-4 px apart were almost certainly meant to line up
GAP_SPREAD = 8                   # px of variation allowed between gaps in one row
TALL_PAGE = 9 / 16 * 1.05        # height/width above this scrolls when fitted to width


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
    z: float = 0
    tab_order: float | None = None
    alt_text: str = ""
    title_shown: bool = True
    title_text: str = ""
    font_sizes: list[float] = field(default_factory=list)
    hidden: bool = False
    fields: list[tuple[str, str, str]] = field(default_factory=list)    # (role, entity, property)
    roles: dict[str, int] = field(default_factory=dict)
    show_all: bool = False
    has_sort: bool = False
    legend_off: bool = False
    colours: set[str] = field(default_factory=set)
    text_runs: list[tuple[str, float, bool]] = field(default_factory=list)  # (colour, px, bold)
    background: str | None = None
    link_type: str = ""
    link_target: str = ""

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


# ---------------------------------------------------------------- reading PBIR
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


def solid_literal(fill) -> str | None:
    """'#RRGGBB' from a {"solid": {"color": {"expr": {"Literal": ...}}}} fill, or None if it is data-driven."""
    try:
        value = fill["solid"]["color"]["expr"]["Literal"]["Value"].strip("'")
    except (KeyError, TypeError, AttributeError):
        return None
    return value.upper() if re.fullmatch(r"#[0-9A-Fa-f]{6}", value) else None


def field_refs(node, role: str, out: list):
    """Collect (role, entity, property) for every Column, Measure, Aggregation or hierarchy level in a query node."""
    if isinstance(node, dict):
        for kind in ("Column", "Measure"):
            if kind in node and isinstance(node[kind], dict) and "Property" in node[kind]:
                entity = node[kind].get("Expression", {}).get("SourceRef", {}).get("Entity")
                if entity:
                    out.append((role, entity, node[kind]["Property"]))
        for value in node.values():
            field_refs(value, role, out)
    elif isinstance(node, list):
        for item in node:
            field_refs(item, role, out)


def load_visual(path: Path) -> Visual | None:
    raw_text = path.read_text(encoding="utf-8-sig")
    data = json.loads(raw_text)
    if "visual" not in data:
        return None                      # visual groups have no geometry of their own to judge
    pos = data.get("position", {})
    vis = data["visual"]
    vco = vis.get("visualContainerObjects", {})
    objects = vis.get("objects", {})
    query = vis.get("query", {}).get("queryState", {})
    v = Visual(name=data.get("name", path.parent.name), vtype=vis.get("visualType", "?"),
               x=pos.get("x", 0), y=pos.get("y", 0), w=pos.get("width", 0), h=pos.get("height", 0),
               z=pos.get("z", 0), tab_order=pos.get("tabOrder"), hidden=bool(data.get("isHidden")),
               alt_text=literal(vco, "general", "properties", "altText") or "",
               title_shown=literal(vco, "title", "properties", "show") != "false",
               title_text=literal(vco, "title", "properties", "text") or "")
    v.font_sizes = [float(m) for m in re.findall(r'"fontSize":\s*"(\d+(?:\.\d+)?)px"', raw_text)]
    for role, node in query.items():
        projections = node.get("projections", [])
        v.roles[role] = len(projections)
        field_refs(projections, role, v.fields)
        v.show_all |= any(p.get("showAll") for p in projections if isinstance(p, dict))
    field_refs(data.get("filterConfig", {}), "filter", v.fields)
    v.has_sort = bool(vis.get("query", {}).get("sortDefinition"))
    v.legend_off = literal(objects, "legend", "properties", "show") == "false"
    v.colours = {c.upper() for c in re.findall(r"'(#[0-9A-Fa-f]{6})'", json.dumps(objects))}
    for paragraph in literal(objects, "general", "properties", "paragraphs") or []:
        for text_run in paragraph.get("textRuns", []):
            style = text_run.get("textStyle", {})
            colour = style.get("color")
            size = float(str(style.get("fontSize", "14px")).rstrip("px") or 14)
            bold = "Bold" in style.get("fontFamily", "") or "Semibold" in style.get("fontFamily", "") or style.get("fontWeight") == "bold"
            if colour and re.fullmatch(r"#[0-9A-Fa-f]{6}", colour) and text_run.get("value", "").strip():
                v.text_runs.append((colour.upper(), size, bold))
    if literal(vco, "background", "properties", "show") != "false":
        v.background = solid_literal(literal(vco, "background", "properties", "color") or {}) if isinstance(
            (vco.get("background") or [{}])[0].get("properties", {}).get("color"), dict) else None
    for object_name, prop in (("fill", "fillColor"), ("fillCustom", "fillColor")):   # shape fill, card surface
        if v.vtype in {"shape", "cardVisual"}:
            for entry in objects.get(object_name, []):
                colour = solid_literal(entry.get("properties", {}).get(prop, {}))
                if colour:
                    v.background = colour
    link = (vco.get("visualLink") or [{}])[0].get("properties", {})
    if literal(link, "show") == "true":
        v.link_type = literal(link, "type") or ""
        v.link_target = literal(link, "navigationSection") or literal(link, "drillthroughSection") or ""
    return v


def model_fields(report: Path) -> dict[str, set[str]] | None:
    """Table -> column and measure names of the local semantic model the report points at, or None."""
    pbir = report / "definition.pbir"
    if not pbir.exists():
        return None
    reference = json.loads(pbir.read_text(encoding="utf-8-sig")).get("datasetReference", {}).get("byPath", {}).get("path")
    if not reference:
        return None
    model = (report / reference).resolve()
    tables_dir = model / "definition" / "tables"
    if not tables_dir.is_dir():
        return None
    fields: dict[str, set[str]] = {}
    name = r"('(?:[^']|'')+'|[^\s=']+)"
    for table_file in tables_dir.glob("*.tmdl"):
        text = table_file.read_text(encoding="utf-8-sig")
        table = re.search(rf"(?m)^table {name}", text)
        if not table:
            continue
        unquote = lambda s: s[1:-1].replace("''", "'") if s.startswith("'") else s
        fields[unquote(table.group(1))] = {unquote(m) for m in re.findall(rf"(?m)^\t(?:column|measure) {name}", text)}
    return fields


def report_measures(definition: Path) -> dict[str, set[str]]:
    path = definition / "reportExtensions.json"
    out: dict[str, set[str]] = {}
    if path.exists():
        for entity in json.loads(path.read_text(encoding="utf-8-sig")).get("entities", []):
            out.setdefault(entity.get("name", ""), set()).update(m.get("name") for m in entity.get("measures", []))
    return out


def theme_colours(report: Path, definition: Path) -> set[str] | None:
    path = definition / "report.json"
    if not path.exists():
        return None
    custom = json.loads(path.read_text(encoding="utf-8-sig")).get("themeCollection", {}).get("customTheme", {}).get("name")
    if not custom:
        return None
    files = list((report / "StaticResources").rglob(custom))
    if not files:
        return None
    text = " ".join(f.read_text(encoding="utf-8-sig") for f in files)
    return {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}", text)}


def page_background(page: dict, report: Path, definition: Path) -> str:
    colour = solid_literal(literal(page.get("objects", {}), "background", "properties", "color") or {})
    if colour:
        return colour
    path = definition / "report.json"
    if path.exists():
        custom = json.loads(path.read_text(encoding="utf-8-sig")).get("themeCollection", {}).get("customTheme", {}).get("name")
        for theme_file in (report / "StaticResources").rglob(custom or "\0"):
            theme = json.loads(theme_file.read_text(encoding="utf-8-sig"))
            try:
                return theme["visualStyles"]["page"]["*"]["background"][0]["color"]["solid"]["color"].upper()
            except (KeyError, IndexError, TypeError):
                pass
    return "#FFFFFF"


# ---------------------------------------------------------------- colour helpers
def luminance(hex_colour: str) -> float:
    def channel(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def hue_family(hex_colour: str) -> str:
    r, g, b = (int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s < 0.2 or l < 0.15 or l > 0.9:          # greys, near-black and near-white carry no hue
        return "neutral"
    degrees = h * 360
    if degrees < 15 or degrees >= 345:
        return "red"
    if 85 <= degrees < 160:
        return "green"
    return "other"


# ---------------------------------------------------------------- geometry
def overlap(a: Visual, b: Visual) -> float:
    w = min(a.right, b.right) - max(a.x, b.x)
    h = min(a.bottom, b.bottom) - max(a.y, b.y)
    return w * h if w > 0 and h > 0 else 0.0


def contains(outer: Visual, inner: Visual) -> bool:
    return outer.x <= inner.x and outer.y <= inner.y and outer.right >= inner.right and outer.bottom >= inner.bottom


def reading_order(visuals: list[Visual]) -> list[Visual]:
    """Group visuals into rows by vertical overlap, then read each row left to right."""
    rows: list[list[Visual]] = []
    for v in sorted(visuals, key=lambda v: (v.y, v.x)):
        for row in rows:
            ref = row[0]
            if min(ref.bottom, v.bottom) - max(ref.y, v.y) > 0.5 * min(ref.h, v.h):
                row.append(v)
                break
        else:
            rows.append([v])
    return [v for row in rows for v in sorted(row, key=lambda v: v.x)], rows


# ---------------------------------------------------------------- page checks
def check_page(page_name: str, width: float, height: float, visuals: list[Visual], canvas: str = "#FFFFFF",
               theme: set[str] | None = None, model: dict[str, set[str]] | None = None) -> list[Finding]:
    out: list[Finding] = []
    shown = [v for v in visuals if not v.hidden]
    data = [v for v in shown if v.is_data]
    top_level = [v for v in data if not any(o is not v and contains(o, v) for o in data)]

    for i, a in enumerate(data):
        for b in data[i + 1:]:
            area = overlap(a, b)
            if area > 0 and not contains(a, b) and not contains(b, a):
                out.append(Finding("LAY001", "warning", page_name, f"{a.label()} / {b.label()}",
                                   f"These two visuals overlap by {area:,.0f} px². One will hide part of the other, "
                                   "and click targets get confusing."))

    for v in shown:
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

    ordered, rows = reading_order(top_level)
    gaps = [round(b.x - a.right) for row in rows for a, b in zip(sorted(row, key=lambda v: v.x), sorted(row, key=lambda v: v.x)[1:])
            if b.x - a.right >= 0]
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

    for v in shown:
        small = [s for s in v.font_sizes if s < 11]
        if v.vtype == "textbox" and small:
            out.append(Finding("LAY010", "info", page_name, v.label(),
                               f"Text at {min(small):g}px is hard to read on a laptop screen. Use 11px (8pt) or larger."))

    # LAY011 text contrast against whatever is drawn behind the text
    for v in shown:
        if not v.text_runs:
            continue
        behind = v.background
        if not behind:
            under = [o for o in shown if o is not v and o.background and o.z < v.z and contains(o, v)]
            behind = max(under, key=lambda o: o.z).background if under else canvas
        for colour, size, bold in v.text_runs:
            ratio = contrast(colour, behind)
            needed = 3.0 if size >= 24 or (bold and size >= 18.66) else 4.5
            if ratio < needed:
                out.append(Finding("LAY011", "warning", page_name, v.label(),
                                   f"Text {colour} on {behind} has a contrast ratio of {ratio:.1f}:1; WCAG asks for at least "
                                   f"{needed:g}:1 at this size. Darken the text or lighten the background."))
                break

    # LAY012 tab order: set, and roughly following the reading order
    tabbed = [v for v in top_level if v.tab_order is not None]
    if data and not tabbed:
        out.append(Finding("LAY012", "info", page_name, "page",
                           "No tab order is set, so keyboard users move through visuals in the order they were added. "
                           "Set it in the Selection pane to follow the page from top left."))
    elif len(tabbed) >= 3:
        ranked = [v for v in ordered if v.tab_order is not None]
        pairs = [(a, b) for i, a in enumerate(ranked) for b in ranked[i + 1:]]
        inversions = sum(1 for a, b in pairs if a.tab_order > b.tab_order)
        if pairs and inversions / len(pairs) > 0.25:
            out.append(Finding("LAY012", "info", page_name, "page",
                               f"Tab order jumps around the page ({inversions} of {len(pairs)} pairs are out of reading order). "
                               "Keyboard and screen reader users follow it; make it match top left to bottom right."))

    for v in data:
        # LAY013 red and green together
        families = {hue_family(c) for c in v.colours}
        if {"red", "green"} <= families:
            out.append(Finding("LAY013", "info", page_name, v.label(),
                               "Red and green in the same visual are hard to tell apart for about one in twelve men. "
                               "Pick a different pair (blue and orange works) or add labels or icons."))
        # LAY014 no deliberate sort order
        if v.vtype in SORTABLE and not v.has_sort and v.fields:
            out.append(Finding("LAY014", "info", page_name, v.label(),
                               "No sort order set. The visual and its accessible Show Data table fall back to the default; "
                               "sort by the measure or a meaningful order on purpose."))
        # LAY019 several series with the legend switched off
        series = v.roles.get("Series", 0) + max(0, v.roles.get("Y", 0) - 1) + v.roles.get("Y2", 0)
        if v.vtype in MULTI_SERIES and v.legend_off and series >= 1:
            out.append(Finding("LAY019", "warning", page_name, v.label(),
                               "This visual shows more than one series but the legend is off, so readers can't tell "
                               "which line or bar is which. Turn the legend on or label the series directly."))
        # LAY020 too many fields in one visual
        fields_in_view = sum(n for role, n in v.roles.items())
        limit = MAX_TABLE_FIELDS if v.vtype in TABLES else MAX_CHART_FIELDS
        if fields_in_view > limit:
            out.append(Finding("LAY020", "info", page_name, v.label(),
                               f"{fields_in_view} fields in one visual (more than {limit}). It is harder to read and every "
                               "field widens the query. Split it or drop the least used fields."))
        # LAY022 fields that are not in the model
        if model is not None:
            missing = sorted({f"{e}[{p}]" for _, e, p in v.fields if p not in model.get(e, set())})
            if missing:
                out.append(Finding("LAY022", "error", page_name, v.label(),
                                   f"Uses {', '.join(missing[:3])}, which the semantic model doesn't have. The visual will "
                                   "show an error. Rebind it to the renamed field or remove it."))
        # LAY023 show items with no data
        if v.show_all:
            out.append(Finding("LAY023", "warning", page_name, v.label(),
                               "'Show items with no data' is on. Power BI has to cross-join every value of those columns, "
                               "which gets slow fast. Turn it off unless the empty rows are the point."))
        # LAY024 colours outside the theme
        if theme is not None and v.vtype in CHARTS:
            off_theme = sorted(c for c in v.colours if c not in theme)
            if off_theme:
                out.append(Finding("LAY024", "info", page_name, v.label(),
                                   f"Hard-coded colours not in the report theme ({', '.join(off_theme[:3])}). Put them in "
                                   "the theme so every visual stays consistent and a re-theme reaches them."))
    return out


# ---------------------------------------------------------------- report checks
def check_report(report: Path) -> tuple[list[Finding], int]:
    definition = report / "definition" if (report / "definition").is_dir() else report
    pages_dir = definition / "pages"
    if not pages_dir.is_dir():
        raise FileNotFoundError(f"No PBIR pages folder under {report}")
    model = model_fields(report)
    if model is not None:
        for entity, measures in report_measures(definition).items():
            model.setdefault(entity, set()).update(measures)
    theme = theme_colours(report, definition)
    findings, count = [], 0
    pages = []
    for page_file in sorted(pages_dir.glob("*/page.json")):
        page = json.loads(page_file.read_text(encoding="utf-8-sig"))
        visuals = [v for v in (load_visual(p) for p in sorted(page_file.parent.glob("visuals/*/visual.json"))) if v]
        pages.append((page_file.parent.name, page, visuals))

    links = {v.link_target for _, _, visuals in pages for v in visuals if v.link_target}
    navigators = [v for _, _, visuals in pages for v in visuals if v.vtype == "pageNavigator"]
    bookmark_pages = set()
    for bookmark in (definition / "bookmarks").glob("*.bookmark.json") if (definition / "bookmarks").is_dir() else []:
        bookmark_pages.add(json.loads(bookmark.read_text(encoding="utf-8-sig")).get("explorationState", {}).get("activeSection"))
    sizes = {}
    slicer_spots: dict[str, set[tuple]] = {}

    for page_id, page, visuals in pages:
        name = page.get("displayName", page_id)
        binding = page.get("pageBinding", {}).get("type")
        hidden = page.get("visibility") == "HiddenInViewMode"
        width, height = page.get("width", 1280), page.get("height", 720)
        if binding == "Tooltip":
            if not hidden:
                findings.append(Finding("LAY015", "warning", name, "page",
                                        "Tooltip page is visible as a normal page. Hide it so it only shows on hover."))
            continue
        count += 1
        sizes.setdefault((width, height), []).append(name)
        findings += check_page(name, width, height, visuals, page_background(page, report, definition), theme, model)

        if binding == "Drillthrough":
            if not hidden:
                findings.append(Finding("LAY015", "warning", name, "page",
                                        "Drillthrough page is visible as a normal page. Opened directly it shows unfiltered "
                                        "data; hide it so people reach it through drillthrough."))
            if not any(v.link_type == "Back" for v in visuals if not v.hidden):
                findings.append(Finding("LAY016", "warning", name, "page",
                                        "Drillthrough page has no Back button. People who land here have no obvious way back "
                                        "(Ctrl+click in Desktop isn't obvious); add an action button of type Back."))
        elif hidden and page_id not in links and page_id not in bookmark_pages:
            findings.append(Finding("LAY017", "info", name, "page",
                                    "Hidden page with no button or bookmark pointing at it, so viewers can't reach it. "
                                    "Link it, or delete it if it's an old draft."))
        if height / width > TALL_PAGE:
            findings.append(Finding("LAY021", "info", name, "page",
                                    f"Page is {width:.0f} x {height:.0f}, taller than 16:9, so viewers have to scroll. "
                                    "Fit it to one screen and move the rest to another page."))
        for v in visuals:
            if v.vtype in SLICERS and not v.hidden:
                key = ";".join(sorted(f"{e}[{p}]" for _, e, p in v.fields if _ == "Values")) or v.name
                slicer_spots.setdefault(key, set()).add((round(v.x), round(v.y), round(v.w), round(v.h), name))

    if len(sizes) > 1:
        detail = "; ".join(f"{w:.0f} x {h:.0f}: {', '.join(names[:3])}" for (w, h), names in sizes.items())
        findings.append(Finding("LAY021", "info", "report", "pages",
                                f"Pages use different sizes ({detail}). Switching pages jumps the layout around."))
    for key, spots in slicer_spots.items():
        if len({s[:4] for s in spots}) > 1 and len({s[4] for s in spots}) > 1:
            findings.append(Finding("LAY018", "info", "report", f"slicer {key}",
                                    f"The same slicer sits in different places on different pages ({len(spots)} spots). "
                                    "Keep it in one position so people find it without looking."))

    report_json = definition / "report.json"
    if report_json.exists():
        meta = json.loads(report_json.read_text(encoding="utf-8-sig"))
        used = {v.vtype for _, _, visuals in pages for v in visuals}
        for guid in meta.get("publicCustomVisuals", []):
            if guid not in used:
                findings.append(Finding("LAY025", "info", "report", guid,
                                        "Custom visual is registered but no visual uses it. Remove it; every custom visual "
                                        "loads with the report."))
    for entity, measures in report_measures(definition).items():
        if measures:
            findings.append(Finding("LAY026", "info", "report", f"{len(measures)} report-level measure(s) on {entity}",
                                    "Measures defined in the report can't be reused by other reports and skip the model's "
                                    "tests. Move them into the semantic model."))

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
