# -*- coding: utf-8 -*-
"""经典"标签模型 / 真值推断"方法（众包主流家族）作为检测器与聚合器，与本文方法同口径对比（纯 CPU）。

成员（Zheng et al. 2017 真值推断基准里的代表家族）：
  MV   多数投票（平均票）
  DS   Dawid-Skene（两类：每标注者灵敏度/特异度 + 估计先验；与检测基准同一实现 detect_bench.ds_posteriors）
  MACE（Hovy et al., NAACL 2013：每标注者"知情"概率 + 不知情时的标签分布，EM）
  GLAD（Whitehill et al., NIPS 2009：条目难度 α × 标注者能力 β，EM）
条目宇宙 = 四名标注者抽取项的并集；每名标注者对每个条目投 0/1（没抽 = 0）。
检测：已抽条目上后验 p(真=1) < τ 则报警；修复：只保留后验 ≥ τ 的条目。
τ 在归纳集（pilot 50 篇）上选优后冻结，留出集（held-out 50 篇）只报告——选优与报告严格分开。
用法：python label_models.py      → results/mainstream_label_models.json
"""
import os, sys, json, math, random, collections
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_c1 import norm
from eval_v2 import load_batch, dedup, match_count, f1_of
from repair_compare import summarize
from detect_bench import ds_posteriors, match_pairs, prf

RES = os.path.join(HERE, '..', 'runs', 'CONCORD')   # release: module __main__ dumps its JSON record here
M4 = ['qwen2.5-7b', 'qwen3-8b', 'llama3.1-8b', 'falcon3-7b']
KEYS = ('mv', 'ds', 'mace', 'glad')
DEV, HO = ('pilot_docs.jsonl', 'rep_b0.jsonl'), ('heldout_docs.jsonl', 'rep_ho_b0.jsonl')
TAUS = (0.05, 0.10, 0.15, 0.20, 0.30, 0.35, 0.50, 0.60, 0.75, 0.90)


# ------------------------------ 标签模型 ------------------------------
def build_votes(meta, A, models):
    items = sorted({(q, it) for m in models for q, a in A[m].items() for it in {(norm(e['text']), e['type']) for e in a['entities']}})
    sets = {m: {q: {(norm(e['text']), e['type']) for e in a['entities']} for q, a in A[m].items()} for m in models}
    Y = np.array([[1.0 if it in sets[m][q] else 0.0 for m in models] for q, it in items])
    return items, Y


def sig(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))


def mace_post(Y, iters=80):
    """MACE：标签 ∈ {0,1}。知情时给出真值，不知情时按标注者自己的"乱标分布"抽标签。"""
    N, M = Y.shape
    th = np.full(M, 0.8); sp = np.full((M, 2), 0.5); pi = 0.5
    post = np.full(N, 0.5)
    for _ in range(iters):
        know1 = np.where(Y == 1, th, (1 - th) * sp[:, 0])       # P(v | 真=1)
        know0 = np.where(Y == 0, th, (1 - th) * sp[:, 1])       # P(v | 真=0)
        l1 = math.log(pi) + np.log(know1 + 1e-12).sum(1); l0 = math.log(1 - pi) + np.log(know0 + 1e-12).sum(1)
        post = 1.0 / (1.0 + np.exp(np.clip(l0 - l1, -50, 50)))
        resp = post[:, None] * np.where(Y == 1, th, 0) / (know1 + 1e-12) + (1 - post[:, None]) * np.where(Y == 0, th, 0) / (know0 + 1e-12)
        th = (resp.sum(0) + 1) / (N + 2)
        for l in (0, 1):
            sp[:, l] = ((1 - resp) * (Y == l)).sum(0) + 1
        sp = sp / sp.sum(1, keepdims=True)
        pi = post.mean()
    return post


def glad_post(Y, iters=80):
    """GLAD：p(v=1) = σ(α_i β_j)（真=1），p(v=1) = 1−σ(α_i β_j)（真=0）；M 步对 α、β 做一维网格坐标上升（取对数似然最大）。"""
    N, M = Y.shape
    GA = np.exp(np.linspace(np.log(0.05), np.log(12.0), 90)); GB = np.linspace(-4.0, 4.0, 81)
    a = np.ones(N); b = np.ones(M); pi = 0.5
    post = np.full(N, 0.5)
    for _ in range(iters):
        S = sig(np.outer(a, b))
        l1 = math.log(pi) + (Y * np.log(S) + (1 - Y) * np.log(1 - S)).sum(1)
        l0 = math.log(1 - pi) + (Y * np.log(1 - S) + (1 - Y) * np.log(S)).sum(1)
        post = 1.0 / (1.0 + np.exp(np.clip(l0 - l1, -50, 50)))
        pi = post.mean()
        q = post[:, None]
        best, bestv = a.copy(), np.full(N, -np.inf)
        for g in GA:                                   # α_i
            Sg = sig(np.outer(np.full(N, g), b))
            v = (q * (Y * np.log(Sg) + (1 - Y) * np.log(1 - Sg)) + (1 - q) * (Y * np.log(1 - Sg) + (1 - Y) * np.log(Sg))).sum(1)
            m = v > bestv; best[m] = g; bestv[m] = v[m]
        a = best
        best, bestv = b.copy(), np.full(M, -np.inf)
        for g in GB:                                   # β_j
            Sg = sig(np.outer(a, np.full(M, g)))
            v = (q * (Y * np.log(Sg) + (1 - Y) * np.log(1 - Sg)) + (1 - q) * (Y * np.log(1 - Sg) + (1 - Y) * np.log(Sg))).sum(0)
            m = v > bestv; best[m] = g; bestv[m] = v[m]
        b = best
    return post


