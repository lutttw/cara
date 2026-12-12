# -*- coding: utf-8 -*-
"""民用语料终评（对应军版 final_eval.py / FINAL.json）：全部臂统一为同一 schema。
输出 results/FINAL_CIV.json：
  repair: {arm: {strict, loose, spur, bd, miss, cap_spur, ci, cost, pool, note, paired}}
          paired = 与 paired_ref（rand_rules）的文档级配对 bootstrap（lo/hi/mean，正=本臂更好）
  final_config: rand_rules；缺失臂跳过并记录 MISSING（不编造）。
臂（留出集 50 篇，document-level）：
  7B 团队:  proto(D0) / rand_raw / rand_rules(+vcap) / zo_raw / zo_rules / b6_raw / b6_rules
           / boot_raw / boot_rules(队列14) / sc(GPU k=3, ≥2/3) / conf_filter(队列12)
  聚合:     mv / ds / glad / cl
  API:      judge_filter / ds_direct / ds_b6_raw / ds_b6_rules / ds_sc3 / ds_sc4
           / ds_selfrefine / ds_adjudicate
用法：python final_eval_civ.py
"""
import os, sys, json, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_c1 import norm
from eval_v2 import load_batch, dedup, match_count, f1_of
from label_models import M4, doc_f1, boot_ci, paired_boot, num, posteriors
from label_models import aggregate as lm_aggregate
from s2_rule_matrix import prefix_verb, WL_CIV
from detect_bench import match_pairs

RES = os.path.join(HERE, '..', 'outputs', 'CONCORD')   # release: annotation inputs live in outputs/CONCORD
RUNS = os.path.join(HERE, '..', 'runs', 'CONCORD')     # release: FINAL_CIV.json record is written here
DOCS = os.path.join('CONCORD', 'civ_heldout.jsonl')    # release: corpus meta lives in data/CONCORD/
MISSING = []


def jl(name):
    p = os.path.join(RES, name)
    if not os.path.exists(p):
        MISSING.append(name)
        return None
    return json.load(open(p, encoding='utf-8'))


def apply_vcap(meta, A):
    MD = {d['id']: d for d in meta}
    B = {}
    for m, v in A.items():
        B[m] = {}
        for q, a in v.items():
            ents = [e for e in a['entities']
                    if not (e['type'] == 'Capability' and not prefix_verb(MD[q], norm(e['text']), WL_CIV))]
            B[m][q] = dict(a, entities=ents)
    return B


def counts(meta, A):
    """错放/边界/漏标（严格匹配口径，4 模型累计）。"""
    G = {d['id']: dedup([(norm(e['text']), e['type']) for e in d['gold_entities']]) for d in meta}
    spur = bd = miss = cap_spur = 0
    loose = []
    for m, v in A.items():
        for q, a in v.items():
            p = dedup([(norm(e['text']), e['type']) for e in a['entities']])
            g = G[q]
            labs, used = match_pairs(p, g)
            spur += sum(1 for x in labs if x == '错放')
            bd += sum(1 for x in labs if x == '边界')
            miss += len(g) - len(used)
            cap_spur += sum(1 for e in p if e[1] == 'Capability' and (e[0], e[1]) not in {(x[0], x[1]) for x in g})
            loose.append(f1_of(match_count(p, g, 'loose'), len(p), len(g)))
    return spur, bd, miss, cap_spur, (sum(loose) / len(loose) if loose else float('nan'))


def arm(meta, A, d_ref, cost, pool, ref_name=None):
    d = doc_f1(meta, A)
    mean = sum(d.values()) / len(d)
    spur, bd, miss, cap_spur, loose = counts(meta, A)
    pb = paired_boot(d_ref, d) if d_ref is not None else None
    r = {'strict': num(mean), 'loose': num(loose), 'spur': spur, 'bd': bd, 'miss': miss, 'cap_spur': cap_spur,
         'ci': {k: num(v) for k, v in boot_ci(sorted(d.values())).items()},
         'cost': cost, 'pool': pool, 'note': '', 'paired_vs': ref_name or ('proto' if d_ref is Ds_global.get('proto') else 'rand_rules')}
    if pb:
        r['paired'] = {'lo': num(pb['lo']), 'hi': num(pb['hi']), 'mean': num(pb['mean'])}
    return r, d


Ds_global = {}


def load_api(fn, tag):
    p = os.path.join(RES, fn)
    if not os.path.exists(p):
        MISSING.append(fn)
        return None
    A = collections.defaultdict(dict)
    for l in open(p, encoding='utf-8'):
        r = json.loads(l)
        A[tag][r['qid']] = {'qid': r['qid'], 'model': tag, 'entities': r.get('entities', [])}
    return dict(A)


