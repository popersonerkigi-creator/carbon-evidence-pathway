import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


class EnglishDisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = read("web/terms.en.json")

    def test_rule_and_inventory_fields(self):
        for rule in read("data/rules-current.json"):
            values = [rule[k] for k in ("group", "name", "trigger", "joint_results", "conditions", "data", "providers")]
            values.extend(item["label"] for item in rule["requirements"])
            for value in values:
                with self.subTest(rule=rule["code"], field=value):
                    self.assertTrue(self.terms.get(value))

    def test_credit_evidence_fields_and_routes(self):
        routes = set()
        for item in read("data/ccer-information.json"):
            routes.add(self.terms[item["route"]])
            for field in ("label", "basis", "comparison_use", "ccer_use", "needed_by"):
                with self.subTest(item=item["id"], field=field):
                    self.assertTrue(self.terms.get(item[field]))
        self.assertEqual(routes, {"Direct reuse", "Methodology-aligned conversion", "LCA-only retention", "New verification evidence"})