def posteriors(meta, A, models):
    items, Y = build_votes(meta, A, models)
    ds = ds_posteriors(meta, A, models)
    out = {'mv': Y.mean(1), 'ds': np.array([ds.get((q, it), 1.0) for q, it in items]),
           'mace': mace_post(Y), 'glad': glad_post(Y)}
    return items, Y, {k: {(q, it): float(v) for (q, it), v in zip(items, p)} for k, p in out.items()}


# ------------------------------ 评估 ------------------------------
def detect_eval(meta, A, models, flags):
    """flags[k] = {qid: {条目}}（条目级报警）。返回检错 P/R/F1 与共享/个别错误召回。"""
    G = {d['id']: dedup([(norm(e['text']), e['type']) for e in d['gold_entities']]) for d in meta}
    P = {m: {q: dedup([(norm(e['text']), e['type']) for e in a['entities']]) for q, a in A[m].items()} for m in models}
    Pset = {m: {q: set(v) for q, v in P[m].items()} for m in models}
    tp = collections.Counter(); fp = collections.Counter(); fn = collections.Counter()
    hit = collections.Counter(); truth = collections.Counter(); n_miss = 0
    for m in models:
        for q in P[m]:
            pred, gold = P[m][q], G[q]
            labs, used = match_pairs(pred, gold)
            others = [o for o in models if o != m and q in Pset[o]]
            for i, it in enumerate(pred):
                bad = labs[i] != '正确'
                shared = sum(1 for o in others if it not in Pset[o][q]) <= 1 and len(others) >= 2
                if bad:
                    truth['共享' if shared else '个别'] += 1
                for k, F in flags.items():
                    f = it in F.get(q, ())
                    if f and bad: tp[k] += 1
                    elif f and not bad: fp[k] += 1
                    elif (not f) and bad: fn[k] += 1
                    if bad and f: hit[(k, '共享' if shared else '个别')] += 1
            n_miss += len(gold) - len(used)
    res = {}
    for k in flags:
        Pp, Rr, F1 = prf(tp[k], fp[k], fn[k])
        res[k] = dict(P=Pp, R=Rr, F1=F1, tp=tp[k], fp=fp[k], fn=fn[k],
                      shared=hit[(k, '共享')] / max(1, truth['共享']), idio=hit[(k, '个别')] / max(1, truth['个别']))
    return res, dict(shared=truth['共享'], idio=truth['个别'], n_miss=n_miss)


def flags_at(post, tau):
    F = {}
    for (q, it), p in post.items():
        if p < tau: F.setdefault(q, set()).add(it)
    return F


def doc_f1(meta, A):
    o = {}
    for d in meta:
        q = d['id']; g = dedup([(norm(e['text']), e['type']) for e in d['gold_entities']])
        fs = []
        for m in A:
            if q in A[m]:
                p = dedup([(norm(e['text']), e['type']) for e in A[m][q]['entities']])
                fs.append(f1_of(match_count(p, g, 'strict'), len(p), len(g)))
        if fs: o[q] = sum(fs) / len(fs)
    return o


def boot_ci(vals, n=1000, seed=2026):
    rng = random.Random(seed); L = len(vals); ms = []
    if not L:
        return dict(lo=0.0, hi=0.0)
    for _ in range(n):
        ms.append(sum(vals[rng.randrange(L)] for _ in range(L)) / L)
    ms.sort()
    return dict(lo=ms[int(0.025 * n)], hi=ms[int(0.975 * n) - 1])


def paired_boot(a, b, n=1000, seed=2026):
    """逐文档配对差 a−b 的 bootstrap 95% 区间（a、b 均为 {qid: 严格F1}）。"""
    ks = sorted(set(a) & set(b)); d = [a[k] - b[k] for k in ks]
    c = boot_ci(d, n, seed)
    c['mean'] = sum(d) / len(d) if d else 0.0
    return c


def aggregate(post, tau):
    V = {}
    for (q, it), p in post.items():
        if p >= tau:
            V.setdefault(q, {'qid': q, 'model': 'agg', 'entities': [], 'relations': []})['entities'].append({'text': it[0], 'type': it[1]})
    return {'agg': V}


