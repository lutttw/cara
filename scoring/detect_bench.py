# -*- coding: utf-8 -*-
"""检测方法基准（同协议、对金标盲测）。
对每个"条件"（一份标注文件 = 4 模型对同一批文档的标注）运行各检测器，与金标给出的真值比较。
真值（去重项）：已抽项 = 正确 / 边界 / 错放；未抽的金标项 = 漏标。
检测器（均不使用金标，除"本文"——其金标由构造提供）：
  iaa1  标注者间分歧：该条目未被 ≥1/3 的其他标注者抽取
  iaa2  标注者间分歧：该条目未被 ≥2/3 的其他标注者抽取（=不在多数投票≥3 中）
  ds    Dawid-Skene 后验 <0.5
  ds2   Dawid-Skene 后验 <0.2
  judge LLM 裁判判错（DeepSeek-V3，依据指南、不给金标）
  sref  强模型标注当参照：与最强模型的标注不一致（可检出部分漏标）
  ours  本文：构造性参照对账（对参照文档精确）
指标：
  m1 已抽项检错：P/R/F1（正类①严格不正确=边界+错放；正类②仅错放）
  m2 漏标检出率
  m3 标注者级错误率估计：检测器"判错比例" vs 真值"已抽项中不正确比例"的 Spearman 与平均绝对误差
  m4 修复区分力（两条件配对）：检测器读数变化 / 真值变化
用法：python detect_bench.py <docs> 标签=文件[,judge=裁判文件][,sref=强模型文件] ...  [--pair 基线标签,修复标签]
"""
import sys, os, json, math, itertools, collections, argparse
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_c1 import norm
from eval_v2 import load_batch, dedup, _pair_ok
from detect_compare import spearman

def match_pairs(pred, gold):
    """一对一贪心匹配（先严格后宽松），返回每个预测项的标签与被匹配金标下标集合。"""
    used = set(); labels = []
    for (pt, px) in pred:
        hit = None; lab = None
        for gi, (gt, gx) in enumerate(gold):
            if gi not in used and _pair_ok(pt, px, gt, gx, 'strict'):
                hit, lab = gi, '正确'; break
        if hit is None:
            for gi, (gt, gx) in enumerate(gold):
                if gi not in used and _pair_ok(pt, px, gt, gx, 'loose'):
                    hit, lab = gi, '边界'; break
        if hit is None:
            labels.append('错放')
        else:
            used.add(hit); labels.append(lab)
    return labels, used

def ds_posteriors(meta, A, models, iters=30):
    """每文档独立的两类 Dawid-Skene EM（标注者灵敏度/特异度），返回 (doc,item) 的"为真"后验。"""
    post = {}
    pi = 0.5
    sens = {m: 0.9 for m in models}; spec = {m: 0.9 for m in models}
    votes = {}
    for d in meta:
        q = d['id']
        sets = {m: {(norm(e['text']), e['type']) for e in A[m][q]['entities']} for m in models if q in A.get(m, {})}
        U = set().union(*sets.values()) if sets else set()
        votes[q] = {it: {m: (1 if it in sets[m] else 0) for m in sets} for it in U}
    for _ in range(iters):
        # E 步
        for q, V in votes.items():
            for it, v in V.items():
                l1, l0 = math.log(max(pi, 1e-9)), math.log(max(1 - pi, 1e-9))
                for m, x in v.items():
                    s, c = min(max(sens[m], 1e-3), 1 - 1e-3), min(max(spec[m], 1e-3), 1 - 1e-3)
                    l1 += math.log(s if x else 1 - s); l0 += math.log(1 - c if x else c)
                post[(q, it)] = 1 / (1 + math.exp(min(50, l0 - l1)))
        # M 步
        num = den = 0.0
        for (q, it), p in post.items():
            num += p; den += 1
        pi = num / den if den else 0.5
        cnt = {m: [0.0, 0.0, 0.0, 0.0] for m in models}   # [真且抽, 真, 假且未抽, 假]
        for q, V in votes.items():
            for it, v in V.items():
                p = post[(q, it)]
                for m, x in v.items():
                    cnt[m][0] += p * x; cnt[m][1] += p; cnt[m][2] += (1 - p) * (1 - x); cnt[m][3] += (1 - p)
        for m in models:
            sens[m] = (cnt[m][0] + 1) / (cnt[m][1] + 2); spec[m] = (cnt[m][2] + 1) / (cnt[m][3] + 2)
    return post

