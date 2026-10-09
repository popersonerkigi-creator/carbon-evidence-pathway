import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import InputError, RuleEngine


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine=RuleEngine()

    def task(self,active='F03'):
        return {'project':{'name':'test'}, 'factors':[{'code':r['code'],'state':'applicable' if r['code']==active else 'not_applicable'} for r in self.engine.rules],
                'comparison':{k:'yes' for k in ('functional_equivalence','reference_period','system_boundary','calculation_method')},
                'data_evidence':{},'methodology':'none'}

    def complete(self,payload):
        rows=self.engine.evaluate(payload)['data_requests']
        payload['data_evidence']={r['id']:{'state':'available','source':'test input; not a project record'} for r in rows}
        return payload

    def ccer(self,ids):
        p=self.task();p.update({'methodology':'CCER-06-001-V01','measure_ids':ids,'measure_scope':'appendix_a',
            'activities':{'demolition':'no','waste':'no','reuse':'no'}});return p

    def test_dimensions_and_public_data_scope(self):
        m=self.engine.metadata()
        self.assertEqual((len(m['factors']),len(m['standard_coverage']),len(m['information_types']),len(m['measures'])),(23,15,29,9))
        self.assertTrue(all('source_notes' not in r for r in m['factors']))
        self.assertEqual(len(m['data_hashes']['rules-current-codex.json']),64)
        self.assertEqual(sum(r['basis']=='概括性内容覆盖' for r in m['standard_coverage']),3)

    def test_missing_default(self):
        r=self.engine.evaluate(self.task())
        self.assertEqual(r['comparison']['status'],'additional_information_required')
        self.assertEqual(r['summary']['missing'],r['summary']['data_items'])

    def test_all_items_complete(self):
        r=self.engine.evaluate(self.complete(self.task()))
        self.assertEqual(r['comparison']['status'],'eligible_for_comparison')

    def test_one_item_missing_still_blocks(self):
        p=self.complete(self.task());next(iter(p['data_evidence'].values()))['state']='missing'
        self.assertEqual(self.engine.evaluate(p)['comparison']['status'],'additional_information_required')

    def test_conflict_has_priority(self):
        p=self.task();p['comparison']['system_boundary']='no'
        self.assertEqual(self.engine.evaluate(p)['comparison']['status'],'not_directly_comparable')

    def test_pending_factor_blocks(self):
        p=self.complete(self.task());p['factors'][0]['state']='unconfirmed'
        self.assertEqual(self.engine.evaluate(p)['comparison']['status'],'additional_information_required')

    def test_no_applicable_factor(self):
        self.assertEqual(self.engine.evaluate(self.task(active='none'))['comparison']['status'],'additional_information_required')

    def test_identical_labels_merge_without_losing_rules(self):
        p=self.task('F01');p['factors'][5]['state']='applicable'
        r=self.engine.evaluate(p)
        self.assertEqual(len({d['id'] for d in r['data_requests']}),len(r['data_requests']))
        for row in r['data_requests']:
            self.assertTrue(row['providers']);self.assertTrue(row['supported_judgements'])

    def test_removed_rule_data_does_not_block(self):
        p=self.complete(self.task('F03'));p['factors'][2]['state']='not_applicable';p['factors'][10]['state']='applicable'
        self.complete(p)
        self.assertEqual(self.engine.evaluate(p)['comparison']['status'],'eligible_for_comparison')

    def test_9_measures_core_counts(self):
        for i,count in [(1,25),(2,25),(3,27),(4,25),(5,27),(6,27),(7,28),(8,28),(9,28)]:
            with self.subTest(measure=i):
                r=self.engine.evaluate(self.ccer([i]))['ccer_routing']
                self.assertEqual(r['core_count'],count)
                self.assertEqual(r['conditional_count'],0)

    def test_core_route_counts(self):
        r=self.engine.evaluate(self.ccer([7]))['ccer_routing']
        self.assertEqual(r['route_counts'],{'可直接沿用':3,'需按方法学转换':10,'生命周期专用':6,'CCER新增证据':9})

    def test_all_measures_deduplicated(self):
        p=self.ccer(list(range(1,10)));p['activities']['reuse']='yes'
        r=self.engine.evaluate(p)['ccer_routing']
        self.assertEqual(r['core_count'],28);self.assertEqual(len(r['items']),29)
        self.assertEqual(len({i['id'] for i in r['items']}),29)

    def test_conditional_pending_and_confirmed(self):
        p=self.ccer([1]);p['activities']={'demolition':'yes','waste':'unconfirmed','reuse':'no'}
        r=self.engine.evaluate(p)['ccer_routing'];lookup={i['id']:i for i in r['items']}
        self.assertEqual(lookup['I17']['trigger'],'conditional_confirmed')
        self.assertEqual(lookup['I18']['trigger'],'conditional_unconfirmed')
        self.assertNotIn('I19',lookup)

    def test_outside_appendix_cannot_be_overridden(self):
        p=self.task();p.update({'methodology':'CCER-06-001-V01','measure_scope':'outside_appendix_a',
          'method_answers':{c['id']:'yes' for c in self.engine.config['methods'][1]['checks']}})
        r=self.engine.evaluate(p)
        self.assertEqual(r['application']['status'],'not_applicable_to_methodology')
        self.assertFalse(r['ccer_routing']['items'])

    def test_measure_selection_not_admission_confirmation(self):
        self.assertEqual(self.engine.evaluate(self.ccer([1]))['application']['status'],'evidence_incomplete')

    def test_missing_measure_match_cannot_proceed(self):
        p=self.ccer([]);p['method_answers']={c['id']:'yes' for c in self.engine.config['methods'][1]['checks']}
        self.assertEqual(self.engine.evaluate(p)['application']['status'],'evidence_incomplete')

    def test_all_checks_yes_proceeds_to_documentation(self):
        p=self.ccer([1]);p['method_answers']={c['id']:'yes' for c in self.engine.config['methods'][1]['checks']}
        self.assertEqual(self.engine.evaluate(p)['application']['status'],'proceed_to_documentation')

    def test_office_preset(self):
        r=self.engine.evaluate(self.engine.presets[0])
        self.assertEqual((r['summary']['applicable'],r['summary']['pending']),(12,2))
        self.assertEqual(sum(f['state']=='not_applicable' for f in r['input']['factors']),9)
        self.assertEqual(r['application']['status'],'not_applicable_to_methodology')

    def test_does_not_modify_input(self):
        p=self.task();before=copy.deepcopy(p);self.engine.evaluate(p);self.assertEqual(before,p)

    def test_invalid_inputs(self):
        changes=[lambda p:p['factors'].pop(),lambda p:p['factors'].append(p['factors'][0]),
            lambda p:p['factors'][0].update(state=[]),lambda p:p.update(measure_ids=[True]),
            lambda p:p.update(data_evidence={'x':{'state':'available'}}),
            lambda p:p.update(comparison=[]),lambda p:p.update(methodology='other'),
            lambda p:p.update(methodology=[]),lambda p:p.update(measure_scope=[])]
        for change in changes:
            p=self.task();change(p)
            with self.assertRaises(InputError):self.engine.evaluate(p)


if __name__=='__main__':unittest.main()