def arm_stats(meta, A):
    s = summarize('', meta, A)
    return dict(strict=s['strict'], loose=s['loose'], spur=s['spur'], bd=s['bd'], miss=s['miss'], cap_spur=s['cap_spur'])


def num(x):                      # nan 视为 -1，便于选优比较
    return x if x == x else -1.0


if __name__ == '__main__':
    out, data = {}, {}
    for tag, (docs, ann) in (('dev', DEV), ('ho', HO)):
        meta, A = load_batch(ann, docs, M4)
        items, Y, posts = posteriors(meta, A, M4)
        G = {d['id']: set(dedup([(norm(e['text']), e['type']) for e in d['gold_entities']])) for d in meta}
        truth = np.array([1.0 if it in G[q] else 0.0 for q, it in items])
        data[tag] = (meta, A, posts)
        out.setdefault('counts', {})[tag] = dict(
            items=len(items), votes=np.bincount(Y.sum(1).astype(int)).tolist(),
            truth_rate_by_votes={int(k): round(float(truth[Y.sum(1) == k].mean()), 3) for k in (1, 2, 3, 4)},
            post_by_votes={k: [round(float(np.mean([posts[k][(q, it)] for (q, it), y in zip(items, Y) if y.sum() == v])), 3) for v in (1, 2, 3, 4)]
                           for k in KEYS})

    # ---- 阈值只在归纳集上选 ----
    mD, AD, postD = data['dev']
    tau_det, tau_rep = {}, {}
    out['dev'] = {}
    for k in KEYS:
        best = None
        for tau in TAUS:
            r, _ = detect_eval(mD, AD, M4, {k: flags_at(postD[k], tau)})
            if best is None or num(r[k]['F1']) > num(best[1]['F1']) + 1e-12:
                best = (tau, r[k])
        tau_det[k] = best[0]
        out['dev'][k] = {'detect': {kk: best[1][kk] for kk in ('P', 'R', 'F1', 'shared', 'idio')}}
        best = None
        for tau in TAUS:
            s = arm_stats(mD, aggregate(postD[k], tau))
            if best is None or num(s['strict']) > num(best[1]['strict']) + 1e-12:
                best = (tau, s)
        tau_rep[k] = best[0]
        out['dev'][k].update(repair=best[1])

    # ---- 留出集只报告 ----
    mH, AH, postH = data['ho']
    r, truthc = detect_eval(mH, AH, M4, {k: flags_at(postH[k], tau_det[k]) for k in KEYS})
    out['ho'] = {'truth': truthc}
    for k in KEYS:
        Agg = aggregate(postH[k], tau_rep[k])
        dmap = doc_f1(mH, Agg)
        out['ho'][k] = dict(tau_det=tau_det[k], detect={kk: r[k][kk] for kk in ('P', 'R', 'F1', 'shared', 'idio', 'tp', 'fp', 'fn')},
                            tau_rep=tau_rep[k], repair=arm_stats(mH, Agg), ci=boot_ci([dmap[q] for q in sorted(dmap)]))
    json.dump(out, open(os.path.join(RES, 'mainstream_label_models.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print('条目宇宙：')
    for t in ('dev', 'ho'):
        c = out['counts'][t]
        print(f'   {t}: 条目 {c["items"]}，票数分布(1/2/3/4 票) {c["votes"][1:]}，各票数真值率 {c["truth_rate_by_votes"]}')
        print(f'       后验均值(按 1/2/3/4 票):', c['post_by_votes'])
    print('\n== 检测（留出集，未修复输出；τ 在归纳集按 F1 选优）==')
    print(f'   {"标签模型":<6s} {"τ":>5s} | {"P":>6s} {"R":>6s} {"F1":>6s} | {"共享错误召回":>10s} {"个别错误召回":>10s} | 归纳集 F1')
    for k in KEYS:
        a, b = out['ho'][k]['detect'], out['dev'][k]['detect']
        print(f'   {k.upper():<6s} {tau_det[k]:5.2f} | {a["P"]:6.3f} {a["R"]:6.3f} {a["F1"]:6.3f} | {a["shared"]:10.2f} {a["idio"]:10.2f} | {b["F1"]:6.3f}')
    print('\n== 聚合修复（留出集；τ 在归纳集按严格正确率选优）==')
    print(f'   {"聚合器":<6s} {"τ":>5s} | {"严格":>6s} {"宽松":>6s} | {"错放":>5s} {"边界":>5s} {"漏标":>5s} | {"Cap错放":>7s} | 95%CI')
    for k in KEYS:
        a = out['ho'][k]
        print(f'   {k.upper():<6s} {tau_rep[k]:5.2f} | {num(a["repair"]["strict"]):6.3f} {num(a["repair"]["loose"]):6.3f} | {a["repair"]["spur"]:5.0f} {a["repair"]["bd"]:5.0f} {a["repair"]["miss"]:5.0f} | {a["repair"]["cap_spur"]:7.1f} | [{a["ci"]["lo"]:.3f}, {a["ci"]["hi"]:.3f}]')
    print('\nmainstream_label_models.json 已出')
