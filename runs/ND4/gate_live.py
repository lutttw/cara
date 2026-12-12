# -*- coding: utf-8 -*-
"""E1 / ND4 — live condition-(v) gate on HacRED (Chinese, human-verified gold).

Runs the actual acceptance-gate predicate on the HacRED transfer probe's annotation
outputs (the paper only ever *simulated* this gate). For each of the 12
(arm x model) configurations:
  - per-document strict set-F1 on the 40 real documents (HacRED human-verified gold,
    HacRED-native type scheme, exactly as in the probe),
  - the reference reading on the 20 synthetic references (probe definition,
    demo references excluded for the rand arm),
  - condition (v): one-sided 95% lower t-bound = mean - t(0.95, k-1) * SD / sqrt(k)
    with k = 40 documents; pass iff bound >= 0.85.
All scoring functions are imported unchanged from the probe's own analyzers
(analyze_c1.norm, eval_v2.dedup/match_count/f1_of, detect_bench.match_pairs) so the
F1 definition is identical to HACRED_TRANSFER.json.

Usage:
  python gate_live.py --dry 2      # dry run on 2 real docs, prints match details
  python gate_live.py              # full run, writes E1_GATE_RESULT.json + table
"""
import os, sys, json, collections, argparse
import numpy as np
from scipy import stats

C1 = r'data/hacred_probe'
SRC = os.path.join(C1, 'src')
sys.path.insert(0, SRC)
from analyze_c1 import norm                      # noqa: E402
from eval_v2 import dedup, match_count, f1_of     # noqa: E402
from detect_bench import match_pairs             # noqa: E402

HIV = r'.'
DATA = os.path.join(C1, 'data')
RES = os.path.join(C1, 'results')
M4 = ['qwen2.5-7b', 'qwen3-8b', 'llama3.1-8b', 'falcon3-7b']
ARMS = [('d0', 'hc_d0.jsonl'), ('b6', 'hc_b6.jsonl'), ('rand', 'hc_rand.jsonl')]
DEMO_REFS = {'rand': {'REF-HACRED-711', 'REF-HACRED-705'}}
FLOOR = 0.85


def per_doc_f1(pred_entities, gold):
    pred = dedup([(norm(e['text']), e['type']) for e in pred_entities])
    return f1_of(match_count(pred, gold, 'strict'), len(pred), len(gold)), pred


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', type=int, default=0)
    args = ap.parse_args()

    docs = [json.loads(l) for l in open(os.path.join(DATA, 'docs_hacred_mixed.jsonl'), encoding='utf-8')]
    byid = {d['id']: d for d in docs}
    G = {d['id']: dedup([(norm(e['text']), e['type']) for e in d['gold_entities']]) for d in docs}
    refs_all = [d['id'] for d in docs if not d.get('real')]
    real_all = [d['id'] for d in docs if d.get('real')]
    real = real_all[:args.dry] if args.dry else real_all

    A = {}
    for arm, fn in ARMS:
        p = os.path.join(RES, fn)
        Aa = collections.defaultdict(dict)
        for l in open(p, encoding='utf-8'):
            r = json.loads(l)
            Aa[r['model']][r['qid']] = r
        A[arm] = Aa

    rows = []
    for arm, _ in ARMS:
        refs = [q for q in refs_all if q not in DEMO_REFS.get(arm, set())]
        for m in M4:
            real_f1s = []
            for q in real:
                f1, pred = per_doc_f1(A[arm][m][q].get('entities', []), G[q])
                real_f1s.append(f1)
                if args.dry:
                    labs, used = match_pairs(pred, G[q])
                    print(f'[dry] {arm}/{m}/{q}: pred={len(pred)} gold={len(G[q])} '
                          f'f1={f1:.4f} correct={sum(1 for lb in labs if lb == "正确")} used={len(used)}')
            ref_f1s = []
            for q in refs:
                f1, _ = per_doc_f1(A[arm][m][q].get('entities', []), G[q])
                ref_f1s.append(f1)
            k = len(real_f1s)
            mean = float(np.mean(real_f1s)); sd = float(np.std(real_f1s, ddof=1))
            tcrit = float(stats.t.ppf(0.95, k - 1)) if k > 1 else float('nan')
            bound = mean - tcrit * sd / np.sqrt(k) if k > 1 else float('nan')
            ref_mean = float(np.mean(ref_f1s)) if ref_f1s else float('nan')
            rows.append(dict(arm=arm, model=m, k=k, ref_mean=ref_mean,
                             real_mean=mean, real_sd=sd, tcrit=tcrit, bound=bound,
                             verdict=('PASS' if bound >= FLOOR else 'REJECT'),
                             ref_would_pass=bool(ref_mean >= FLOOR)))

    if args.dry:
        print(f'[dry] rows: {len(rows)} (expected 12)')
        return

    out = dict(run='ND4/E1', purpose='live condition-(v) gate on HacRED (Chinese, human-verified gold)',
               floor=FLOOR, k_docs=len(real), one_sided_alpha=0.05, rows=rows)
    out['summary'] = dict(
        pairs=len(rows),
        ref_readings_clearing_floor=sum(1 for r in rows if r['ref_would_pass']),
        gate_pass=sum(1 for r in rows if r['verdict'] == 'PASS'),
        gate_reject=sum(1 for r in rows if r['verdict'] == 'REJECT'),
    )
    with open(os.path.join(HIV, 'E1_GATE_RESULT.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    lines = ['| arm | model | k | ref reading | real mean | real SD | t crit | lower bound | gate |',
             '|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        lines.append('| {arm} | {model} | {k} | {ref_mean:.3f} | {real_mean:.3f} | {real_sd:.3f} | '
                     '{tcrit:.3f} | {bound:.3f} | {verdict} |'.format(**r))
    table = '\n'.join(lines)
    with open(os.path.join(HIV, 'E1_TABLE.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('# E1 live gate — per-configuration readings\n\n' + table + '\n')
    print(table)
    print('summary:', json.dumps(out['summary']))


if __name__ == '__main__':
    main()
