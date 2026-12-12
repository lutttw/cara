# -*- coding: utf-8 -*-
"""检测方法对比实验：各类"检查读数"与真实偏离度的一致性。
真值（由构造参照给出）：对参照的 strict 正确率 及偏离分量（错放/边界偏移/漏标）。
对照读数（现行做法，不依赖独立参照）：
  IAA   : 队伍最大/平均逐对集合 F1（精确）、项级 Cohen κ（最大/平均）、观察一致率 po
  内部  : 多数票项占比（≥3/4 标注者都抽的项占并集的比例）
  投票  : 多数投票聚合后与参照的正确率（兼作"朴素修复"基线）
本文  : 对参照偏离读数（oracle，另列）
两个粒度：批次级（n=批次数）与文档级（每篇文档的队伍一致性 vs 队伍正确率）。
用法：python detect_compare.py
"""
import json, os, sys, itertools, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_c1 import norm, cohen_kappa
from eval_v2 import match_count, f1_of, dedup, load_batch, strip_affix

M4 = ['qwen2.5-7b', 'qwen3-8b', 'llama3.1-8b', 'falcon3-7b']
BATCHES = [
    ('D0', 'pilot_docs.jsonl', 'annotations.jsonl', M4),
    ('D1', 'pilot_docs.jsonl', 'annotations_v11.jsonl', M4),
    ('D2', 'pilot_docs.jsonl', 'annotations_d2.jsonl', M4),
    ('D3', 'pilot_docs.jsonl', 'annotations_d3.jsonl', M4),
    ('D0+规则', 'pilot_docs.jsonl', '_rule_d0.jsonl', M4),
    ('D3+规则', 'pilot_docs.jsonl', '_rule_d3.jsonl', M4),
    ('第二域', 'pilot_docs_domain2.jsonl', 'annotations_d0_domain2.jsonl', M4),
    ('人类', 'pilot_docs_human20.jsonl', 'annotations_human.jsonl', None),
    ('B0 紧凑', 'pilot_docs.jsonl', 'rep_b0.jsonl', None),
]

def rank(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs); i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r

