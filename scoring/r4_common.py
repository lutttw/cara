# -*- coding: utf-8 -*-
"""第四轮修订（2026-12-01）公共模块：臂加载、vcap、实体/关系统计、聚合。
被 compute_composition.py / compute_acceptance_matrix.py / compute_relation_layer.py / compute_oc.py 等引用。"""
import os, sys, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RES = os.path.join(HERE, '..', 'outputs', 'CONCORD')   # release: annotation .jsonl inputs live in outputs/CONCORD
DATA = os.path.join(HERE, '..', 'data')
RUNS = os.path.join(HERE, '..', 'runs', 'CONCORD')     # release: JSON run records live in runs/CONCORD
from eval_v2 import load_batch, dedup, match_count, f1_of, is_cut
from analyze_c1 import norm
from label_models import M4, doc_f1, boot_ci, paired_boot, build_votes
from detect_bench import match_pairs, ds_posteriors
from s2_rule_matrix import prefix_verb, WL_CIV

DOCS = {'heldout': os.path.join('CONCORD', 'civ_heldout.jsonl'), 'pool': os.path.join('CONCORD', 'civ_pool.jsonl')}
# (臂名, 标注文件, 是否加校验层)
ARMS = {
    'heldout': [('proto', 'civ_heldout_d0.jsonl', False), ('rand_raw', 'civ_heldout_rand.jsonl', False),
                ('rand_rules', 'civ_heldout_rand.jsonl', True), ('b6_raw', 'civ_heldout_b6.jsonl', False),
                ('b6_rules', 'civ_heldout_b6.jsonl', True), ('boot_raw', 'civ_heldout_boot.jsonl', False),
                ('boot_rules', 'civ_heldout_boot.jsonl', True), ('zo_raw', 'civ_heldout_zo.jsonl', False),
                ('zo_rules', 'civ_heldout_zo.jsonl', True), ('opro_raw', 'civ_heldout_opro.jsonl', False),
                ('opro_rules', 'civ_heldout_opro.jsonl', True), ('opro_rand_raw', 'civ_heldout_opro_rand.jsonl', False),
                ('opro_rand_rules', 'civ_heldout_opro_rand.jsonl', True)],
    'pool': [('proto', 'civ_pool_d0.jsonl', False), ('rand_raw', 'civ_pool_rand.jsonl', False),
             ('rand_rules', 'civ_pool_rand.jsonl', True)],
}


def vcap(meta, A):
    MD = {d['id']: d for d in meta}
    return {m: {q: dict(a, entities=[e for e in a['entities'] if not (e['type'] == 'Capability' and not prefix_verb(MD[q], norm(e['text']), WL_CIV))])
                for q, a in v.items()} for m, v in A.items()}


def load_arm(split, name, ann, rules):
    meta, A = load_batch(ann, DOCS[split], M4, results_dir=RES)
    return meta, (vcap(meta, A) if rules else A)


def ent_stats(meta, A):
    """实体层：strict（文档级均值，对模型取平均）、bootstrap CI、loose、全类型与 Capability 的 错放/边界/漏标、ρ、guard、截断。"""
    d = doc_f1(meta, A)
    ci = boot_ci(sorted(d.values()))
    spur = bd = miss = cs = cb = cm = 0
    ncap = gcap = ncut = nann = 0
    loose = []
    for dd in meta:
        q = dd['id']
        G = dedup([(norm(e['text']), e['type']) for e in dd['gold_entities']])
        cg = [x for x in G if x[1] == 'Capability']
        for m in A:
            if q not in A[m]:
                continue
            a = A[m][q]
            P = dedup([(norm(e['text']), e['type']) for e in a['entities']])
            labs, used = match_pairs(P, G)
            spur += labs.count('错放'); bd += labs.count('边界'); miss += len(G) - len(used)
            cp = [x for x in P if x[1] == 'Capability']
            ncap += len(cp); gcap += len(cg)
            labs2, used2 = match_pairs(cp, cg)
            cs += labs2.count('错放'); cb += labs2.count('边界'); cm += len(cg) - len(used2)
            ncut += int(bool(is_cut(a))); nann += 1
            loose.append(f1_of(match_count(P, G, 'loose'), len(P), len(G)))
    per_model = {}
    for m in A:
        dm = doc_f1(meta, {m: A[m]})
        if dm:
            per_model[m] = round(sum(dm.values()) / len(dm), 4)
    return dict(strict=round(sum(d.values()) / len(d), 4) if d else None, lo=num4(ci['lo']), hi=num4(ci['hi']),
                loose=round(sum(loose) / len(loose), 4) if loose else None,
                spur=spur, bd=bd, miss=miss, dev=spur + bd + miss, per_annotation=round((spur + bd + miss) / nann, 2) if nann else None,
                cap_spur=cs, cap_bd=cb, cap_miss=cm,
                rho=round(cs / (cs + cm), 4) if cs + cm else None,
                rho_incl=round((cs + cb) / (cs + cb + cm), 4) if cs + cb + cm else None,
                guard=round(ncap / gcap, 4) if gcap else None, cut=ncut, n_ann=nann, per_model=per_model), d