def run_condition(docs, label, ann, judge=None, sref=None, models=None):
    meta, A = load_batch(ann, docs, models)
    models = sorted(A)
    G = {d['id']: dedup([(norm(e['text']), e['type']) for e in d['gold_entities']]) for d in meta}
    P = {m: {q: dedup([(norm(e['text']), e['type']) for e in a['entities']]) for q, a in A[m].items()} for m in models}
    Pset = {m: {q: set(v) for q, v in P[m].items()} for m in models}
    post = ds_posteriors(meta, A, models) if len(models) >= 2 else {}
    J = collections.defaultdict(dict)
    if judge:
        for l in open(os.path.join(HERE, '..', 'outputs', 'CONCORD', judge), encoding='utf-8'):
            r = json.loads(l); J[r['model']][r['qid']] = set(r.get('bad', []))
    S = {}
    if sref:
        for l in open(os.path.join(HERE, '..', 'outputs', 'CONCORD', sref), encoding='utf-8'):
            r = json.loads(l); S[r['qid']] = {(norm(e['text']), e['type']) for e in r['entities']}
    # 逐项真值与各检测器判定
    DET = ['iaa1', 'iaa2', 'ds', 'ds2', 'judge', 'sref', 'ours']
    tp = collections.Counter(); fp = collections.Counter(); fn = collections.Counter()       # 正类①
    tp2 = collections.Counter(); fp2 = collections.Counter(); fn2 = collections.Counter()    # 正类②
    n_ext = n_miss = 0; miss_hit = collections.Counter()
    err_part = collections.defaultdict(collections.Counter)   # 错误拆分：共享（≥3/4 标注者都抽）vs 个别；*_spur 仅错放
    per_annot = collections.defaultdict(dict)   # 检测器 -> (m) -> [判错数, 已抽数]；'truth' -> [不正确数, 已抽数]
    for m in models:
        for q in P[m]:
            pred, gold = P[m][q], G[q]
            labs, used = match_pairs(pred, gold)
            others = [o for o in models if o != m and q in Pset[o]]
            flag = {k: [] for k in DET}
            raw = A[m][q]['entities']
            for i, (pt, px) in enumerate(pred):
                it = (pt, px)
                not_ext = sum(1 for o in others if it not in Pset[o][q])
                frac = not_ext / len(others) if others else 0.0
                p = post.get((q, it), 1.0)
                # 裁判编号对应原始实体下标：任一原始出现被判错即判错
                jbad = any(i0 < len(raw) and (norm(raw[i0]['text']), raw[i0]['type']) == it for i0 in J.get(m, {}).get(q, ()))
                sflag = (q in S) and (it not in S[q])
                f = {'iaa1': frac >= 1 / 3 - 1e-9, 'iaa2': frac >= 2 / 3 - 1e-9, 'ds': p < 0.5, 'ds2': p < 0.2,
                     'judge': jbad if judge else False, 'sref': sflag if sref else False, 'ours': labs[i] != '正确'}
                for k in DET:
                    per_annot[k].setdefault(m, [0, 0]); per_annot[k][m][1] += 1; per_annot[k][m][0] += int(f[k])
                for k in DET:
                    if not ((k == 'judge' and not judge) or (k == 'sref' and not sref)):
                        # 本文对账能区分"错放"与"边界"：正类②只把错放算作报警
                        fk = (labs[i] == '错放') if k == 'ours' else f[k]
                        pos = labs[i] != '正确'
                        if f[k] and pos: tp[k] += 1
                        elif f[k] and not pos: fp[k] += 1
                        elif (not f[k]) and pos: fn[k] += 1
                        if labs[i] == '错放':
                            if fk: tp2[k] += 1
                            else: fn2[k] += 1
                        elif fk:
                            fp2[k] += 1
                n_ext += 1
            per_annot['truth'].setdefault(m, [0, 0]); per_annot['truth'][m][1] += len(pred); per_annot['truth'][m][0] += sum(1 for x in labs if x != '正确')
            for i, (pt, px) in enumerate(pred):
                if labs[i] == '正确':
                    continue
                others = [o for o in models if o != m and q in Pset[o]]
                it = (pt, px)
                not_ext = sum(1 for o in others if it not in Pset[o][q])
                part = '共享' if (not_ext <= 1 and len(others) >= 2) else '个别'
                err_part['truth'][part] += 1
                jbad = any(i0 < len(raw) and (norm(raw[i0]['text']), raw[i0]['type']) == it for i0 in J.get(m, {}).get(q, ()))
                p_post = post.get((q, it), 1.0)
                ff = {'iaa1': not_ext / max(1, len(others)) >= 1 / 3 - 1e-9, 'iaa2': not_ext / max(1, len(others)) >= 2 / 3 - 1e-9,
                      'ds2': p_post < 0.2,
                      'judge': jbad if judge else None, 'sref': ((q in S) and (it not in S[q])) if sref else None,
                      'ours': True}      # 本文对账：凡不正确项均报警
                if labs[i] == '错放':
                    err_part['truth_spur'][part] += 1
                    for k, v in ff.items():
                        if v: err_part[k + '_spur'][part] += 1
                for k, v in ff.items():
                    if v: err_part[k][part] += 1
            for gi, g in enumerate(gold):
                if gi in used:
                    continue
                n_miss += 1
                for k in DET:
                    if k == 'ours' or (k == 'sref' and sref and q in S and g in S[q]):
                        miss_hit[k] += 1
    return dict(label=label, models=models, DET=DET, tp=tp, fp=fp, fn=fn, tp2=tp2, fp2=fp2, fn2=fn2,
                n_ext=n_ext, n_miss=n_miss, miss_hit=miss_hit, per_annot=per_annot, err_part=err_part,
                has_judge=bool(judge), has_sref=bool(sref))

