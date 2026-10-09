from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

VERSION = '1.0.0-rc1'
FACTOR_STATES = {'applicable', 'not_applicable', 'unconfirmed'}
CHECK_STATES = {'yes', 'no', 'unconfirmed'}
DATA_STATES = {'available', 'missing', 'unconfirmed'}
CHECK_IDS = ('functional_equivalence', 'reference_period', 'system_boundary', 'calculation_method')
CHECK_NAMES = dict(zip(CHECK_IDS, ('功能与服务', '参考研究期', '系统边界', '计算方法')))
COMMON_IDS = {f'I{i:02}' for i in range(1, 29)} - {'I17', 'I18', 'I19'}


class InputError(ValueError):
    pass


def state(value, allowed, field):
    if not isinstance(value, str) or value not in allowed:
        raise InputError(f'{field}: invalid state')
    return value


class RuleEngine:
    def __init__(self, data_dir=None):
        self.data_dir = Path(data_dir or Path(__file__).with_name('data'))
        def read(name):
            return json.loads((self.data_dir / name).read_text(encoding='utf-8'))
        self.rules = read('rules-current-codex.json')
        self.standards = read('standard-coverage-codex.json')
        self.information = read('ccer-information-codex.json')
        self.measures = read('ccer-measures-codex.json')
        self.config = read('method-checks-codex.json')
        self.presets = read('presets-codex.json')
        self.provenance = read('data-provenance-codex.json')
        self.rule_by_code = {r['code']: r for r in self.rules}
        self.data_ids = {d['id'] for r in self.rules for d in r['requirements']}
        if len(self.rules) != 23 or len(self.rule_by_code) != 23:
            raise RuntimeError('23 unique rules required')
        if len(self.standards) != 15 or len(self.information) != 29 or len(self.measures) != 9:
            raise RuntimeError('Reference data dimensions do not match the manuscript')

    def metadata(self):
        return {'version': VERSION, 'factors': self.rules, 'standard_coverage': self.standards,
                'information_types': self.information, 'measures': self.measures,
                'methods': self.config['methods'], 'comparison_checks': self.config['comparison_checks'],
                'presets': self.presets, 'provenance': self.provenance,
                'data_hashes': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in sorted(self.data_dir.glob('*.json'))}}

    def normalise(self, payload):
        if not isinstance(payload, dict):
            raise InputError('JSON object required')
        factors = payload.get('factors')
        if not isinstance(factors, list):
            raise InputError('All 23 factors are required')
        seen, clean = set(), []
        for row in factors:
            if not isinstance(row, dict) or not isinstance(row.get('code'), str):
                raise InputError('Each factor requires a code')
            code = row['code']
            if code not in self.rule_by_code or code in seen:
                raise InputError('Unknown or duplicate factor: ' + code)
            seen.add(code)
            clean.append({'code': code, 'state': state(row.get('state'), FACTOR_STATES, code),
                          'note': str(row.get('note', ''))[:5000]})
        if seen != set(self.rule_by_code):
            raise InputError('Screen all 23 factors exactly once')
        comparison = payload.get('comparison', {})
        evidence = payload.get('data_evidence', {})
        answers = payload.get('method_answers', {})
        activities = payload.get('activities', {})
        project = payload.get('project', {})
        for name, value in [('comparison', comparison), ('data_evidence', evidence),
                            ('method_answers', answers), ('activities', activities), ('project', project)]:
            if not isinstance(value, dict):
                raise InputError(name + ' must be an object')
        for key, value in evidence.items():
            if key not in self.data_ids or not isinstance(value, dict):
                raise InputError('Unknown or malformed data item: ' + str(key))
            state(value.get('state'), DATA_STATES, key)
        method = payload.get('methodology', 'none')
        if not isinstance(method, str) or method not in {'none', 'CCER-06-001-V01'}:
            raise InputError('Unsupported methodology')
        ids = payload.get('measure_ids', [])
        if not isinstance(ids, list) or any(type(i) is not int or i not in range(1, 10) for i in ids):
            raise InputError('Measure ids must be integers 1 to 9')
        scope = payload.get('measure_scope', 'unconfirmed')
        if not isinstance(scope, str) or scope not in {'unconfirmed', 'appendix_a', 'outside_appendix_a'}:
            raise InputError('Invalid measure scope')
        if scope == 'outside_appendix_a' and ids:
            raise InputError('Outside-Appendix-A scope cannot include Appendix-A measures')
        return {'factors': clean,
                'comparison': {k: state(comparison.get(k, 'unconfirmed'), CHECK_STATES, k) for k in CHECK_IDS},
                'data_evidence': {k: {'state': v['state'], 'source': str(v.get('source', ''))[:5000],
                                      'note': str(v.get('note', ''))[:5000]} for k, v in evidence.items()},
                'methodology': method,
                'method_answers': {c['id']: state(answers.get(c['id'], 'unconfirmed'), CHECK_STATES, c['id'])
                                   for c in self.config['methods'][1]['checks']} if method != 'none' else {},
                'measure_ids': sorted(set(ids)), 'measure_scope': scope,
                'activities': {k: state(activities.get(k, 'unconfirmed'), CHECK_STATES, k)
                               for k in ('demolition', 'waste', 'reuse')},
                'project': {str(k): str(v)[:5000] for k, v in project.items()}}

    def requests(self, factors, evidence):
        merged = {}
        for factor in factors:
            if factor['state'] != 'applicable':
                continue
            rule = self.rule_by_code[factor['code']]
            for d in rule['requirements']:
                row = merged.setdefault(d['id'], {'id': d['id'], 'label': d['label'], 'rules': [],
                    'supported_judgements': [], 'providers': []})
                row['rules'].append(rule['code'])
                for field, value in [('supported_judgements', rule['joint_results']), ('providers', rule['providers'])]:
                    if value not in row[field]:
                        row[field].append(value)
        for row in merged.values():
            row.update(evidence.get(row['id'], {'state': 'unconfirmed', 'source': '', 'note': ''}))
        return list(merged.values())

    def ccer_routes(self, request):
        ids, activities = request['measure_ids'], request['activities']
        if request['methodology'] == 'none' or not ids or request['measure_scope'] == 'outside_appendix_a':
            return {'items': [], 'core_count': 0, 'conditional_count': 0, 'route_counts': {}}
        core = set(COMMON_IDS)
        if any(i in {3, 5, 6, 7, 8, 9} for i in ids):
            core |= {'I17', 'I18'}
        if any(i >= 7 for i in ids):
            core.add('I29')
        out = []
        for item in self.information:
            if item['id'] in core:
                out.append({**item, 'trigger': 'core'})
            else:
                activity = {'I17': 'demolition', 'I18': 'waste', 'I19': 'reuse'}.get(item['id'])
                if activity and activities[activity] != 'no':
                    out.append({**item, 'trigger': 'conditional_confirmed' if activities[activity] == 'yes'
                                else 'conditional_unconfirmed'})
        return {'items': out, 'core_count': len(core), 'conditional_count': len(out) - len(core),
                'route_counts': dict(Counter(i['route'] for i in out if i['trigger'] == 'core'))}

    def evaluate(self, payload):
        request = self.normalise(payload)
        data = self.requests(request['factors'], request['data_evidence'])
        missing = [r for r in data if r['state'] != 'available']
        reasons = []
        conflicts = [k for k, v in request['comparison'].items() if v == 'no']
        if conflicts:
            status = 'not_directly_comparable'; reasons = ['比较条件存在已确认冲突：' + '、'.join(CHECK_NAMES[k] for k in conflicts)]
        else:
            if not data: reasons.append('尚无适用规则形成数据要求。')
            if any(v == 'unconfirmed' for v in request['comparison'].values()): reasons.append('比较条件尚待核实。')
            if any(f['state'] == 'unconfirmed' for f in request['factors']): reasons.append('规则适用性尚待确认。')
            if missing: reasons.append(f'{len(missing)}项必要信息缺失或待核实。')
            status = 'additional_information_required' if reasons else 'eligible_for_comparison'
            if not reasons: reasons = ['比较条件相容，适用规则所需信息已具备。']
        app_status, app_reasons = 'not_assessed', ['未选择CCER预筛。']
        checks = []
        if request['methodology'] != 'none':
            checks = [{**c, 'answer': request['method_answers'][c['id']]}
                      for c in self.config['methods'][1]['checks']]
            if request['measure_scope'] == 'outside_appendix_a':
                next(c for c in checks if c['id'] == 'ccer_2d')['answer'] = 'no'
            elif request['measure_scope'] != 'appendix_a' or not request['measure_ids']:
                measure_check = next(c for c in checks if c['id'] == 'ccer_2d')
                if measure_check['answer'] != 'no':
                    measure_check['answer'] = 'unconfirmed'
            failed = [c for c in checks if c['answer'] == 'no']
            pending = [c for c in checks if c['answer'] == 'unconfirmed']
            if failed:
                app_status = 'not_applicable_to_methodology'
                app_reasons = [c['clause'] + '：' + c['label_zh'] for c in failed]
            elif pending:
                app_status = 'evidence_incomplete'
                app_reasons = [c['clause'] + '：' + c['label_zh'] for c in pending]
            else:
                app_status = 'proceed_to_documentation'; app_reasons = ['配置的适用条件已确认，可继续编制申报材料。']
        active = [self.rule_by_code[f['code']] for f in request['factors'] if f['state'] == 'applicable']
        return {'engine_version': VERSION, 'input': request, 'data_hashes': self.metadata()['data_hashes'],
                'comparison': {'status': status, 'reasons': reasons, 'checks': request['comparison']},
                'application': {'status': app_status, 'reasons': app_reasons, 'checks': checks},
                'data_requests': data, 'missing_information': missing,
                'requirements': {'joint_results': list(dict.fromkeys(r['joint_results'] for r in active)),
                                 'conditions': list(dict.fromkeys(r['conditions'] for r in active))},
                'rules': [{**self.rule_by_code[f['code']], 'state': f['state'], 'note': f['note']}
                          for f in request['factors'] if f['state'] != 'not_applicable'],
                'ccer_routing': self.ccer_routes(request),
                'summary': {'screened': 23, 'applicable': sum(f['state'] == 'applicable' for f in request['factors']),
                            'pending': sum(f['state'] == 'unconfirmed' for f in request['factors']),
                            'data_items': len(data), 'missing': len(missing)}}


def load_engine():
    return RuleEngine()