def num4(x):
    return round(float(x), 4) if x == x else None


def rel_stats(meta, A, typed=True):
    """关系层 strict F1：文档级（对模型取平均）+ 逐模型；typed=False 时忽略关系类型。"""
    per, per_model = {}, collections.defaultdict(list)
    for dd in meta:
        q = dd['id']
        gr = set((norm(r['h']), norm(r['t']), r['type'] if typed else '') for r in dd['gold_relations'])
        fs = []
        for m in A:
            if q not in A[m]:
                continue
            pr = set((norm(r['h']), norm(r['t']), r['type'] if typed else '') for r in A[m][q].get('relations', []))
            f = f1_of(len(gr & pr), len(pr), len(gr))
            fs.append(f); per_model[m].append(f)
        if fs:
            per[q] = sum(fs) / len(fs)
    ci = boot_ci(sorted(per.values())) if per else dict(lo=0, hi=0)
    return dict(strict=round(sum(per.values()) / len(per), 4) if per else None, lo=num4(ci['lo']), hi=num4(ci['hi']), n=len(per),
                per_model={m: round(sum(v) / len(v), 4) for m, v in per_model.items()})


def mv_fused(meta, A, thr):
    """多数投票（≥ thr 票份）融合为单一标注（实体与关系分别投票）；返回 {'mv': {qid: {...}}} 与逐文档 F1。"""
    items, Y = build_votes(meta, A, M4)
    keep = collections.defaultdict(list)
    for (q, it), v in zip(items, Y.mean(1)):
        if v >= thr - 1e-12:
            keep[q].append({'text': it[0], 'type': it[1]})
    rkeep = collections.defaultdict(list)
    for d in meta:
        q = d['id']
        cnt = collections.Counter()
        nmod = 0
        for m in A:
            if q in A[m]:
                nmod += 1
                for r in A[m][q].get('relations', []):
                    cnt[(norm(r['h']), norm(r['t']), r['type'])] += 1
        if nmod:
            for k, c in cnt.items():
                if c / nmod >= thr - 1e-12:
                    rkeep[q].append({'h': k[0], 't': k[1], 'type': k[2]})
    fused = {'mv': {d['id']: {'qid': d['id'], 'entities': keep.get(d['id'], []), 'relations': rkeep.get(d['id'], [])} for d in meta}}
    d = doc_f1(meta, fused)
    return fused, d


def ds_fused(meta, A, thr):
    items, Y = build_votes(meta, A, M4)
    ds = ds_posteriors(meta, A, M4)
    keep = collections.defaultdict(list)
    for q, it in items:
        if ds.get((q, it), 1.0) >= thr - 1e-12:
            keep[q].append({'text': it[0], 'type': it[1]})
    fused = {'ds': {d['id']: {'qid': d['id'], 'entities': keep.get(d['id'], []), 'relations': []} for d in meta}}
    return fused, doc_f1(meta, fused)


def pb(a, b):
    """paired bootstrap a − b（{qid: F1}）。"""
    p = paired_boot(a, b)
    return dict(mean=num4(p['mean']), lo=num4(p['lo']), hi=num4(p['hi']))


def dump(name, obj):
    json.dump(obj, open(os.path.join(RUNS, name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'-> runs/CONCORD/{name}')