def main():
    out = {'final_config': 'rand_rules', 'paired_ref': 'rand_rules', 'n_docs_heldout': 50, 'missing': []}
    mH, AH = load_batch('civ_heldout_rand.jsonl', DOCS, M4, results_dir=RES)
    R = {}
    Ds = {}

    # ---------- 7B 团队臂 ----------
    mD, AD = load_batch('civ_heldout_d0.jsonl', DOCS, M4, results_dir=RES)
    r, Ds['proto'] = arm(mD, AD, None, '1×', '7B', ref_name='—')
    R['proto'] = r

    _, AR = load_batch('civ_heldout_rand.jsonl', DOCS, M4, results_dir=RES)
    r, _ = arm(mH, AR, Ds['proto'], '1×', '7B', ref_name='proto')
    R['rand_raw'] = r
    ARr = apply_vcap(mH, AR)
    r, Ds['rand_rules'] = arm(mH, ARr, Ds['proto'], '1×', '7B', ref_name='proto')
    R['rand_rules'] = r

    dref = Ds['rand_rules']
    for nm, fn, rules in (('opro_raw', 'civ_heldout_opro.jsonl', False), ('opro_rules', 'civ_heldout_opro.jsonl', True),
                          ('opro_rand_raw', 'civ_heldout_opro_rand.jsonl', False), ('opro_rand_rules', 'civ_heldout_opro_rand.jsonl', True),
                          ('zo_raw', 'civ_heldout_zo.jsonl', False), ('zo_rules', 'civ_heldout_zo.jsonl', True),
                          ('b6_raw', 'civ_heldout_b6.jsonl', False), ('b6_rules', 'civ_heldout_b6.jsonl', True),
                          ('boot_raw', 'civ_heldout_boot.jsonl', False), ('boot_rules', 'civ_heldout_boot.jsonl', True)):
        p = os.path.join(RES, fn)
        if not os.path.exists(p) or sum(1 for _ in open(p, encoding='utf-8')) < 200:
            MISSING.append(fn if not os.path.exists(p) else fn + ' (<200)')
            continue
        _, AX = load_batch(fn, DOCS, M4, results_dir=RES)
        if rules:
            AX = apply_vcap(mH, AX)
        r, _ = arm(mH, AX, dref, '1×', '7B', ref_name='rand_rules')
        R[nm] = r

    # GPU SC（k=3 采样，≥2/3 多数）
    p = os.path.join(RES, 'civ_heldout_d0_sc.jsonl')
    if os.path.exists(p) and sum(1 for _ in open(p, encoding='utf-8')) >= 600:
        cnt = collections.defaultdict(collections.Counter)
        for l in open(p, encoding='utf-8'):
            row = json.loads(l)
            for it in {(norm(e['text']), e['type']) for e in row['entities']}:
                cnt[row['qid']][it] += 1
        V = {'sc': {q: {'qid': q, 'model': 'sc', 'entities': [{'text': a, 'type': b} for (a, b), n in c.items() if n >= 2], 'relations': []}
                    for q, c in cnt.items()}}
        r, _ = arm(mH, V, dref, '3×', '7B', ref_name='rand_rules')
        R['sc'] = r
    else:
        MISSING.append('civ_heldout_d0_sc.jsonl (<600)')

    # conf 过滤（V1 指南输出的自评置信度，阈值扫描取最好）
    p = os.path.join(RES, 'civ_heldout_rand_conf.jsonl')
    if os.path.exists(p) and sum(1 for _ in open(p, encoding='utf-8')) >= 200:
        scores = {}
        for l in open(p, encoding='utf-8'):
            r2 = json.loads(l)
            sc = r2.get('scores') or r2.get('conf') or {}
            scores[(r2['model'], r2['qid'])] = ({int(k): v for k, v in sc.items()} if isinstance(sc, dict) else {i: v for i, v in enumerate(sc)})
        best = None
        for tau in (60, 70, 80, 90, 95, 100):
            AC = {m: {q: dict(a, entities=[e for i, e in enumerate(a['entities']) if scores.get((m, q), {}).get(i, 100) >= tau])
                      for q, a in v.items()} for m, v in AR.items()}
            d = doc_f1(mH, AC)
            mean = sum(d.values()) / len(d)
            if best is None or mean > best[0]:
                best = (mean, tau, AC)
        if best:
            r, _ = arm(mH, best[2], dref, '1×+打分', '7B', ref_name='rand_rules')
            r['note'] = f'tau={best[1]} (heldout-tuned)'
            R['conf_filter'] = r
    else:
        MISSING.append('civ_heldout_rand_conf.jsonl (未出数)')

    # ---------- 聚合基线（阈值在留出扫，宽松上界） ----------
    meta, A0 = load_batch('civ_heldout_d0.jsonl', DOCS, M4, results_dir=RES)
    items, Y, post = posteriors(meta, A0, M4)
    for key, nm, cost in (('mv', 'mv', '4×'), ('ds', 'ds', '4×'), ('glad', 'glad', '4×'), ('mace', 'mace', '4×')):
        best = None
        for thr in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]:
            Ax = lm_aggregate(post[key], thr)
            d = doc_f1(meta, Ax)
            if not d:
                continue
            mean = sum(d.values()) / len(d)
            if best is None or mean > best[0]:
                best = (mean, thr, Ax)
        if best:
            r, _ = arm(meta, best[2], dref, cost, '7B', ref_name='rand_rules')
            r['note'] = f'tau={best[1]} (heldout-tuned)'
            R[nm] = r
        else:
            MISSING.append(f'aggregate:{key}')
    try:
        import cl_baseline as CB
        items_cl, _, PP = CB.oof_probs(meta, A0)
        post_cl = {k: float(v) for k, v in zip(items_cl, PP)}
        best = None
        for thr in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]:
            Ax = lm_aggregate(post_cl, thr)
            d = doc_f1(meta, Ax)
            if not d:
                continue
            mean = sum(d.values()) / len(d)
            if best is None or mean > best[0]:
                best = (mean, thr, Ax)
        if best:
            r, _ = arm(meta, best[2], dref, '4×', '7B', ref_name='rand_rules')
            r['note'] = f'tau={best[1]} (heldout-tuned)'
            R['cl'] = r
    except Exception as ex:
        MISSING.append(f'cl: {ex}')

    # judge 过滤
    jp_path = os.path.join(RES, 'civ_judge_d0_ds.jsonl')
    if os.path.exists(jp_path):
        bad = {}
        for l in open(jp_path, encoding='utf-8'):
            r2 = json.loads(l)
            bad[(r2['qid'], r2['model'])] = set(r2.get('bad', []))
        AJ = {}
        for m, v in AD.items():
            AJ[m] = {}
            for q, a in v.items():
                b = bad.get((q, m), set())
                AJ[m][q] = dict(a, entities=[e for i, e in enumerate(a['entities']) if i not in b])
        r, _ = arm(meta, AJ, dref, '1×+裁判', '7B', ref_name='rand_rules')
        R['judge_filter'] = r

    # ---------- API 强模型臂 ----------
    for nm, fn, tag, rules, cost in (
            ('ds_direct', 'api_direct_civ.jsonl', 'ds-direct', False, 'API'),
            ('ds_b6_raw', 'api_b6_civ.jsonl', 'ds-b6', False, 'API'),
            ('ds_b6_rules', 'api_b6_civ.jsonl', 'ds-b6', True, 'API'),
            ('ds_selfrefine', 'api_selfrefine_civ.jsonl', 'ds-selfrefine', False, '2×API'),
            ('ds_adjudicate', 'api_adjudicate_civ.jsonl', 'ds-adjudicate', False, '4×+API')):
        AX = load_api(fn, tag)
        if not AX:
            continue
        if rules:
            AX = apply_vcap(mH, AX)
        r, _ = arm(mH, AX, dref, cost, '强模型', ref_name='rand_rules')
        R[nm] = r
    for nm, fn, tag, cost, rules in (('ds_bootguid', 'api_bootguid_civ.jsonl', 'ds-bootguid', 'API+选例', False),
                                     ('ds_opro', 'api_oproguid_civ.jsonl', 'ds-opro', '5×API+优化', False),
                                     ('ds_rand_raw', 'api_rand_civ.jsonl', 'ds-rand', 'API', False),
                                     ('ds_rand_rules', 'api_rand_civ.jsonl', 'ds-rand', 'API', True),
                                     ('ds_opro_rand_raw', 'api_opro_rand_civ.jsonl', 'ds-opro-rand', 'API', False),
                                     ('ds_opro_rand_rules', 'api_opro_rand_civ.jsonl', 'ds-opro-rand', 'API', True)):
        AX = load_api(fn, tag)
        if not AX:
            continue
        if rules:
            AX = apply_vcap(mH, AX)
        r, _ = arm(mH, AX, dref, cost, '强模型', ref_name='rand_rules')
        R[nm] = r
    p = os.path.join(RES, 'api_sc_civ.jsonl')
    if os.path.exists(p):
        cnt = collections.defaultdict(collections.Counter)
        for l in open(p, encoding='utf-8'):
            r2 = json.loads(l)
            for it in {(norm(e['text']), e['type']) for e in r2['entities']}:
                cnt[r2['qid']][it] += 1
        for t in (3, 4):
            V = {'ds-sc': {q: {'qid': q, 'model': 'ds-sc', 'entities': [{'text': a, 'type': b} for (a, b), n in c.items() if n >= t], 'relations': []}
                           for q, c in cnt.items()}}
            r, _ = arm(mH, V, dref, '5×API', '强模型', ref_name='rand_rules')
            R[f'ds_sc{t}'] = r

    out['repair'] = R
    out['missing'] = MISSING
    json.dump(out, open(os.path.join(RUNS, 'FINAL_CIV.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    for nm, r in R.items():
        pb = r.get('paired', {})
        print(f"{nm:<16s} strict={r['strict']:.4f} [{r['ci']['lo']:.4f},{r['ci']['hi']:.4f}] "
              f"| spur={r['spur']} bd={r['bd']} miss={r['miss']} | 终版−它 {pb.get('mean', 0):+.4f}")
    print('缺失:', MISSING)
    print('runs/CONCORD/FINAL_CIV.json 已出')


if __name__ == '__main__':
    main()
