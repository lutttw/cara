# -*- coding: utf-8 -*-
r"""runs/r25 (added in revision). Document-level bootstrap intervals for the monotone-condition
(iii') count operands, per MONOTONE_BOOTSTRAP_PREREG.md (hash re-checked before any annotation is
read). Run from the root of a copy of the release tree:
    python monotone_bootstrap.py
Writes runs/r25/MONOTONE_BOOTSTRAP.json. Read-only except that one output file."""
import hashlib, json, os, sys, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'scoring'))
from analyze_c1 import norm
from eval_v2 import dedup, load_batch
from detect_bench import match_pairs
from label_models import M4, doc_f1
from label_models import aggregate as lm_aggregate
from r4_common import mv_fused
from s2_rule_matrix import prefix_verb, WL_CIV

B, SEED = 2000, 20261219
HERE = os.path.dirname(os.path.abspath(__file__))


def pin_check():
    p = os.path.join(HERE, 'MONOTONE_BOOTSTRAP_PREREG.md')
    h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    rec = open(os.path.join(HERE, 'MONOTONE_BOOTSTRAP_PREREG.sha256'), encoding='utf-8').read().split()[0]
    assert h == rec, (h, rec)
    return h


def apply_vcap(meta, A):
    MD = {d['id']: d for d in meta}
    return {m: {q: dict(a, entities=[e for e in a['entities']
             if not (e['type'] == 'Capability' and not prefix_verb(MD[q], norm(e['text']), WL_CIV))])
             for q, a in v.items()} for m, v in A.items()}


def per_doc_counts(meta, A):
    G = {d['id']: dedup([(norm(e['text']), e['type']) for e in d['gold_entities']]) for d in meta}
    out = {}
    for d in meta:
        q = d['id']
        spur = bd = miss = 0
        for m, v in A.items():
            a = v.get(q)
            if a is None:
                continue
            p = dedup([(norm(e['text']), e['type']) for e in a['entities']])
            g = G[q]
            labs, used = match_pairs(p, g)
            spur += sum(1 for x in labs if x == '错放')
            bd += sum(1 for x in labs if x == '边界')
            miss += len(g) - len(used)
        out[q] = (spur, bd, miss)
    return out


def boot(dcf, dcu, n_docs, B=B, seed=SEED):
    d = np.array([dcf.get(q, (0, 0, 0))[k] - dcu.get(q, (0, 0, 0))[k] for q in sorted(set(dcf) | set(dcu)) for k in range(3)]
                 ).reshape(-1, 3)
    rng = np.random.default_rng(seed)
    n = d.shape[0]
    idx = rng.multinomial(n, np.full(n, 1.0 / n), size=B)
    rep = {}
    for k, name in enumerate(('spurious', 'boundary', 'omission')):
        draws = idx @ d[:, k]
        rep[name] = {'final': int(sum(v[k] for v in dcf.values())), 'unrevised': int(sum(v[k] for v in dcu.values())),
                     'diff': int(d[:, k].sum()),
                     'lo': float(np.quantile(draws, 0.025)), 'hi': float(np.quantile(draws, 0.975))}
    return rep


def jl(p):
    rows = collections.defaultdict(dict)
    for l in open(p, encoding='utf-8'):
        r = json.loads(l)
        rows[r['model']][r['qid']] = r
    return {m: dict(v) for m, v in rows.items()}


