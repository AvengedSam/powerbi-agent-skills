"""A small, dependency-free reader for Power BI TMDL semantic model folders.

It reads what a review needs and nothing more: tables (with their columns, measures and doc comments), relationships
and model-level settings. It is not a full TMDL parser; anything it does not recognise is skipped.

Usage as a module:
    from tmdl import load_model
    model = load_model("path/to/Model.SemanticModel")   # or the definition folder inside it
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Column:
    name: str
    table: str
    data_type: str = ""
    hidden: bool = False
    is_key: bool = False
    expression: str = ""            # set for calculated columns
    format_string: str = ""
    summarize_by: str = ""
    data_category: str = ""
    sort_by: str = ""
    description: str = ""


@dataclass
class Measure:
    name: str
    table: str
    expression: str = ""
    format_string: str = ""
    description: str = ""
    display_folder: str = ""
    hidden: bool = False
    ignored_rules: list[str] = field(default_factory=list)


@dataclass
class Table:
    name: str
    data_category: str = ""
    hidden: bool = False
    description: str = ""
    columns: dict[str, Column] = field(default_factory=dict)
    measures: dict[str, Measure] = field(default_factory=dict)
    has_partition: bool = False
    is_calculation_group: bool = False


@dataclass
class Relationship:
    name: str
    from_table: str
    from_column: str
    to_table: str
    to_column: str
    active: bool = True
    cross_filter: str = "oneDirection"
    from_cardinality: str = "many"
    to_cardinality: str = "one"


@dataclass
class Model:
    folder: Path
    tables: dict[str, Table] = field(default_factory=dict)
    relationships: list[Relationship] = field(default_factory=list)
    discourage_implicit_measures: bool = False
    auto_date_time: bool = False

    @property
    def measures(self) -> list[Measure]:
        return [m for t in self.tables.values() for m in t.measures.values()]

    def column(self, table: str, name: str) -> Column | None:
        t = self.tables.get(table)
        return t.columns.get(name) if t else None


NAME = r"(?:'(?:[^']|'')+'|[^\s=']+)"


def unquote(name: str) -> str:
    name = name.strip()
    if len(name) >= 2 and name[0] == "'" and name[-1] == "'":
        return name[1:-1].replace("''", "'")
    return name


def split_column_ref(ref: str) -> tuple[str, str]:
    """'Market Segment'.market_segment_id -> ('Market Segment', 'market_segment_id')."""
    ref = ref.strip()
    if ref.startswith("'"):
        end = 1
        while True:
            end = ref.index("'", end)
            if end + 1 < len(ref) and ref[end + 1] == "'":
                end += 2
                continue
            break
        return unquote(ref[: end + 1]), unquote(ref[end + 2:])
    table, _, column = ref.partition(".")
    return unquote(table), unquote(column)


def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip("\t"))


def find_definition(path: Path) -> Path:
    path = Path(path)
    for candidate in (path, path / "definition"):
        if (candidate / "tables").is_dir() or (candidate / "model.tmdl").exists():
            return candidate
    raise FileNotFoundError(f"No TMDL definition folder found under {path}")


def read_block(lines: list[str], start: int, base_indent: int) -> tuple[list[str], int]:
    """Lines belonging to the object that starts at lines[start] (deeper indentation or blank)."""
    block, i = [], start + 1
    while i < len(lines):
        line = lines[i]
        if line.strip() and indent_of(line) <= base_indent:
            break
        block.append(line)
        i += 1
    return block, i


def expression_from(header_rest: str, block: list[str], base_indent: int) -> tuple[str, list[str]]:
    """Split an object's block into its expression (continuation lines) and its property lines."""
    expr_lines = [header_rest.strip()] if header_rest.strip() else []
    props, i = [], 0
    while i < len(block):
        line = block[i]
        if line.strip() and indent_of(line) >= base_indent + 2:
            expr_lines.append(line.strip("\n"))
            i += 1
            continue
        if not line.strip():
            i += 1
            continue
        props = block[i:]
        break
    text = "\n".join(l.strip() if n == 0 else l.rstrip().lstrip("\t") for n, l in enumerate(expr_lines))
    if text.startswith("```"):
        text = text.strip("`").strip()
    return text.strip(), props


