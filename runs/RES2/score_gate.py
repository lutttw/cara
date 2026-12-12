# -*- coding: utf-8 -*-
"""RES2 scoring: live condition-(v) gate on the 100 test docs (LoRA configuration)."""
import json, os, sys
import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
FLOOR = 0.85


def norm(t):
    return ''.join(str(t).split())


def dedup(items):
    return list(dict.fromkeys(items))


def strict_f1(pred, gold):
    used = set(); tp = 0
    for g in gold:
        for i, p in enumerate(pred):
            if i in used:
                continue
            if p == g:
                used.add(i); tp += 1; break
    P, G = len(pred), len(gold)
    p_ = tp / P if P else 0.0
    r_ = tp / G if G else 0.0
    return (2 * p_ * r_ / (p_ + r_) if p_ + r_ else 0.0)


def main():
    gold = {json.loads(l)['id']: json.loads(l)['spans'] for l in open(os.path.join(HERE, 'test_gold.jsonl'), encoding='utf-8')}
    pred = {json.loads(l)['qid']: json.loads(l) for l in open(os.path.join(HERE, 'test_annotations.jsonl'), encoding='utf-8')}
    ids = [i for i in gold if i in pred]
    f1s = []
    for i in ids:
        p = dedup([(norm(e['text']), e['type']) for e in pred[i].get('entities', [])])
        g = dedup([(norm(s['text']), s['type']) for s in gold[i]])
        f1s.append(strict_f1(p, g))
    k = len(f1s)
    mean = float(np.mean(f1s)); sd = float(np.std(f1s, ddof=1))
    tcrit = float(stats.t.ppf(0.95, k - 1))
    bound = mean - tcrit * sd / np.sqrt(k)
    out = dict(run='RES2', dataset='ChineseResume test, gate sample k=%d' % k, floor=FLOOR,
               config='qwen2.5-7b + LoRA (dev-adapted)',
               k=k, mean=mean, sd=sd, tcrit=tcrit, bound=bound,
               verdict='PASS' if bound >= FLOOR else 'REJECT', per_doc=dict(zip(ids, f1s)))
    json.dump(out, open(os.path.join(HERE, 'RES2_GATE_RESULT.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('k=%d mean=%.4f sd=%.4f tcrit=%.3f bound=%.4f -> %s' % (k, mean, sd, tcrit, bound, out['verdict']))


if __name__ == '__main__':
    main()
