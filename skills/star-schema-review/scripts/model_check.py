#!/usr/bin/env python3
"""Checks a Power BI TMDL semantic model against star-schema basics.

Usage:
    python model_check.py <SemanticModel folder> [--format md|json] [--fail-on error|warning]

It looks at relationships, keys, the date table and where measures and calculated columns live. It only reports;
deciding whether a finding matters for this model is the reviewer's job. Rule IDs are explained in
references/rules.md.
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

SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}
NUMERIC = {"int64", "decimal", "double"}


@dataclass
class Finding:
    rule: str
    severity: str
    object: str
    message: str


def roles(model: Model) -> tuple[set[str], set[str]]:
    """Fact tables sit on the many side of a relationship; dimensions sit on the one side."""
    facts = {r.from_table for r in model.relationships if r.to_cardinality == "one"}
    dims = {r.to_table for r in model.relationships if r.to_cardinality == "one"}
    return facts, dims


def used_in_userelationship(model: Model, table: str, column: str) -> bool:
    pattern = re.compile(rf"USERELATIONSHIP\s*\([^)]*{re.escape(column)}\]", re.I)
    return any(pattern.search(m.expression) for m in model.measures)


def check(model: Model) -> list[Finding]:
    out: list[Finding] = []
    facts, dims = roles(model)

    for r in model.relationships:
        label = f"{r.from_table}[{r.from_column}] -> {r.to_table}[{r.to_column}]"
        if r.cross_filter == "bothDirections":
            out.append(Finding("MOD001", "warning", label,
                               "Filters flow both ways. That can make results depend on which visuals are on the page and "
                               "slows queries. Keep it single direction and use CROSSFILTER in the one measure that needs it."))
        if r.from_cardinality == "many" and r.to_cardinality == "many":
            out.append(Finding("MOD002", "warning", label,
                               "Many-to-many relationship. Totals can double count or go missing. Usually a missing "
                               "dimension (here a proper key on both sides) or a bridge table fixes it."))
        for table, column in ((r.from_table, r.from_column), (r.to_table, r.to_column)):
            col = model.column(table, column)
            if col and col.data_type not in ("int64", "dateTime"):
                out.append(Finding("MOD004", "warning", f"{table}[{column}]",
                                   f"Relationship key is {col.data_type or 'untyped'}. Whole-number surrogate keys compress "
                                   "better and join faster than text."))
        if not r.active and not used_in_userelationship(model, r.from_table, r.from_column):
            out.append(Finding("MOD008", "warning", label,
                               "Inactive relationship that no measure turns on with USERELATIONSHIP. Either use it in a "
                               "measure or remove it."))

    for table in sorted(facts & dims):
        out.append(Finding("MOD003", "info", table,
                           f"{table} filters one table and is filtered by another, so the model is snowflaked here. "
                           "Flattening it into its parent dimension gives report users one table to look in."))

    for r in model.relationships:
        col = model.column(r.from_table, r.from_column)
        if col and not col.hidden and r.from_table in facts:
            out.append(Finding("MOD005", "warning", f"{r.from_table}[{r.from_column}]",
                               "Foreign key is visible. Report users should pick attributes from the dimension, not "
                               "the key on the fact."))

    date_tables = [t for t in model.tables.values() if t.data_category.lower() == "time"]
    has_dates = any(c.data_type == "dateTime" for t in model.tables.values() for c in t.columns.values())
    if has_dates and not date_tables:
        out.append(Finding("MOD006", "error", "model",
                           "No table is marked as a date table. Time intelligence needs one continuous calendar, marked "
                           "as the date table, with the fact joined to it."))
    if model.auto_date_time:
        out.append(Finding("MOD009", "warning", "model",
                           "Auto date/time is on. Power BI builds a hidden date table for every date column, which "
                           "bloats the model and competes with your own calendar. Turn it off in the file options."))

    for table in model.tables.values():
        if table.name in dims and table.name not in facts and table.measures:
            out.append(Finding("MOD007", "info", table.name,
                               f"{len(table.measures)} measure(s) live in a dimension table. Keep measures on the fact "
                               "or in a measures table so people know where to find them."))
        if table.name in facts:
            for col in table.columns.values():
                if col.expression:
                    out.append(Finding("MOD011", "info", f"{table.name}[{col.name}]",
                                       "Calculated column on a fact table. It is computed and stored for every row; "
                                       "push it to the source query or use a measure."))
        related = any(table.name in (r.from_table, r.to_table) for r in model.relationships)
        if not related and table.columns and not table.is_calculation_group and len(model.tables) > 1:
            out.append(Finding("MOD010", "info", table.name,
                               "Table has no relationships. Fine for a parameter or measures table, otherwise it "
                               "cannot filter or be filtered."))

    if not model.discourage_implicit_measures:
        loose = [f"{t.name}[{c.name}]" for t in model.tables.values() for c in t.columns.values()
                 if not c.hidden and c.data_type in NUMERIC and c.summarize_by not in ("", "none")]
        if loose:
            out.append(Finding("MOD012", "info", "model",
                               f"{len(loose)} visible numeric columns can be dragged in as implicit sums (for example "
                               f"{loose[0]}). Write explicit measures, hide the columns and turn on 'discourage implicit "
                               "measures'."))

    out.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.rule, f.object))
    return out


def to_markdown(model: Model, findings: list[Finding]) -> str:
    facts, dims = roles(model)
    counts = {s: sum(1 for f in findings if f.severity == s) for s in SEVERITY_ORDER}
    lines = [f"# Model check: {model.folder.parent.name}", "",
             f"{len(model.tables)} tables, {len(model.relationships)} relationships. "
             f"Fact tables: {', '.join(sorted(facts - dims)) or 'none found'}. "
             f"Dimensions: {', '.join(sorted(dims - facts)) or 'none found'}.", "",
             f"Errors: {counts['error']}, warnings: {counts['warning']}, info: {counts['info']}.", ""]
    if not findings:
        lines.append("No findings.")
    else:
        lines += ["| Severity | Rule | Object | Finding |", "|---|---|---|---|"]
        lines += [f"| {f.severity} | {f.rule} | {f.object} | {f.message} |" for f in findings]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("model", help="SemanticModel folder (or its definition folder)")
    parser.add_argument("--format", choices=["md", "json"], default="md")
    parser.add_argument("--fail-on", choices=["error", "warning"])
    args = parser.parse_args(argv)
    model = load_model(args.model)
    findings = check(model)
    if args.format == "json":
        facts, dims = roles(model)
        print(json.dumps({"model": str(model.folder), "facts": sorted(facts - dims), "dimensions": sorted(dims - facts),
                          "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(to_markdown(model, findings))
    if args.fail_on:
        return 1 if any(SEVERITY_ORDER[f.severity] <= SEVERITY_ORDER[args.fail_on] for f in findings) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
