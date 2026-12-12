# -*- coding: utf-8 -*-
"""置信学习（confident learning, Northcutt et al. 2021）路线的检测/修复基线——纯 CPU。
标准做法需要一个在带噪标签上训练的分类器给出袋外预测概率。这里：
  · 条目宇宙 = 四名标注者抽取项的并集；每名标注者对每个条目的带噪标签 = 是否抽取（0/1）
  · 分类器 = 字符 n-gram TF-IDF（跨度文本 + 左右上下文）+ 类型 + 长度 上的逻辑回归；
    按文档分组做 5 折交叉，得到每个条目的袋外 P(应抽取)
  · 检测：已抽条目上 P < τ 判为可疑（τ 在归纳集选）；未抽但 P 很高的条目计为"报出的漏标"
  · 修复：只删（删 P < τ 的已抽条目）；删 + 补（再把 P > τ2 的未抽条目补进来，即重标注）
若装了 cleanlab，另跑其原生 find_label_issues 作为"标准置信学习"。
阈值一律归纳集选优、留出集报告。结果：results/mainstream_cl.json
"""
import os, sys, json, collections
import numpy as np
import scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_c1 import norm
from eval_v2 import load_batch, dedup
from label_models import build_votes, detect_eval, doc_f1, boot_ci, arm_stats, num, M4

RES = os.path.join(HERE, '..', 'runs', 'CONCORD')   # release: module __main__ dumps its JSON record here
DEV, HO = ('pilot_docs.jsonl', 'rep_b0.jsonl'), ('heldout_docs.jsonl', 'rep_ho_b0.jsonl')
TAUS = (0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 0.95, 1.05)


def gold_items(d):
    return dedup([(norm(e['text']), e['type']) for e in d['gold_entities']])


def oof_probs(meta, A):
    """每个条目的袋外 P(应抽取)。特征只看条目本身与上下文，不看是哪名标注者。"""
    items, Y = build_votes(meta, A, M4)
    sents = {d['id']: [(s, norm(s)) for s in d['sentences']] for d in meta}
    texts, types, lens = [], [], []
    for q, (t, ty) in items:
        hit = next(((s, ns) for s, ns in sents[q] if t in ns), None)
        if hit is not None:
            s, ns = hit; pos = ns.find(t); left, right = ns[:pos][-8:], ns[pos + len(t):][:8]
        else:
            left = right = ''
        texts.append(f'{left}▁{t}▁{right}'); types.append(ty); lens.append(len(t))
    vec = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=2, sublinear_tf=True)
    X = vec.fit_transform(texts)
    tys = sorted(set(types))
    X = sp.hstack([X, sp.csr_matrix(np.array([[1.0 if types[i] == t else 0.0 for t in tys] for i in range(len(items))])),
                   sp.csr_matrix(np.array([[min(lens[i], 20) / 20] for i in range(len(items))]))]).tocsr()
    groups = np.array([q for q, _ in items])
    P = np.zeros(len(items))
    for tr, te in GroupKFold(n_splits=5).split(X, Y[:, 0], groups):
        Xtr = sp.vstack([X[tr]] * len(M4)); ytr = np.concatenate([Y[tr, j] for j in range(len(M4))])
        clf = LogisticRegression(C=4.0, max_iter=3000, class_weight='balanced').fit(Xtr, ytr)
        P[te] = clf.predict_proba(X[te])[:, 1]
    return items, Y, P


def auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    if not len(pos) or not len(neg):
        return float('nan')
    return float(((pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()) / (len(pos) * len(neg)))


def flags_under(P, items, tau):
    F = {}
    for i, (q, it) in enumerate(items):
        if P[i] < tau: F.setdefault(q, set()).add(it)
    return F


def repair(A, items, Y, P, tau_del, tau_add):
    """删除 P<tau_del 的已抽条目；把该标注者未抽、且 P>tau_add 的条目补进来。"""
    by_q = {}
    for i, (q, it) in enumerate(items):
        by_q.setdefault(q, []).append(i)
    B = {}
    for j, m in enumerate(M4):
        B[m] = {}
        for q, a in A[m].items():
            Pq = {items[i][1]: P[i] for i in by_q.get(q, [])}
            ents = [e for e in a['entities'] if Pq.get((norm(e['text']), e['type']), 1.0) >= tau_del]
            have = {(norm(e['text']), e['type']) for e in ents}
            for i in by_q.get(q, []):
                if Y[i, j] == 0 and P[i] > tau_add and items[i][1] not in have:
                    ents.append({'text': items[i][1][0], 'type': items[i][1][1]}); have.add(items[i][1])
            B[m][q] = dict(a, entities=ents)
    return B


def pick(meta, A, items, Y, P, kind):
    best = None
    for tau in TAUS:
        if kind == 'det':
            r, _ = detect_eval(meta, A, M4, {'cl': flags_under(P, items, tau)}); s = num(r['cl']['F1'])
        elif kind == 'del':
            s = num(arm_stats(meta, repair(A, items, Y, P, tau, 1.05))['strict'])
        else:
            s2 = max(num(arm_stats(meta, repair(A, items, Y, P, tau, t2))['strict']) for t2 in TAUS if t2 <= 1.0)
            s = s2
        if best is None or s > best[1] + 1e-12:
            best = (tau, s)
    return best[0]


def main():
    out = {}
    mD, AD = load_batch(DEV[1], DEV[0], M4); itD, YD, PD = oof_probs(mD, AD)
    tau_det = pick(mD, AD, itD, YD, PD, 'det'); tau_del = pick(mD, AD, itD, YD, PD, 'del'); tau_add = pick(mD, AD, itD, YD, PD, 'add')
    GD = {d['id']: set(gold_items(d)) for d in mD}
    truthD = np.array([1.0 if it in GD[q] else 0.0 for q, it in itD])
    out['dev'] = dict(tau_det=tau_det, tau_del=tau_del, tau_add=tau_add,
                      P_by_votes=[round(float(PD[YD.sum(1) == k].mean()), 3) for k in (1, 2, 3, 4)],
                      AUC=round(auc(PD[truthD == 1], PD[truthD == 0]), 3))
    mH, AH = load_batch(HO[1], HO[0], M4); itH, YH, PH = oof_probs(mH, AH)
    GH = {d['id']: set(gold_items(d)) for d in mH}
    truthH = np.array([1.0 if it in GH[q] else 0.0 for q, it in itH])
    r, tc = detect_eval(mH, AH, M4, {'cl': flags_under(PH, itH, tau_det)})
    det = {k: r['cl'][k] for k in ('P', 'R', 'F1', 'shared', 'idio')}
    hi = (YH == 0) & (PH[:, None] > tau_det)                        # 未抽但分类器认为应抽
    gold_miss = np.array([[(it in GH[q]) and YH[i, j] == 0 for j in range(4)] for i, (q, it) in enumerate(itH)])
    det.update(miss=float((hi & gold_miss).sum() / max(1, gold_miss.sum())), n_flagged=int(hi.sum()), n_right=int((hi & gold_miss).sum()))
    ho = dict(tau_det=tau_det, tau_del=tau_del, tau_add=tau_add, detect=det, truth=tc,
              P_by_votes=[round(float(PH[YH.sum(1) == k].mean()), 3) for k in (1, 2, 3, 4)],
              AUC=round(auc(PH[truthH == 1], PH[truthH == 0]), 3))
    for nm, ta in (('cl_del', 1.05), ('cl_deladd', tau_add)):
        Ax = repair(AH, itH, YH, PH, tau_del, ta); d = doc_f1(mH, Ax)
        ho[nm] = dict(**arm_stats(mH, Ax), ci=boot_ci([d[q] for q in sorted(d)]))
    try:
        from cleanlab.filter import find_label_issues
        from detect_bench import match_pairs, prf
        tp = fp = fn = sh = tsh = 0
        Pm = {m: {q: {(norm(e['text']), e['type']) for e in a['entities']} for q, a in AH[m].items()} for m in M4}
        for j, m in enumerate(M4):
            iss = set(find_label_issues(YH[:, j].astype(int), np.stack([1 - PH, PH], 1), return_indices_ranked_by='self_confidence').tolist())
            for q, a in AH[m].items():
                pred = dedup([(norm(e['text']), e['type']) for e in a['entities']]); g = dedup(gold_items(next(x for x in mH if x['id'] == q)))
                labs, used = match_pairs(pred, g); others = [o for o in M4 if o != m and q in Pm[o]]
                for i, it in enumerate(pred):
                    bad = labs[i] != '正确'; f = itH.index((q, it)) in iss
                    shared = sum(1 for o in others if it not in Pm[o][q]) <= 1 and len(others) >= 2
                    if bad and shared: tsh += 1; sh += int(f)
                    tp += int(f and bad); fp += int(f and not bad); fn += int((not f) and bad)
        Pp, Rr, F1 = prf(tp, fp, fn)
        ho['cleanlab_native'] = dict(P=Pp, R=Rr, F1=F1, shared=sh / max(1, tsh))
    except ImportError:
        ho['cleanlab_native'] = 'cleanlab 未安装'
    out['ho'] = ho
    json.dump(out, open(os.path.join(RES, 'mainstream_cl.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'归纳集: τ(检测)={tau_det} τ(删)={tau_del} τ(补)={tau_add} | P(应抽) 按 1/2/3/4 票 {out["dev"]["P_by_votes"]} | AUC {out["dev"]["AUC"]}')
    print(f'留出集: P(应抽) 按票数 {ho["P_by_votes"]} | AUC {ho["AUC"]}')
    print(f'检测: P {det["P"]:.3f} R {det["R"]:.3f} F1 {det["F1"]:.3f} | 共享错误召回 {det["shared"]:.2f} 个别错误召回 {det["idio"]:.2f} | 报出漏标 {det["n_right"]}/{tc["n_miss"]}（检出率 {det["miss"]:.2f}；共报 {det["n_flagged"]} 条）')
    for nm in ('cl_del', 'cl_deladd'):
        v = ho[nm]
        print(f'修复 {nm}: 严格 {num(v["strict"]):.3f} [{v["ci"]["lo"]:.3f},{v["ci"]["hi"]:.3f}] | 错放 {v["spur"]:.0f} 边界 {v["bd"]:.0f} 漏标 {v["miss"]:.0f} Cap错放 {v["cap_spur"]:.1f}')
    print('cleanlab 原生:', ho['cleanlab_native'] if isinstance(ho['cleanlab_native'], str) else {k: round(v, 3) for k, v in ho['cleanlab_native'].items()})
    print('mainstream_cl.json 已出')


if __name__ == '__main__':
    main()