def properties(lines: list[str], level: int) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in lines:
        if not line.strip() or indent_of(line) != level:
            continue
        text = line.strip()
        if text.startswith("annotation "):
            key, _, value = text[len("annotation "):].partition("=")
            out[f"annotation:{key.strip()}"] = value.strip()
        elif ":" in text and not text.startswith("///"):
            key, _, value = text.partition(":")
            out[key.strip()] = value.strip()
        else:
            out[text] = "true"
    return out


def ignored(props: dict[str, str]) -> list[str]:
    raw = props.get("annotation:BestPracticeAnalyzer_IgnoreRules", "")
    return re.findall(r'"([A-Z0-9_]+)"', raw)


def parse_table(path: Path) -> Table:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    table: Table | None = None
    doc: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        level = indent_of(line)
        if stripped.startswith("///"):
            doc.append(stripped[3:].strip())
            i += 1
            continue
        if level == 0 and stripped.startswith("table "):
            table = Table(name=unquote(stripped[len("table "):]), description=" ".join(doc))
            doc = []
            block, _ = read_block(lines, i, 0)
            table_props = properties(block, 1)
            table.data_category = table_props.get("dataCategory", "")
            table.hidden = "isHidden" in table_props
            i += 1
            continue
        if table is not None and level == 1:
            m = re.match(rf"^(measure|column)\s+({NAME})\s*(=?)(.*)$", stripped)
            if m:
                kind, name, has_expr, rest = m.group(1), unquote(m.group(2)), m.group(3), m.group(4)
                block, nxt = read_block(lines, i, 1)
                expr, prop_lines = expression_from(rest, block, 1) if has_expr else ("", block)
                props = properties(prop_lines, 2)
                description = " ".join(doc)
                doc = []
                if kind == "measure":
                    table.measures[name] = Measure(
                        name=name, table=table.name, expression=expr, format_string=props.get("formatString", ""),
                        description=description, display_folder=props.get("displayFolder", ""),
                        hidden="isHidden" in props, ignored_rules=ignored(props))
                else:
                    table.columns[name] = Column(
                        name=name, table=table.name, data_type=props.get("dataType", ""), hidden="isHidden" in props,
                        is_key="isKey" in props, expression=expr, format_string=props.get("formatString", ""),
                        summarize_by=props.get("summarizeBy", ""), data_category=props.get("dataCategory", ""),
                        sort_by=unquote(props.get("sortByColumn", "")), description=description)
                i = nxt
                continue
            if stripped.startswith("partition "):
                table.has_partition = True
            if stripped.startswith("calculationGroup"):
                table.is_calculation_group = True
            doc = []
        i += 1
    if table is None:
        raise ValueError(f"No table declaration in {path}")
    return table


def parse_relationships(path: Path) -> list[Relationship]:
    out: list[Relationship] = []
    if not path.exists():
        return out
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    for i, line in enumerate(lines):
        if indent_of(line) == 0 and line.strip().startswith("relationship "):
            block, _ = read_block(lines, i, 0)
            props = properties(block, 1)
            ft, fc = split_column_ref(props.get("fromColumn", ""))
            tt, tc = split_column_ref(props.get("toColumn", ""))
            out.append(Relationship(
                name=line.strip()[len("relationship "):], from_table=ft, from_column=fc, to_table=tt, to_column=tc,
                active=props.get("isActive", "true") != "false",
                cross_filter=props.get("crossFilteringBehavior", "oneDirection"),
                from_cardinality=props.get("fromCardinality", "many"), to_cardinality=props.get("toCardinality", "one")))
    return out


def load_model(path: str | Path) -> Model:
    definition = find_definition(Path(path))
    model = Model(folder=definition)
    for table_file in sorted((definition / "tables").glob("*.tmdl")):
        table = parse_table(table_file)
        model.tables[table.name] = table
    model.relationships = parse_relationships(definition / "relationships.tmdl")
    model_file = definition / "model.tmdl"
    if model_file.exists():
        text = model_file.read_text(encoding="utf-8-sig")
        model.discourage_implicit_measures = bool(re.search(r"^\tdiscourageImplicitMeasures\s*$", text, re.M))
        model.auto_date_time = bool(re.search(r"annotation __PBI_TimeIntelligenceEnabled\s*=\s*1", text))
    return model
