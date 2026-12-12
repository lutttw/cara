# -*- coding: utf-8 -*-
"""RES1 scoring: per-doc strict set-F1, per-model + majority-vote fusion (>=2/4), live gate.

Scoring rule (frozen in prereg): one-to-one greedy matching on exact (text, type)
after whitespace-only normalization; dedup first; document-level strict set-F1 =
F1(P=#pred, G=#gold, tp). Condition (v): one-sided 95% lower t-bound = mean -
t(0.95, k-1)*SD/sqrt(k) >= 0.85.
"""
import json, os, sys, collections
import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
FLOOR = 0.85
MODELS = ['qwen2.5-7b', 'qwen3-8b', 'llama3.1-8b', 'falcon3-7b']
MAX_NEW = 600


def norm(t):
    return ''.join(str(t).split())


def dedup(items):
    return list(dict.fromkeys(items))


def strict_f1(pred, gold):
    used = set()
    tp = 0
    for g in gold:
        for i, p in enumerate(pred):
            if i in used:
                continue
            if p == g:
                used.add(i); tp += 1; break
    P, G = len(pred), len(gold)
    p_ = tp / P if P else 0.0
    r_ = tp / G if G else 0.0
    return (2 * p_ * r_ / (p_ + r_) if p_ + r_ else 0.0), tp, P, G


def main():
    gold = {json.loads(l)['id']: json.loads(l)['spans'] for l in open(os.path.join(HERE, 'resume_gold.jsonl'), encoding='utf-8')}
    docs = [json.loads(l) for l in open(os.path.join(HERE, 'resume_docs.jsonl'), encoding='utf-8')]
    ids = [d['id'] for d in docs]
    A = collections.defaultdict(dict)
    trunc = collections.Counter()
    parse_empty = collections.Counter()
    for l in open(os.path.join(HERE, 'resume_annotations.jsonl'), encoding='utf-8'):
        r = json.loads(l)
        A[r['model']][r['qid']] = r
        if r.get('n_out', 0) >= MAX_NEW:
            trunc[r['model']] += 1
        if not r.get('entities'):
            parse_empty[r['model']] += 1

    gold_sets = {i: dedup([(norm(s['text']), s['type']) for s in gold[i]]) for i in ids}
    pred_sets = {m: {i: dedup([(norm(e['text']), e['type']) for e in A[m][i].get('entities', [])])
                     for i in ids if i in A[m]} for m in MODELS}

    rows = []
    per_doc = {}
    # per-model
    for m in MODELS:
        f1s = [strict_f1(pred_sets[m][i], gold_sets[i])[0] for i in ids if i in pred_sets[m]]
        if not f1s:
            continue
        k = len(f1s); mean = float(np.mean(f1s)); sd = float(np.std(f1s, ddof=1))
        tcrit = float(stats.t.ppf(0.95, k - 1))
        bound = mean - tcrit * sd / np.sqrt(k)
        rows.append(dict(config=m, k=k, mean=mean, sd=sd, tcrit=tcrit, bound=bound,
                         verdict='PASS' if bound >= FLOOR else 'REJECT',
                         truncated=trunc.get(m, 0), empty=parse_empty.get(m, 0)))
        per_doc[m] = dict(zip(ids, f1s))
    # majority-vote fusion >= 2/4
    fused = {}
    for i in ids:
        cnt = collections.Counter()
        nmod = 0
        for m in MODELS:
            if i in pred_sets[m]:
                nmod += 1
                for it in pred_sets[m][i]:
                    cnt[it] += 1
        keep = [it for it, c in cnt.items() if nmod and c / nmod >= 0.5 - 1e-12]
        fused[i] = dedup(keep)
    ff1 = [strict_f1(fused[i], gold_sets[i])[0] for i in ids]
    k = len(ff1); mean = float(np.mean(ff1)); sd = float(np.std(ff1, ddof=1))
    tcrit = float(stats.t.ppf(0.95, k - 1))
    bound = mean - tcrit * sd / np.sqrt(k)
    rows.append(dict(config='fused(mv>=2/4)', k=k, mean=mean, sd=sd, tcrit=tcrit, bound=bound,
                     verdict='PASS' if bound >= FLOOR else 'REJECT',
                     truncated=sum(trunc.values()), empty=sum(parse_empty.values())))
    per_doc['fused'] = dict(zip(ids, ff1))

    out = dict(run='RES1', dataset='ChineseResume (ResumeNER) dev, gate sample k=60',
               floor=FLOOR, alpha_one_sided=0.05, rows=rows,
               per_doc={m: per_doc.get(m) for m in MODELS + ['fused']})
    with open(os.path.join(HERE, 'RES1_GATE_RESULT.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    lines = ['| config | k | mean | SD | t crit | lower bound | gate | truncated | empty-parse |',
             '|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        lines.append('| {config} | {k} | {mean:.3f} | {sd:.3f} | {tcrit:.3f} | {bound:.3f} | {verdict} | {truncated} | {empty} |'.format(**r))
    table = '\n'.join(lines)
    open(os.path.join(HERE, 'RES1_TABLE.md'), 'w', encoding='utf-8', newline='\n').write('# RES1 live gate\n\n' + table + '\n')
    print(table)


if __name__ == '__main__':
    main()
