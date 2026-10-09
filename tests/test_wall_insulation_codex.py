import json
import runpy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import RuleEngine


class WallInsulationDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        example = ROOT / 'examples' / 'wall-insulation-codex'
        cls.input = json.loads((example / 'input-codex.json').read_text(encoding='utf-8'))
        build = runpy.run_path(str(example / 'replay-codex.py'))['build_scenarios']
        cls.reports = build(RuleEngine(), cls.input)

    def test_rule_and_information_counts(self):
        report = self.reports['round3-complete']
        self.assertEqual(report['summary']['applicable'], 14)
        self.assertEqual(report['summary']['pending'], 0)
        self.assertEqual(report['summary']['data_items'], 49)

    def test_initial_information_is_unconfirmed(self):
        report = self.reports['round1-unconfirmed']
        self.assertEqual(report['summary']['missing'], 49)
        self.assertEqual(report['comparison']['status'], 'additional_information_required')

    def test_one_missing_product_factor_blocks(self):
        report = self.reports['round2-product-gap']
        self.assertEqual(report['summary']['missing'], 1)
        self.assertEqual(report['missing_information'][0]['label'], '产品因子')
        self.assertEqual(report['comparison']['status'], 'additional_information_required')

    def test_complete_information_allows_comparison(self):
        report = self.reports['round3-complete']
        self.assertEqual(report['summary']['missing'], 0)
        self.assertEqual(report['comparison']['status'], 'eligible_for_comparison')

    def test_boundary_conflict_blocks_complete_case(self):
        report = self.reports['boundary-conflict']
        self.assertEqual(report['summary']['missing'], 0)
        self.assertEqual(report['comparison']['status'], 'not_directly_comparable')

    def test_ccer_proof_remains_incomplete(self):
        report = self.reports['round3-complete']
        self.assertEqual(report['application']['status'], 'evidence_incomplete')
        self.assertTrue(all(c['answer'] == 'unconfirmed' for c in report['application']['checks']))

    def test_core_and_conditional_routes(self):
        routes = self.reports['round3-complete']['ccer_routing']
        self.assertEqual(routes['core_count'], 25)
        self.assertEqual(routes['conditional_count'], 1)
        conditional = [r for r in routes['items'] if r['trigger'] != 'core']
        self.assertEqual(conditional[0]['id'], 'I18')
        self.assertEqual(conditional[0]['trigger'], 'conditional_confirmed')

    def test_sources_are_explicitly_synthetic(self):
        self.assertIn('非真实项目', self.input['project']['name'])
        self.assertTrue(all('纯模拟，非真实证据' in r['source']
                            for r in self.input['data_evidence'].values()))


if __name__ == '__main__':
    unittest.main()
