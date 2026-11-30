"""Tests for the three checker scripts, run against the example projects in examples/.

Standard library only: python -m unittest discover -s tests -v
"""
import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
EXAMPLES = ROOT / "examples"
BRAMBLE_MODEL = EXAMPLES / "bramble-sales" / "Bramble Sales.SemanticModel"
BRAMBLE_REPORT = EXAMPLES / "bramble-sales" / "Bramble Sales.Report"
TAXI_MODEL = EXAMPLES / "nyc-taxi" / "NYC Taxi Trips.SemanticModel"
TAXI_REPORT = EXAMPLES / "nyc-taxi" / "NYC Taxi Trips.Report"
HOTEL_MODEL = EXAMPLES / "hotel-bookings" / "Hotel Bookings.SemanticModel"


def load(skill, module):
    folder = SKILLS / skill / "scripts"
    sys.path.insert(0, str(folder))
    try:
        name = f"{skill.replace('-', '_')}_{module}"
        spec = importlib.util.spec_from_file_location(name, folder / f"{module}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod          # dataclasses look the module up while the class is built
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.path.remove(str(folder))


dax = load("dax-review", "dax_lint")
star = load("star-schema-review", "model_check")
layout = load("report-layout-check", "layout_check")


def rules(findings, severity=None):
    return {f.rule for f in findings if severity is None or f.severity == severity}


def objects_for(findings, rule):
    return " | ".join(f.object for f in findings if f.rule == rule)


class DaxLintTests(unittest.TestCase):
    def test_finds_every_planted_problem(self):
        findings = dax.lint(dax.load_model(BRAMBLE_MODEL))
        self.assertEqual(rules(findings), {f"DAX0{n:02d}" for n in range(1, 12)})
        self.assertIn("Margin %", objects_for(findings, "DAX001"))
        self.assertIn("Average Price", objects_for(findings, "DAX002"))
        self.assertIn("Red Product Sales", objects_for(findings, "DAX003"))
        self.assertIn("Sales YTD", objects_for(findings, "DAX011"))
        self.assertIn("Spend Rank", objects_for(findings, "DAX005"))

    def test_clean_models_have_no_findings(self):
        for model in (TAXI_MODEL, HOTEL_MODEL):
            with self.subTest(model=model.name):
                self.assertEqual(dax.lint(dax.load_model(model)), [])

    def test_division_by_a_constant_is_not_flagged(self):
        code = dax.strip_noise('DIVIDE ( SUM ( T[Miles] ) * 60, SUM ( T[Minutes] ) ) + SUM ( T[Seconds] ) / 60')
        self.assertFalse(re.search(r"/\s*[^\d\s]", code))

    def test_strings_and_comments_are_ignored(self):
        code = dax.strip_noise('IF ( x, "a / b" ) // IFERROR ( 1 / 0 )')
        self.assertNotIn("/ b", code)
        self.assertNotIn("IFERROR", code)


class ModelCheckTests(unittest.TestCase):
    def test_finds_every_planted_problem(self):
        model = star.load_model(BRAMBLE_MODEL)
        findings = star.check(model)
        self.assertTrue({"MOD001", "MOD002", "MOD003", "MOD004", "MOD005", "MOD006", "MOD008", "MOD009",
                         "MOD011", "MOD012"} <= rules(findings))
        self.assertIn("Customer", objects_for(findings, "MOD001"))
        self.assertIn("Targets", objects_for(findings, "MOD002"))
        self.assertIn("ShipDate", objects_for(findings, "MOD008"))

    def test_reads_facts_and_dimensions(self):
        facts, dims = star.roles(star.load_model(HOTEL_MODEL))
        self.assertEqual(facts - dims, {"Bookings"})
        self.assertEqual(len(dims), 11)

    def test_clean_models_have_no_findings(self):
        for model in (TAXI_MODEL, HOTEL_MODEL):
            with self.subTest(model=model.name):
                self.assertEqual(star.check(star.load_model(model)), [])

    def test_measures_in_a_dimension_and_disconnected_tables(self):
        # MOD007 and MOD010 have no planted case in Bramble, so they are checked on a tiny model built here
        tmdl = sys.modules["tmdl"]          # the shared reader, already imported by the checkers above
        model = tmdl.Model(folder=ROOT)
        fact, dim, loose = (tmdl.Table(name=n) for n in ("Fact", "Dim", "Loose"))
        fact.columns["DimKey"] = tmdl.Column(name="DimKey", table="Fact", data_type="int64", hidden=True)
        dim.columns["DimKey"] = tmdl.Column(name="DimKey", table="Dim", data_type="int64", hidden=True, is_key=True)
        dim.measures["Count"] = tmdl.Measure(name="Count", table="Dim", expression="COUNTROWS ( Dim )")
        loose.columns["Value"] = tmdl.Column(name="Value", table="Loose", data_type="string")
        model.tables = {t.name: t for t in (fact, dim, loose)}
        model.relationships = [tmdl.Relationship(name="r", from_table="Fact", from_column="DimKey",
                                                 to_table="Dim", to_column="DimKey")]
        found = star.check(model)
        self.assertIn("Dim", objects_for(found, "MOD007"))
        self.assertIn("Loose", objects_for(found, "MOD010"))

    def test_inactive_relationship_used_by_a_measure_is_fine(self):
        model = star.load_model(TAXI_MODEL)
        inactive = [r for r in model.relationships if not r.active]
        self.assertEqual(len(inactive), 1)
        self.assertTrue(star.used_in_userelationship(model, inactive[0].from_table, inactive[0].from_column))


class LayoutCheckTests(unittest.TestCase):
    def test_every_rule_fires_on_the_broken_report(self):
        findings, pages = layout.check_report(BRAMBLE_REPORT)
        self.assertEqual(pages, 3)
        self.assertEqual(rules(findings), {f"LAY0{n:02d}" for n in range(1, 27)})
        self.assertEqual(rules(findings, "error"), {"LAY002", "LAY022"})
        self.assertIn("Stores", objects_for(findings, "LAY002"))
        self.assertIn("Store[StoreManager]", " ".join(f.message for f in findings if f.rule == "LAY022"))

    def test_clean_report_has_no_errors_or_warnings(self):
        findings, pages = layout.check_report(TAXI_REPORT)
        self.assertEqual(pages, 4)
        self.assertEqual(rules(findings, "error") | rules(findings, "warning"), set())

    def test_chart_on_a_background_shape_is_not_an_overlap(self):
        a = layout.Visual("bg", "shape", 0, 0, 500, 500)
        b = layout.Visual("c", "lineChart", 10, 10, 200, 200, alt_text="alt", title_text="t")
        self.assertEqual([f for f in layout.check_page("p", 1280, 720, [a, b]) if f.rule == "LAY001"], [])

    def test_contrast_matches_the_wcag_formula(self):
        self.assertAlmostEqual(layout.contrast("#000000", "#FFFFFF"), 21.0, places=1)
        self.assertAlmostEqual(layout.contrast("#777777", "#FFFFFF"), 4.48, places=2)

    def test_text_is_judged_against_the_shape_behind_it(self):
        panel = layout.Visual("panel", "shape", 0, 0, 300, 100, z=1, background="#16305A")
        text = layout.Visual("t", "textbox", 10, 10, 200, 40, z=2, text_runs=[("#FFFFFF", 14, False)])
        self.assertEqual([f for f in layout.check_page("p", 1280, 720, [panel, text]) if f.rule == "LAY011"], [])
        text.text_runs = [("#2B3A55", 14, False)]
        self.assertEqual(len([f for f in layout.check_page("p", 1280, 720, [panel, text]) if f.rule == "LAY011"]), 1)

    def test_colour_families(self):
        self.assertEqual(layout.hue_family("#E03C31"), "red")
        self.assertEqual(layout.hue_family("#9CC9A0"), "green")
        self.assertEqual(layout.hue_family("#1A9E8A"), "other")      # teal is not the green red-green blindness confuses
        self.assertEqual(layout.hue_family("#7A7A7A"), "neutral")

    def test_drillthrough_page_with_a_back_button_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "R.Report" / "definition" / "pages" / "p1"
            (page / "visuals" / "back").mkdir(parents=True)
            (page / "page.json").write_text(json.dumps({"name": "p1", "displayName": "Details", "width": 1280, "height": 720,
                                                        "visibility": "HiddenInViewMode",
                                                        "pageBinding": {"type": "Drillthrough"}}), encoding="utf-8")
            (page / "visuals" / "back" / "visual.json").write_text(json.dumps({
                "name": "back", "position": {"x": 10, "y": 10, "z": 1, "width": 100, "height": 40, "tabOrder": 1},
                "visual": {"visualType": "actionButton", "visualContainerObjects": {"visualLink": [{"properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "type": {"expr": {"Literal": {"Value": "'Back'"}}}}}]}}}), encoding="utf-8")
            findings, _ = layout.check_report(Path(tmp) / "R.Report")
            self.assertFalse({"LAY015", "LAY016", "LAY017"} & rules(findings))


class SkillPackageTests(unittest.TestCase):
    def test_shared_tmdl_reader_is_identical_in_both_skills(self):
        first = (SKILLS / "dax-review" / "scripts" / "tmdl.py").read_bytes()
        second = (SKILLS / "star-schema-review" / "scripts" / "tmdl.py").read_bytes()
        self.assertEqual(first, second, "edit one copy and copy it over the other")

    def test_skill_front_matter(self):
        for skill in SKILLS.iterdir():
            with self.subTest(skill=skill.name):
                text = (skill / "SKILL.md").read_text(encoding="utf-8")
                front = re.match(r"^---\n(.*?)\n---\n", text, re.S)
                self.assertIsNotNone(front)
                self.assertRegex(front.group(1), rf"(?m)^name: {re.escape(skill.name)}$")
                description = re.search(r"(?m)^description: (.+)$", front.group(1)).group(1)
                self.assertLess(len(description), 1024)
                self.assertLess(len(text.splitlines()), 500)


if __name__ == "__main__":
    unittest.main()
