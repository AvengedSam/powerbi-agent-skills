#!/usr/bin/env python3
"""Static checks for DAX in a Power BI TMDL semantic model.

Usage:
    python dax_lint.py <SemanticModel folder> [--format md|json] [--fail-on error|warning]

Finds patterns that are almost always worth a second look (division without DIVIDE, IFERROR, FILTER over whole
tables, EARLIER, deep IF nesting, time intelligence on a non-date table, ambiguous references, missing format
strings or descriptions). It reports; it never edits. Every finding carries a rule ID documented in
references/rules.md, and a model author can silence a rule on one object with the usual
BestPracticeAnalyzer_IgnoreRules annotation listing the ID.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tmdl import Model, load_model  # noqa: E402

TIME_INTELLIGENCE = ("TOTALYTD", "TOTALQTD", "TOTALMTD", "DATESYTD", "DATESQTD", "DATESMTD", "SAMEPERIODLASTYEAR",
                     "DATEADD", "PARALLELPERIOD", "PREVIOUSYEAR", "PREVIOUSQUARTER", "PREVIOUSMONTH", "PREVIOUSDAY",
                     "NEXTYEAR", "NEXTQUARTER", "NEXTMONTH", "DATESINPERIOD", "OPENINGBALANCEYEAR", "CLOSINGBALANCEYEAR")
SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


@dataclass
class Finding:
    rule: str
    severity: str
    object: str
    message: str
    evidence: str = ""


def strip_noise(expr: str) -> str:
    """Blank out string literals and comments so the checks only look at code."""
    out, i, n = [], 0, len(expr)
    while i < n:
        ch = expr[i]
        if ch == '"':
            j = i + 1
            while j < n:
                if expr[j] == '"' and j + 1 < n and expr[j + 1] == '"':
                    j += 2
                    continue
                if expr[j] == '"':
                    break
                j += 1
            out.append('"' + " " * max(0, j - i - 1) + '"')
            i = j + 1
            continue
        if expr.startswith("//", i) or expr.startswith("--", i):
            j = expr.find("\n", i)
            j = n if j == -1 else j
            out.append(" " * (j - i))
            i = j
            continue
        if expr.startswith("/*", i):
            j = expr.find("*/", i + 2)
            j = n if j == -1 else j + 2
            out.append(" " * (j - i))
            i = j
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def is_text_measure(code: str) -> bool:
    """Measures that return text (labels, colours) do not need a format string."""
    return bool(re.search(r'&|\bFORMAT\s*\(|"\s*"', code))


def function_spans(code: str, name: str) -> list[tuple[int, int]]:
    """(start, end) of each call to `name(...)`, end being the matching closing parenthesis."""
    spans = []
    for m in re.finditer(rf"\b{name}\s*\(", code, re.I):
        depth, j = 0, m.end() - 1
        while j < len(code):
            if code[j] == "(":
                depth += 1
            elif code[j] == ")":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        spans.append((m.start(), j))
    return spans


def max_if_depth(code: str) -> int:
    spans = function_spans(code, "IF")
    best = 0
    for start, end in spans:
        depth = sum(1 for s, e in spans if s <= start and e >= end)
        best = max(best, depth)
    return best


def table_ref_pattern(model: Model) -> str:
    names = sorted(model.tables, key=len, reverse=True)
    alts = []
    for name in names:
        quoted = "'" + re.escape(name.replace("'", "''")) + "'"
        alts.append(quoted)
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            alts.append(rf"\b{re.escape(name)}\b")
    return "(?:" + "|".join(alts) + ")" if alts else r"(?!x)x"


def ref_table_name(token: str) -> str:
    token = token.strip()
    return token[1:-1].replace("''", "'") if token.startswith("'") else token


def check_expression(model: Model, owner: str, expr: str, measure_names: set[str], column_names: set[str],
                     date_tables: set[str], is_measure: bool) -> list[Finding]:
    code = strip_noise(expr)
    findings: list[Finding] = []
    tables = table_ref_pattern(model)

    # DAX001 division operator with a non-constant denominator
    for m in re.finditer(r"(?<![/*])/(?![/*])\s*([^\s].{0,30})", code):
        denominator = m.group(1)
        if re.match(r"[\d.]+\b", denominator):
            continue
        findings.append(Finding("DAX001", "warning", owner,
                                "Division with '/' returns an error or infinity when the denominator is zero or blank; DIVIDE handles both.",
                                code[max(0, m.start() - 40):m.end()].strip()))
        break

    # DAX002 IFERROR / ISERROR
    if re.search(r"\b(IFERROR|ISERROR)\s*\(", code, re.I):
        findings.append(Finding("DAX002", "warning", owner,
                                "IFERROR/ISERROR hide the cause of an error and force cell-by-cell evaluation; fix the cause (usually a division: use DIVIDE).",
                                re.search(r"\b(IFERROR|ISERROR)\s*\(", code, re.I).group(0)))

    # DAX003 FILTER over a whole model table
    for m in re.finditer(rf"\bFILTER\s*\(\s*({tables})\s*,", code, re.I):
        findings.append(Finding("DAX003", "warning", owner,
                                f"FILTER iterates every row of {ref_table_name(m.group(1))} and keeps its expanded table as a filter; "
                                "filter only the columns you need (a column predicate, or FILTER(ALL(column), ...)) wrapped in KEEPFILTERS if the existing filter should stay.",
                                m.group(0)))

    # DAX004 ambiguous references: unqualified columns and table-qualified measures
    for m in re.finditer(rf"(?<![\w'\]])(\[[^\]]+\])", code):
        name = m.group(1)[1:-1]
        preceding = code[:m.start()].rstrip()
        if preceding.endswith("'") or re.search(r"[A-Za-z0-9_]$", preceding):
            continue
        if name in column_names and name not in measure_names:
            findings.append(Finding("DAX004", "warning", owner,
                                    f"[{name}] looks like a column but has no table name; always write Table[Column] so a reader can tell columns from measures.",
                                    m.group(1)))
            break
    for m in re.finditer(rf"({tables})\[([^\]]+)\]", code):
        table, name = ref_table_name(m.group(1)), m.group(2)
        if name in measure_names and model.column(table, name) is None:
            findings.append(Finding("DAX004", "warning", owner,
                                    f"{m.group(0)} references a measure with a table prefix; write [{name}] so measures and columns stay distinguishable.",
                                    m.group(0)))
            break

    # DAX005 EARLIER
    if re.search(r"\bEARLIER(?:EST)?\s*\(", code, re.I):
        findings.append(Finding("DAX005", "warning", owner,
                                "EARLIER is hard to read and easy to get wrong; store the outer row's value in a VAR instead.",
                                re.search(r"\bEARLIER(?:EST)?\s*\(", code, re.I).group(0)))

    # DAX006 repeated sub-expression without variables
    if not re.search(r"\bVAR\b", code, re.I):
        calls = re.findall(r"\b(?:SUM|SUMX|AVERAGE|COUNTROWS|DISTINCTCOUNT|CALCULATE|MIN|MAX)\s*\([^()]*(?:\([^()]*\)[^()]*)*\)", code, re.I)
        repeated = sorted({c for c in calls if calls.count(c) > 1 and len(c) > 12})
        if repeated:
            findings.append(Finding("DAX006", "info", owner,
                                    "The same sub-expression is evaluated more than once; a VAR computes it once and reads better.",
                                    repeated[0]))

    # DAX007 deep IF nesting
    if max_if_depth(code) >= 3:
        findings.append(Finding("DAX007", "info", owner,
                                "Three or more nested IFs; SWITCH(TRUE(), ...) reads top to bottom and is easier to extend.", "IF( IF( IF("))

    # DAX010 ALL(table) as a CALCULATE modifier
    if re.search(r"\bCALCULATE(?:TABLE)?\s*\(", code, re.I):
        m = re.search(rf"\bALL\s*\(\s*({tables})\s*\)", code, re.I)
        if m:
            findings.append(Finding("DAX010", "info", owner,
                                    "When ALL only removes filters inside CALCULATE, REMOVEFILTERS says what it does.", m.group(0)))

    # DAX011 time intelligence on a table that is not the marked date table
    for fn in TIME_INTELLIGENCE:
        for m in re.finditer(rf"\b{fn}\s*\(", code, re.I):
            tail = code[m.end():m.end() + 200]
            ref = re.search(rf"({tables})\[([^\]]+)\]", tail)
            if ref and ref_table_name(ref.group(1)) not in date_tables:
                findings.append(Finding("DAX011", "error", owner,
                                        f"{fn} uses {ref.group(0)}, which is not in a marked date table; time intelligence needs a "
                                        "continuous calendar marked as the date table, or results silently skip dates with no rows.",
                                        f"{fn}(... {ref.group(0)}"))
                break

    # DAX008 / DAX009 apply to measures only and are added by the caller
    return findings


def lint(model: Model) -> list[Finding]:
    measure_names = {m.name for m in model.measures}
    column_names = {c.name for t in model.tables.values() for c in t.columns.values()}
    date_tables = {t.name for t in model.tables.values() if t.data_category.lower() == "time"}
    findings: list[Finding] = []
    for table in model.tables.values():
        for measure in table.measures.values():
            owner = f"[{measure.name}] in {table.name}"
            found = check_expression(model, owner, measure.expression, measure_names, column_names, date_tables, True)
            code = strip_noise(measure.expression)
            if not measure.format_string and not is_text_measure(code):
                found.append(Finding("DAX008", "info", owner,
                                     "No format string: the value shows with default formatting in every visual."))
            if not measure.description and not measure.hidden:
                found.append(Finding("DAX009", "info", owner,
                                     "No description: report authors see nothing when they hover the field."))
            findings += [f for f in found if f.rule not in measure.ignored_rules]
        for column in table.columns.values():
            if column.expression:
                owner = f"{table.name}[{column.name}] (calculated column)"
                findings += check_expression(model, owner, column.expression, measure_names, column_names, date_tables, False)
    findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.rule, f.object))
    return findings


def to_markdown(model: Model, findings: list[Finding]) -> str:
    counts = {s: sum(1 for f in findings if f.severity == s) for s in SEVERITY_ORDER}
    lines = [f"# DAX lint: {model.folder.parent.name}", "",
             f"{len(model.measures)} measures checked. Errors: {counts['error']}, warnings: {counts['warning']}, info: {counts['info']}.", ""]
    if not findings:
        lines.append("No findings.")
    else:
        lines += ["| Severity | Rule | Object | Finding | Evidence |", "|---|---|---|---|---|"]
        for f in findings:
            evidence = f.evidence.replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {f.severity} | {f.rule} | {f.object} | {f.message} | `{evidence}` |" if evidence
                         else f"| {f.severity} | {f.rule} | {f.object} | {f.message} | |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("model", help="SemanticModel folder (or its definition folder)")
    parser.add_argument("--format", choices=["md", "json"], default="md")
    parser.add_argument("--fail-on", choices=["error", "warning"], help="exit 1 when a finding of this severity or worse exists")
    args = parser.parse_args(argv)
    model = load_model(args.model)
    findings = lint(model)
    if args.format == "json":
        print(json.dumps({"model": str(model.folder), "measures": len(model.measures), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(to_markdown(model, findings))
    if args.fail_on:
        limit = SEVERITY_ORDER[args.fail_on]
        return 1 if any(SEVERITY_ORDER[f.severity] <= limit for f in findings) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
