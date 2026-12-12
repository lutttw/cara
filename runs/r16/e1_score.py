# -*- coding: utf-8 -*-
"""E1 打分：两臂在参照与门上的读数；条件 (i)-(iv)（参照）与 (v)（门，正式）。
用法：python e1_score.py [--formal --prereg-sha <sha>]   （--formal 读 test 金标；解释器 = conda pytorch 或默认）"""
import io, os, sys, json, hashlib, argparse, datetime, statistics, math
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, 'E1_ACCESS_LOG.txt')
PREREG_SHA = io.open(os.path.join(HERE, 'E1_PREREG.sha256'), encoding='utf-8').read().split()[0]
REL = os.environ.get('CARA_RELEASE') or os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(REL, 'scoring'))
from analyze_c1 import norm                      # noqa: E402  发布评分模块（只读导入）
from eval_v2 import dedup, match_count, f1_of    # noqa: E402
T095_19 = 1.729106                               # 预注册 §8 的 t(0.95,19)


def log(action, detail):
    with io.open(LOG, 'a', encoding='utf-8', newline='\n') as f:
        f.write('%s | score | %s | %s\n' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), action, detail))


def load_out(arm, split):
    p = os.path.join(HERE, 'outputs', 'e1_%s_%s.jsonl' % (arm, split))
    assert os.path.isfile(p), p
    rows = [json.loads(l) for l in io.open(p, encoding='utf-8') if l.strip()]
    return {r['id']: r for r in rows}


def doc_items_gold_ref(r):
    return dedup([(norm(e['text']), e['type']) for e in r['gold_entities']])


def arm_readings(out, gold_by_id):
    per, tot = {}, {'tp': 0, 'np': 0, 'ng': 0}
    for did, g in gold_by_id.items():
        r = out.get(did)
        p = dedup([(norm(e['text']), e['type']) for e in r['entities']]) if r else []
        tp = match_count(p, g, 'strict')
        per[did] = {'f1': f1_of(tp, len(p), len(g)), 'tp': tp, 'np': len(p), 'ng': len(g)}
        tot['tp'] += tp; tot['np'] += len(p); tot['ng'] += len(g)
    mean = sum(v['f1'] for v in per.values()) / len(per)
    return per, tot, mean


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--formal', action='store_true')
    ap.add_argument('--prereg-sha', default=None)
    a = ap.parse_args()
    if a.formal:
        assert a.prereg_sha == PREREG_SHA, 'prereg sha mismatch'
    refs = [json.loads(l) for l in io.open(os.path.join(HERE, 'e1_refs.jsonl'), encoding='utf-8') if l.strip()]
    gold_ref = {r['id']: doc_items_gold_ref(r) for r in refs}
    out_d0r, out_ar = load_out('d0', 'refs'), load_out('adapted', 'refs')
    _, t_d0, m_d0 = arm_readings(out_d0r, gold_ref)
    per_a, t_a, m_a = arm_readings(out_ar, gold_ref)
    dev_d0 = t_d0['np'] + t_d0['ng'] - 2 * t_d0['tp']
    dev_a = t_a['np'] + t_a['ng'] - 2 * t_a['tp']
    eta = dev_a / dev_d0 if dev_d0 else None
    degeneracy = t_a['np'] / t_a['ng'] if t_a['ng'] else None
    conds = {'i_eta': {'eta': round(eta, 4) if eta is not None else None, 'dev_adapted': dev_a, 'dev_d0': dev_d0, 'pass': bool(eta is not None and eta <= 0.5)},
             'ii_strict_refs': {'mean': round(m_a, 4), 'pass': bool(m_a >= 0.85)},
             'iii_not_above_d0': {'spurious_adapted': t_a['np'] - t_a['tp'], 'spurious_d0': t_d0['np'] - t_d0['tp'],
                                  'omitted_adapted': t_a['ng'] - t_a['tp'], 'omitted_d0': t_d0['ng'] - t_d0['tp'],
                                  'pass': bool(t_a['np'] - t_a['tp'] <= t_d0['np'] - t_d0['tp'] and t_a['ng'] - t_a['tp'] <= t_d0['ng'] - t_d0['tp'])},
             'iv_degeneracy': {'ratio': round(degeneracy, 4) if degeneracy is not None else None, 'pass': bool(degeneracy is not None and degeneracy >= 0.7)},
             'd0_refs_mean_strict': round(m_d0, 4)}
    gate = None
    if a.formal:
        base = os.path.join(os.environ.get('C1_DATA') or r'<source-data>', 'scierc', 'processed_data', 'json', 'test.json')
        split_rows = [json.loads(l) for l in io.open(base, encoding='utf-8') if l.strip()]
        gate_meta = json.load(io.open(os.path.join(HERE, 'e1_gate_split.json'), encoding='utf-8'))['gate']
        gold_gate = {}
        for p in gate_meta:
            r = split_rows[p['i']]
            ents, seen = [], set()
            for si, toks in enumerate(r['sentences']):
                for s, e, ty in r['ner'][si]:
                    tx = ' '.join(toks[s:e + 1]).strip()
                    key = (tx.lower(), ty)
                    if tx and key not in seen:
                        seen.add(key); ents.append({'text': tx, 'type': ty})
            gold_gate['GATE-' + p['doc_key']] = dedup([(norm(e['text']), e['type']) for e in ents])
        log('read test GOLD (formal scoring)', '%d gate docs' % len(gold_gate))
        out_d0g, out_ag = load_out('d0', 'gate'), load_out('adapted', 'gate')
        per_d0g, t_d0g, m_d0g = arm_readings(out_d0g, gold_gate)
        per_ag, t_ag, m_ag = arm_readings(out_ag, gold_gate)
        sd = statistics.stdev([v['f1'] for v in per_ag.values()])
        lb = m_ag - T095_19 * sd / math.sqrt(len(per_ag))
        sd0 = statistics.stdev([v['f1'] for v in per_d0g.values()])
        lb0 = m_d0g - T095_19 * sd0 / math.sqrt(len(per_d0g))
        gate = {'k': len(per_ag), 'adapted': {'mean': round(m_ag, 4), 'sd': round(sd, 4), 'lb95': round(lb, 4), 'pass': bool(lb >= 0.85)},
                'd0_comparison': {'mean': round(m_d0g, 4), 'sd': round(sd0, 4), 'lb95': round(lb0, 4), 'pass': bool(lb0 >= 0.85)}}
        conds['v_gate'] = gate['adapted']
    verdict = 'CERTIFY' if all(c.get('pass') for c in conds.values() if isinstance(c, dict) and 'pass' in c) else 'reject'
    failed = [k for k, c in conds.items() if isinstance(c, dict) and c.get('pass') is False]
    rec = {'record': 'E1_VERDICT', 'created': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
           'formal': bool(a.formal), 'prereg_sha256': PREREG_SHA,
           'conditions': conds, 'd0_gate_comparison': gate['d0_comparison'] if gate else None,
           'failed_conditions': failed, 'verdict': verdict if a.formal else None,
           'per_doc_refs_adapted': {k: round(v['f1'], 4) for k, v in sorted(per_a.items())}}
    for p in ('E1_OPERANDS.json', 'E1_VERDICT.json'):
        io.open(os.path.join(HERE, p), 'w', encoding='utf-8', newline='\n').write(json.dumps(rec, ensure_ascii=False, indent=1) + '\n')
    log('scored', 'formal=%s verdict=%s failed=%s' % (a.formal, rec['verdict'], failed))
    print(json.dumps({k: rec[k] for k in ('conditions', 'failed_conditions', 'verdict')}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
