import copy
import json
import sys
from pathlib import Path

EXAMPLE = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLE.parents[1]))
from engine import RuleEngine


def build_scenarios(engine, final_input):
    initial = copy.deepcopy(final_input)
    initial['data_evidence'] = {}
    initial['methodology'] = 'none'
    final = engine.evaluate(final_input)
    product_id = next(r['id'] for r in final['data_requests'] if r['label'] == '产品因子')
    one_gap = copy.deepcopy(final_input)
    one_gap['data_evidence'][product_id] = {
        'state': 'missing', 'source': '模拟：供应商产品因子尚未提供。', 'note': ''}
    conflict = copy.deepcopy(final_input)
    conflict['comparison']['system_boundary'] = 'no'
    return {
        'round1-unconfirmed': engine.evaluate(initial),
        'round2-product-gap': engine.evaluate(one_gap),
        'round3-complete': final,
        'boundary-conflict': engine.evaluate(conflict),
    }


def main():
    final_input = json.loads((EXAMPLE / 'input.json').read_text(encoding='utf-8'))
    reports = build_scenarios(RuleEngine(), final_input)
    for name, report in reports.items():
        (EXAMPLE / (name + '.json')).write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        print(f"{name}: missing={report['summary']['missing']}, "
              f"comparison={report['comparison']['status']}, "
              f"CCER={report['application']['status']}")


if __name__ == '__main__':
    main()