def ds_aggregate(meta, A, models, thr):
    """标准 Dawid-Skene 聚合（修复基线用）：后验 ≥ thr 的项构成每文档一份聚合标注。
    与 ds_posteriors 同一两类模型（每标注者灵敏度/特异度 + 估计先验）。
    注意：baselines_compare.dawid_skene 是对称错误模型 + 均匀先验，后验≥0.5 等价于并集，已弃用。"""
    post = ds_posteriors(meta, A, models)
    V = {}
    for d in meta:
        q = d['id']
        ents, seen = [], set()
        for m in models:
            if q not in A.get(m, {}):
                continue
            for e in A[m][q]['entities']:
                it = (norm(e['text']), e['type'])
                if it in seen:
                    continue
                seen.add(it)
                if post.get((q, it), 0.0) >= thr:
                    ents.append({'text': it[0], 'type': it[1]})
        V[q] = {'qid': q, 'model': 'DawidSkene', 'entities': ents, 'relations': []}
    return {'DawidSkene': V}

def prf(tp, fp, fn):
    P = tp / (tp + fp) if tp + fp else float('nan'); R = tp / (tp + fn) if tp + fn else float('nan')
    F = 2 * P * R / (P + R) if (P + R) and P == P and R == R else float('nan')
    return P, R, F

