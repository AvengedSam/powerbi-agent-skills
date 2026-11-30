#!/usr/bin/env python3
"""Grade the recorded eval runs in results/ against each case's checks.json, and write a summary.

Usage:
    python tools/grade_runs.py              # grade every run, write grading.json files and results/summary.md
    python tools/grade_runs.py --verify     # re-grade and fail if any committed grading.json disagrees (used in CI)

A check is a regular expression run against the saved review. "expect": true means it must match, false means it
must not match, and a number means it must match at least that many times. The plain-English text of each check
is the same sentence as the case's graders/*.md file, so `claude plugin eval` can grade the same thing with a model.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIGS = ("with_skill", "without_skill")


def grade(review: str, checks: list[dict]) -> list[dict]:
    results = []
    for check in checks:
        matches = list(re.finditer(check["pattern"], review))
        expect = check["expect"]
        if expect is True:
            passed = bool(matches)
            evidence = f'found: "{snippet(review, matches[0])}"' if matches else "not found in the review"
        elif expect is False:
            passed = not matches
            evidence = "not present, as expected" if passed else f'present: "{snippet(review, matches[0])}"'
        else:
            passed = len(matches) >= int(expect)
            evidence = f"{len(matches)} match(es), needed {expect}"
        results.append({"text": check["text"], "passed": passed, "evidence": evidence})
    return results


def snippet(text: str, match: re.Match, width: int = 90) -> str:
    start = max(0, match.start() - 20)
    return " ".join(text[start:start + width].split())


def run_dirs():
    for checks_file in sorted(ROOT.glob("skills/*/evals/*/checks.json")):
        skill, case = checks_file.parts[-4], checks_file.parts[-2]
        checks = json.loads(checks_file.read_text(encoding="utf-8"))["checks"]
        for config in CONFIGS:
            yield skill, case, config, ROOT / "results" / skill / "iteration-1" / case / config, checks


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    rows, mismatches = [], []
    for skill, case, config, run_dir, checks in run_dirs():
        review_file = run_dir / "outputs" / "review.md"
        if not review_file.exists():
            mismatches.append(f"missing review: {review_file.relative_to(ROOT)}")
            continue
        expectations = grade(review_file.read_text(encoding="utf-8"), checks)
        passed = sum(e["passed"] for e in expectations)
        grading = {"expectations": expectations,
                   "summary": {"passed": passed, "failed": len(expectations) - passed, "total": len(expectations),
                               "pass_rate": round(passed / len(expectations), 2)}}
        timing_file = run_dir / "timing.json"
        if timing_file.exists():
            grading["timing"] = json.loads(timing_file.read_text(encoding="utf-8"))
        grading_file = run_dir / "grading.json"
        if args.verify:
            committed = json.loads(grading_file.read_text(encoding="utf-8")) if grading_file.exists() else {}
            if committed.get("expectations") != expectations:
                mismatches.append(f"grading differs: {grading_file.relative_to(ROOT)}")
        else:
            grading_file.write_text(json.dumps(grading, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        rows.append((skill, case, config, passed, len(expectations), grading.get("timing", {})))

    if not args.verify:
        write_summary(rows)
    for line in mismatches:
        print(line)
    for skill, case, config, passed, total, _ in rows:
        print(f"{skill:22} {case:26} {config:14} {passed}/{total}")
    return 1 if mismatches else 0


def write_summary(rows):
    lines = ["# Recorded eval results", "",
             "Each case ran once with the skill and once without it (same model, same prompt, same files).",
             "Scores are the checks in each case's `checks.json`, graded by `tools/grade_runs.py`.", "",
             "| Skill | Case | With skill | Without skill | Tokens with / without | Seconds with / without |",
             "|---|---|---|---|---|---|"]
    by_case = {}
    for skill, case, config, passed, total, timing in rows:
        by_case.setdefault((skill, case), {})[config] = (passed, total, timing)
    totals = {c: [0, 0] for c in CONFIGS}
    for (skill, case), configs in by_case.items():
        cells = []
        for config in CONFIGS:
            passed, total, _ = configs.get(config, (0, 0, {}))
            totals[config][0] += passed
            totals[config][1] += total
            cells.append(f"{passed}/{total}")
        tokens = " / ".join(str(configs.get(c, (0, 0, {}))[2].get("total_tokens", "-")) for c in CONFIGS)
        seconds = " / ".join(str(round(configs.get(c, (0, 0, {}))[2].get("total_duration_seconds", 0)) or "-") for c in CONFIGS)
        lines.append(f"| {skill} | {case} | {cells[0]} | {cells[1]} | {tokens} | {seconds} |")
    rate = {c: totals[c][0] / totals[c][1] if totals[c][1] else 0 for c in CONFIGS}
    lines += ["", f"Overall: {totals['with_skill'][0]}/{totals['with_skill'][1]} checks passed with the skill "
                  f"({rate['with_skill']:.0%}), {totals['without_skill'][0]}/{totals['without_skill'][1]} without "
                  f"({rate['without_skill']:.0%})."]
    (ROOT / "results" / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