def spearman(x, y):
    if len(x) < 3:
        return float('nan')
    rx, ry = rank(x), rank(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else float('nan')

def analyze(tag, docs_path, path, models):
    meta, A = load_batch(path, docs_path, models)
    P = {m: {q: dedup([(norm(e['text']), e['type']) for e in a['entities']]) for q, a in A[m].items()} for m in A}
    G = {d['id']: [(norm(e['text']), e['type']) for e in d['gold_entities']] for d in meta}
    ms = sorted(P)
    # 真值
    acc_s, acc_l = [], []
    dev = collections.Counter()
    doc_acc = {}
    for d in meta:
        sa = la = 0.0; k = 0
        for m in ms:
            if d['id'] not in P[m]:
                continue
            pred, gold = P[m][d['id']], G[d['id']]
            ts, tl = match_count(pred, gold, 'strict'), match_count(pred, gold, 'loose')
            sa += f1_of(ts, len(pred), len(gold)); la += f1_of(tl, len(pred), len(gold)); k += 1
            dev['spur'] += len(pred) - tl; dev['boundary'] += tl - ts; dev['miss'] += len(gold) - tl
        if k:
            acc_s.append(sa / k); acc_l.append(la / k); doc_acc[d['id']] = (sa / k, la / k)
    # IAA
    cons, kaps, pos = [], [], []
    doc_cons = collections.defaultdict(list)
    for a, b in itertools.combinations(ms, 2):
        common = [q for q in P[a] if q in P[b]]
        fs = [f1_of(match_count(P[a][q], P[b][q], 'strict'), len(P[a][q]), len(P[b][q])) for q in common]
        cons.append(sum(fs) / len(fs) if fs else 0.0)
        for q, f in zip(common, fs):
            doc_cons[q].append(f)
        ia = [(q, it) for q in common for it in P[a][q]]; ib = [(q, it) for q in common for it in P[b][q]]
        U = {q: set().union(*(set(P[m][q]) for m in ms if q in P[m])) for q in common}
        k, po = cohen_kappa(ia, ib, U)
        kaps.append(k); pos.append(po)
    # 多数票
    uni = {}; votes = collections.Counter()
    for q in G:
        cnt = collections.Counter()
        for m in ms:
            if q in P[m]:
                for it in set(P[m][q]):
                    cnt[it] += 1
        uni[q] = cnt
        for it, v in cnt.items():
            votes[v] += 1
    tot_items = sum(votes.values())
    major3 = sum(c for v, c in votes.items() if v >= (3 if len(ms) >= 4 else 2))
    major_share = major3 / tot_items if tot_items else 0.0
    # 多数投票聚合（≥3 票）作为标注：对参照正确率 + 偏离
    v_accs, v_accl = [], []; vdev = collections.Counter()
    for d in meta:
        cnt = uni.get(d['id'], collections.Counter())
        agg = [it for it, v in cnt.items() if v >= 3] if len(ms) >= 4 else [it for it, v in cnt.items() if v >= 2]
        gold = G[d['id']]
        ts, tl = match_count(agg, gold, 'strict'), match_count(agg, gold, 'loose')
        v_accs.append(f1_of(ts, len(agg), len(gold))); v_accl.append(f1_of(tl, len(agg), len(gold)))
        vdev['spur'] += len(agg) - tl; vdev['boundary'] += tl - ts; vdev['miss'] += len(gold) - tl
    # 文档级
    dx, dy_s, dy_l = [], [], []
    for q in doc_cons:
        if q in doc_acc:
            dx.append(sum(doc_cons[q]) / len(doc_cons[q])); dy_s.append(doc_acc[q][0]); dy_l.append(doc_acc[q][1])
    cap_spur = 0
    for d in meta:
        cg = [x for x in G[d['id']] if x[1] == 'Capability']
        for m in ms:
            if d['id'] in P[m]:
                cp = [x for x in P[m][d['id']] if x[1] == 'Capability']
                cap_spur += len(cp) - match_count(cp, cg, 'loose')
    n_mod = sum(len(v) for v in P.values())
    return dict(tag=tag, models=len(ms), units=n_mod,
                acc_s=sum(acc_s) / len(acc_s), acc_l=sum(acc_l) / len(acc_l),
                dev_total=sum(dev.values()), dev=dict(dev), cap_spur=cap_spur,
                cons_max=max(cons) if cons else 0, cons_mean=sum(cons) / len(cons) if cons else 0,
                kappa_max=max(kaps) if kaps else 0, kappa_mean=sum(kaps) / len(kaps) if kaps else 0,
                po_mean=sum(pos) / len(pos) if pos else 0,
                major_share=major_share, vote_acc_s=sum(v_accs) / len(v_accs), vote_acc_l=sum(v_accl) / len(v_accl),
                vote_dev=sum(vdev.values()),
                hci_s=(max(cons) if cons else 0) - sum(acc_s) / len(acc_s),
                hci_l=(max(cons) if cons else 0) - sum(acc_l) / len(acc_l),
                doc_rho_s=spearman(dx, dy_s), doc_rho_l=spearman(dx, dy_l), n_docs=len(dx))

if __name__ == '__main__':
    res = []
    for tag, dp, p, ms in BATCHES:
        if not os.path.exists(os.path.join(HERE, '..', 'results', p)):
            continue
        try:
            res.append(analyze(tag, dp, p, ms))
        except Exception as e:
            print(f'[{tag}] 跳过: {type(e).__name__} {e}')
    print(f'{"批次":<10s} {"模型":>3s} | {"真值:正确率 strict/loose":>22s} {"偏离合计":>7s} {"错放/边界/漏标":>16s} | {"一致性 max/mean":>14s} {"κ max/mean":>12s} {"po":>5s} {"多数票占比":>8s} | {"投票修复 strict/loose":>18s} {"投票偏离":>7s}')
    for r in res:
        d = r['dev']
        print(f'{r["tag"]:<10s} {r["models"]:>3d} | {r["acc_s"]:10.3f}/{r["acc_l"]:.3f} {r["dev_total"]:>15d} {d["spur"]:>5d}/{d["boundary"]}/{d["miss"]:<5d} Cap错放{r["cap_spur"]:>3d} | {r["cons_max"]:>6.3f}/{r["cons_mean"]:.3f} {r["kappa_max"]:>5.2f}/{r["kappa_mean"]:.3f} {r["po_mean"]:>5.3f} {r["major_share"]:>8.3f} | {r["vote_acc_s"]:>8.3f}/{r["vote_acc_l"]:.3f} {r["vote_dev"]:>10d}')
    print('\n--- 批次级：各读数 与 真值(strict 正确率) 的 Spearman ---')
    truth = [r['acc_s'] for r in res]
    for name, key in [('队伍一致性 max', 'cons_max'), ('队伍一致性 mean', 'cons_mean'), ('κ max', 'kappa_max'), ('κ mean', 'kappa_mean'), ('观察一致率 po', 'po_mean'), ('多数票项占比', 'major_share'), ('本文:对参照偏离(负向)', None)]:
        xs = [(-r['dev_total'] / r['units']) if key is None else r[key] for r in res]
        print(f'   {name:<22s} ρ = {spearman(xs, truth):+.3f}')
    print('\n--- 文档级：每篇文档的队伍一致性 vs 队伍正确率 ---')
    for r in res:
        print(f'   {r["tag"]:<10s} ρ(一致, 正确率 strict) = {r["doc_rho_s"]:+.3f}   ρ(一致, 正确率 loose) = {r["doc_rho_l"]:+.3f}   n={r["n_docs"]}')