def show(res, baseline=None):
    print(f'\n===== 条件：{res["label"]}（{len(res["models"])} 模型；已抽项 {res["n_ext"]}，漏标 {res["n_miss"]}）=====')
    print(f'   {"检测器":<28s} | {"正类①边界+错放: P":>10s} {"R":>6s} {"F1":>6s} | {"正类②仅错放: P":>10s} {"R":>6s} {"F1":>6s} | {"漏标检出率":>8s}')
    names = {'iaa1': 'IAA 分歧(≥1/3 其他者未抽)', 'iaa2': 'IAA 分歧(≥2/3，=不在多数票)', 'ds': 'Dawid-Skene 后验<0.5', 'ds2': 'Dawid-Skene 后验<0.2',
             'judge': 'LLM 裁判(DeepSeek-V3)', 'sref': '强模型标注当参照', 'ours': '本文：构造参照对账'}
    for k in res['DET']:
        if (k == 'judge' and not res['has_judge']) or (k == 'sref' and not res['has_sref']):
            print(f'   {names[k]:<28s} | （未运行）'); continue
        P, R, F = prf(res['tp'][k], res['fp'][k], res['fn'][k]); P2, R2, F2 = prf(res['tp2'][k], res['fp2'][k], res['fn2'][k])
        mh = res['miss_hit'][k] / res['n_miss'] if res['n_miss'] else float('nan')
        print(f'   {names[k]:<28s} | {P:10.3f} {R:6.3f} {F:6.3f} | {P2:10.3f} {R2:6.3f} {F2:6.3f} | {100*mh:7.1f}%')
    # 错误拆分：共享错误 vs 个别错误，各检测器在两类上的召回
    ep = res['err_part']
    def rr(k, part):
        return f"{100*ep[k][part]/ep['truth'][part]:.0f}%" if ep['truth'][part] else '—'
    def rs(k, part):
        return f"{100*ep[k + '_spur'][part]/ep['truth_spur'][part]:.0f}%" if ep['truth_spur'][part] else '—'
    has_s = res['has_sref']
    def rj(k, part):
        return rr(k, part) if not (k == 'judge' and not res['has_judge']) and not (k == 'sref' and not has_s) else '—'
    def rjs(k, part):
        return rs(k, part) if not (k == 'judge' and not res['has_judge']) and not (k == 'sref' and not has_s) else '—'
    if ep['truth']['共享'] or ep['truth']['个别']:
        print(f'   错误拆分（已抽项中不正确的 {ep["truth"]["共享"] + ep["truth"]["个别"]} 项）：共享错误 {ep["truth"]["共享"]} 项 / 个别错误 {ep["truth"]["个别"]} 项；其中错放：共享 {ep["truth_spur"]["共享"]} / 个别 {ep["truth_spur"]["个别"]}')
        print(f'   {"在共享错误上的召回":<22s} iaa1 {rj("iaa1","共享"):>5s}  iaa2 {rj("iaa2","共享"):>5s}  ds<0.2 {rr("ds2","共享"):>5s}  judge {rj("judge","共享"):>5s}  sref {rj("sref","共享"):>5s}  ours 100%')
        print(f'   {"在个别错误上的召回":<22s} iaa1 {rj("iaa1","个别"):>5s}  iaa2 {rj("iaa2","个别"):>5s}  ds<0.2 {rr("ds2","个别"):>5s}  judge {rj("judge","个别"):>5s}  sref {rj("sref","个别"):>5s}  ours 100%')
        print(f'   {"‖ 仅错放·共享":<22s} iaa1 {rjs("iaa1","共享"):>5s}  iaa2 {rjs("iaa2","共享"):>5s}  ds<0.2 {rs("ds2","共享"):>5s}  judge {rjs("judge","共享"):>5s}  sref {rjs("sref","共享"):>5s}  ours 100%')
        print(f'   {"‖ 仅错放·个别":<22s} iaa1 {rjs("iaa1","个别"):>5s}  iaa2 {rjs("iaa2","个别"):>5s}  ds<0.2 {rs("ds2","个别"):>5s}  judge {rjs("judge","个别"):>5s}  sref {rjs("sref","个别"):>5s}  ours 100%')
    # m3 标注者级
    pa = res['per_annot']
    xs_tr = [pa['truth'][m][0] / pa['truth'][m][1] for m in res['models'] if pa['truth'][m][1]]
    line = []
    for k in res['DET']:
        if (k == 'judge' and not res['has_judge']) or (k == 'sref' and not res['has_sref']):
            continue
        xs = [pa[k][m][0] / pa[k][m][1] for m in res['models'] if pa[k][m][1]]
        mae = sum(abs(a - b) for a, b in zip(xs, xs_tr)) / len(xs)
        line.append(f'{k}: ρ={spearman(xs, xs_tr):+.2f} MAE={100*mae:.1f}pp')
    print('   标注者级错误率估计（4 个标注者）：' + ' | '.join(line))

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('docs'); ap.add_argument('specs', nargs='+'); ap.add_argument('--models', default=None)
    ap.add_argument('--pair', default=None, help='基线标签,修复标签：输出修复区分力')
    a = ap.parse_args()
    ms = a.models.split(',') if a.models else None
    results = []
    for spec in a.specs:
        label, rest = spec.split('=', 1)
        parts = rest.split(',')
        ann = parts[0]; judge = sref = None
        for p in parts[1:]:
            k, v = p.split('=', 1)
            if k == 'judge': judge = v
            if k == 'sref': sref = v
        results.append(run_condition(a.docs, label, ann, judge, sref, ms))
    for r in results:
        show(r)
    if a.pair:
        b, c = a.pair.split(',')
        rb = next(r for r in results if r['label'] == b); rc = next(r for r in results if r['label'] == c)
        print(f'\n===== 修复区分力：{b} → {c} =====')
        print(f'   {"检测器":<28s} {"读数(前)":>8s} {"读数(后)":>8s} {"变化":>7s} | {"真值变化":>7s} | {"捕捉率":>6s}')
        for k in rb['DET']:
            if (k == 'judge' and not (rb['has_judge'] and rc['has_judge'])) or (k == 'sref' and not (rb['has_sref'] and rc['has_sref'])):
                continue
            xb = sum(rb['per_annot'][k][m][0] for m in rb['models']) / max(1, sum(rb['per_annot'][k][m][1] for m in rb['models']))
            xc = sum(rc['per_annot'][k][m][0] for m in rc['models']) / max(1, sum(rc['per_annot'][k][m][1] for m in rc['models']))
            tb = sum(rb['per_annot']['truth'][m][0] for m in rb['models']) / max(1, sum(rb['per_annot']['truth'][m][1] for m in rb['models']))
            tc = sum(rc['per_annot']['truth'][m][0] for m in rc['models']) / max(1, sum(rc['per_annot']['truth'][m][1] for m in rc['models']))
            cap = (xb - xc) / (tb - tc) if tb != tc else float('nan')
            print(f'   {k:<28s} {100*xb:7.1f}% {100*xc:7.1f}% {100*(xc-xb):+6.1f}pp | {100*(tc-tb):+6.1f}pp | {100*cap:5.0f}%')
