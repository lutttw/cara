# -*- coding: utf-8 -*-
"""E2 分析：每模型 yes_decl / yes_alt / Δ / distractor_yes 与预注册判定。只读 outputs/。
用法：python e2_analyze.py [--write]"""
import io, os, sys, json, collections, datetime
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
LO, HI = -0.15, 0.15
DIST_LIMIT = 0.30


def load(model):
    p = os.path.join(HERE, 'outputs', 'e2_%s.jsonl' % model)
    rows = [json.loads(l) for l in io.open(p, encoding='utf-8') if l.strip()]
    return {(r['key'], r['model']): r for r in rows}


def shares(all_rows, model):
    decl = [r for r in all_rows if r['model'] == model and r['kind'] == 'decl']
    alt = [r for r in all_rows if r['model'] == model and r['kind'] == 'alt']
    dis = [r for r in all_rows if r['model'] == model and r['kind'] == 'distractor']
    yd = [r for r in decl if r['answer'] in ('是', '否')]
    ya = [r for r in alt if r['answer'] in ('是', '否')]
    ydis = [r for r in dis if r['answer'] in ('是', '否')]
    yes_decl = sum(1 for r in yd if r['answer'] == '是')
    yes_alt = sum(1 for r in ya if r['answer'] == '是')
    delta = (yes_decl / len(yd) if yd else None) - (yes_alt / len(ya) if ya else None)
    return {'n_decl_valid': len(yd), 'n_alt_valid': len(ya), 'yes_decl': round(yes_decl / len(yd), 4) if yd else None,
            'yes_alt': round(yes_alt / len(ya), 4) if ya else None,
            'delta': round(delta, 4) if delta is not None else None,
            'n_distractor_valid': len(ydis),
            'distractor_yes': round(sum(1 for r in ydis if r['answer'] == '是') / len(ydis), 4) if ydis else None,
            'invalid': len(decl) + len(alt) + len(dis) - len(yd) - len(ya) - len(ydis)}


def main():
    write = '--write' in sys.argv
    all_rows = []
    for m in ('yi', 'minicpm'):
        all_rows.extend(load(m).values())
    per = {m: shares(all_rows, m) for m in ('yi', 'minicpm')}
    ds = [per[m]['delta'] for m in ('yi', 'minicpm')]
    if all(d is not None for d in ds):
        outcome = 'supported' if all(d >= HI for d in ds) else 'not_supported' if all(d <= LO for d in ds) else 'undetermined'
    else:
        outcome = 'undetermined'
    for m in ('yi', 'minicpm'):
        per[m]['yes_bias_flag'] = bool(per[m]['distractor_yes'] is not None and per[m]['distractor_yes'] >= DIST_LIMIT)
    rec = {'record': 'E2_VERDICT', 'created': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
           'rule': 'both models delta >= +0.15 -> supported; both <= -0.15 -> not_supported; else undetermined; delta = yes(decl) - yes(alt) on valid answers',
           'per_model': per, 'outcome': outcome}
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    if write:
        io.open(os.path.join(HERE, 'E2_VERDICT.json'), 'w', encoding='utf-8', newline='\n').write(json.dumps(rec, ensure_ascii=False, indent=1) + '\n')
        print('written E2_VERDICT.json')


if __name__ == '__main__':
    main()