def main():
    prereg_sha = pin_check()
    out = {'record': 'MONOTONE_BOOTSTRAP', 'prereg_sha256': prereg_sha, 'B': B, 'seed': SEED,
           'level': 0.95, 'reading': 'percentile interval of the per-document count difference '
           '(final - unrevised); entirely below zero = the no-increase verdict has a bootstrap margin',
           'environment': {'numpy': __import__('importlib.metadata', fromlist=['version']).version('numpy'),
                           'python': sys.version.split()[0]}, 'sites': {}}

    # ---- V18 batches A/B ----
    lex_ids = {}
    docs_all = [json.loads(l) for l in open(os.path.join(ROOT, 'data', 'V18', 'v18_docs_all_280.jsonl'), encoding='utf-8')]
    man = json.load(open(os.path.join(ROOT, 'runs', 'V18', 'V18_BATCH_MANIFEST.json'), encoding='utf-8'))
    OP = json.load(open(os.path.join(ROOT, 'runs', 'V18', 'V18_OPERANDS.json'), encoding='utf-8'))
    for tag in ('A', 'B'):
        ids = man['batches'][tag]['ids']
        byid = {d['id']: d for d in docs_all}
        assert all(i in byid for i in ids)
        meta = [byid[i] for i in ids]
        assert [d['id'] for d in meta] == ids
        U = jl(os.path.join(ROOT, 'outputs', 'V18', 'v18_%s_U.jsonl' % tag))
        R = apply_vcap(meta, jl(os.path.join(ROOT, 'outputs', 'V18', 'v18_%s_R.jsonl' % tag)))
        mean_R = sum(doc_f1(meta, R).values()) / len(meta)
        assert abs(mean_R - OP['batches'][tag]['R']['strict']) < 2e-4, (tag, mean_R)
        Fu, _ = mv_fused(meta, U, 0.3)
        Fr, _ = mv_fused(meta, R, 0.3)
        cu, cr = per_doc_counts(meta, U), per_doc_counts(meta, R)
        cfu, cfr = per_doc_counts(meta, Fu), per_doc_counts(meta, Fr)
        for name, cA, cB, opA, opB in (('R_vs_U', cr, cu, OP['batches'][tag]['R'], OP['batches'][tag]['U']),
                                       ('F_r_vs_F_u', cfr, cfu, OP['batches'][tag]['F_r'], OP['batches'][tag]['F_u'])):
            for k, t in (('spur', 'spurious'), ('bd', 'boundary'), ('miss', 'omission')):
                assert sum(v[{'spurious': 0, 'boundary': 1, 'omission': 2}[t]] for v in cA.values()) == opA[k], (tag, name, t)
                assert sum(v[{'spurious': 0, 'boundary': 1, 'omission': 2}[t]] for v in cB.values()) == opB[k], (tag, name, t)
        out['sites']['V18_%s_R_vs_U' % tag] = boot(cr, cu, len(meta))
        out['sites']['V18_%s_F_r_vs_F_u' % tag] = boot(cfr, cfu, len(meta))

    # ---- E9 (prospective 50) ----
    EOP = json.load(open(os.path.join(ROOT, 'runs', 'E9', 'E9_OPERANDS.json'), encoding='utf-8'))
    meta = [json.loads(l) for l in open(os.path.join(ROOT, 'data', 'E9', 'e9_batch.jsonl'), encoding='utf-8') if l.strip()]
    d0 = jl(os.path.join(ROOT, 'outputs', 'E9', 'e9_ann_d0.jsonl'))
    gd = apply_vcap(meta, jl(os.path.join(ROOT, 'outputs', 'E9', 'e9_ann_gold_demo.jsonl')))
    mean_gd = sum(doc_f1(meta, gd).values()) / len(meta)
    assert abs(mean_gd - EOP['rows']['gold_demo_rule']['prospective']['strict']) < 2e-4, mean_gd
    cd0, cgd = per_doc_counts(meta, d0), per_doc_counts(meta, gd)
    for c, key in ((cd0, 'd0'), (cgd, 'gold_demo_rule')):
        op = EOP['rows'][key]['prospective']
        for k, t in (('spur', 'spurious'), ('bd', 'boundary'), ('miss', 'omission')):
            assert sum(v[{'spurious': 0, 'boundary': 1, 'omission': 2}[t]] for v in c.values()) == op[k], (key, t)
    out['sites']['E9_gold_demo_rule_vs_d0'] = boot(cgd, cd0, len(meta))

    # ---- ND1 certificate batch ----
    NOP = json.load(open(os.path.join(ROOT, 'runs', 'ND1', 'ND1_OPERANDS.json'), encoding='utf-8'))
    RULE = json.load(open(os.path.join(ROOT, 'runs', 'ND1', 'rules', 'ND1_RULE_TABLE.json'), encoding='utf-8'))['table']
    meta = [json.loads(l) for l in open(os.path.join(ROOT, 'runs', 'ND1', 'batches', 'cert', 'batch.jsonl'), encoding='utf-8') if l.strip()]
    MD = {d['id']: d for d in meta}
    SPAN_LEAD = __import__('re').compile(r'(提供|支持|具备|实现|拥有|包括)[^，。；、：]{0,8}$')

    def pv(d, text):
        t = norm(text)
        if SPAN_LEAD.search(t):
            return True
        for s in d['sentences']:
            ns_ = norm(s)
            start = 0
            while True:
                i = ns_.find(t, start)
                if i < 0:
                    break
                pre = __import__('re').split(r'[，。；、：]', ns_[:i])[-1]
                if any(pre.endswith(v) for v in RULE):
                    return True
                start = i + 1
        return False

    A0 = jl(os.path.join(ROOT, 'runs', 'ND1', 'annotations', 'cert_A0.jsonl'))
    A1 = jl(os.path.join(ROOT, 'runs', 'ND1', 'annotations', 'cert_A1.jsonl'))
    A2 = {m: {q: dict(a, entities=[e for e in a['entities'] if not (e['type'] == 'Capability' and not pv(MD[q], e['text']))])
              for q, a in v.items()} for m, v in A1.items()}
    for name, A, arm in (('A0', A0, 'A0'), ('A1', A1, 'A1'), ('A2', A2, 'A2')):
        mean = sum(doc_f1(meta, A).values()) / len(meta)
        assert abs(mean - NOP['arms'][arm]['strict']) < 2e-4, (arm, mean)
    c0, c1, c2 = per_doc_counts(meta, A0), per_doc_counts(meta, A1), per_doc_counts(meta, A2)
    for c, arm in ((c0, 'A0'), (c1, 'A1'), (c2, 'A2')):
        op = NOP['arms'][arm]
        for k, t in (('spur', 'spurious'), ('bd', 'boundary'), ('miss', 'omission')):
            assert sum(v[{'spurious': 0, 'boundary': 1, 'omission': 2}[t]] for v in c.values()) == op[k], (arm, t)
    out['sites']['ND1_cert_A1_vs_A0'] = boot(c1, c0, len(meta))
    out['sites']['ND1_cert_A2_vs_A0'] = boot(c2, c0, len(meta))

    d = os.path.join(ROOT, 'runs', 'r25')
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, 'MONOTONE_BOOTSTRAP.json')
    json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('written', p)
    for s, rep in out['sites'].items():
        print('%-26s %s' % (s, ' | '.join('%s diff %+d [%.0f, %.0f]' % (t, r['diff'], r['lo'], r['hi']) for t, r in rep.items())))


if __name__ == '__main__':
    main()
