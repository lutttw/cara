# -*- coding: utf-8 -*-
"""检测口径 v2 评估库：三档匹配（严格/容忍/宽松）× 去重 × 截断率，一致性与正确率用同一匹配函数。
匹配档：
  strict : 规范化+去后缀后完全相等
  tol    : 严格不中时，较短的完整包含于较长的且长度比 >= 0.8（边界基本一致）
  loose  : 现行 analyze_c1.imatch（去后缀+任一方向子串包含）
一致性与正确率：同为"逐文档一对一贪心匹配的集合 F1 的文档平均"，只是参照对象不同（队友 / 构造金标）。
"""
import json, os, sys, itertools, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_c1 import norm, strip_affix

def _pair_ok(p_text, p_type, g_text, g_type, level):
    """预测项与金标项是否匹配。p/g 各为 (text, type)。"""
    if p_type != g_type:
        return False
    a, b = strip_affix(p_text), strip_affix(g_text)
    if a == b:
        return True
    if level == 'strict':
        return False
    if level == 'tol':
        s, l = (a, b) if len(a) <= len(b) else (b, a)
        return bool(s) and s in l and len(s) / len(l) >= 0.8
    return (a in b) or (b in a)

def match_count(pred, gold, level='strict'):
    """一对一贪心匹配数 tp。pred/gold 为 (text, type) 列表（已 norm）。"""
    used_p = set(); tp = 0
    for g_text, g_type in gold:
        for pi, (p_text, p_type) in enumerate(pred):
            if pi in used_p:
                continue
            if _pair_ok(p_text, p_type, g_text, g_type, level):
                used_p.add(pi); tp += 1; break
    return tp

def f1_of(tp, P, G):
    p = tp / P if P else 0.0; r = tp / G if G else 0.0
    return (2 * p * r / (p + r) if p + r else 0.0)

def dedup(items):
    return list(dict.fromkeys(items))

def truncated(a):
    if 'n_out' in a:
        return False
    t = (a.get('raw_tail') or '').rstrip()
    return bool(t) and t[-1:] not in ('}', '`')

def is_cut(a, max_new=900):
    """精确截断：输出生成数达到上限（新 runner 记录 n_out）；旧文件用收尾判据。"""
    if 'n_out' in a:
        return a['n_out'] >= max_new
    return truncated(a)

def load_batch(path, docs_path, models=None, results_dir=None):
    meta = [json.loads(l) for l in open(os.path.join(HERE, '..', 'data', docs_path), encoding='utf-8')]
    ids = {d['id'] for d in meta}
    rd = results_dir or os.path.join(HERE, '..', 'results')
    if not os.path.isabs(path) and not os.path.exists(path):
        path = os.path.join(rd, path)
    A = collections.defaultdict(dict)
    for l in open(path, encoding='utf-8'):
        r = json.loads(l)
        if r['qid'] in ids and (not models or r['model'] in models):
            A[r['model']][r['qid']] = r
    return meta, A

def eval_batch(path, docs_path, models=None, levels=('strict', 'tol', 'loose'), max_new=900):
    """返回 dict：每模型 acc[模型][档]、分解；每对 cons[(a,b)][档]；汇总。"""
    meta, A = load_batch(path, docs_path, models)
    return eval_core(meta, A, levels, max_new, os.path.basename(path))

def eval_core(meta, A, levels=('strict', 'tol', 'loose'), max_new=900, name=''):
    """对已加载的 (文档集, 标注 dict) 直接评估——供内存中的后处理链/多数投票等使用。"""
    A = {m: dict(v) for m, v in A.items()}
    P = collections.defaultdict(dict)   # 模型 -> 文档 -> 去重预测
    for m in A:
        for qid, a in A[m].items():
            P[m][qid] = dedup([(norm(e['text']), e['type']) for e in a['entities']])
    G = {d['id']: [(norm(e['text']), e['type']) for e in d['gold_entities']] for d in meta}
    acc = {lv: {} for lv in levels}
    comp = {}
    for m in sorted(P):
        for lv in levels:
            fs = [f1_of(match_count(P[m][d['id']], G[d['id']], lv), len(P[m][d['id']]), len(G[d['id']])) for d in meta if d['id'] in P[m]]
            acc[lv][m] = sum(fs) / len(fs) if fs else 0.0
        # 偏离分解（全部类型 + Capability）
        spur_all = boundary_all = miss_all = 0
        cP = cFP = cFN = cB = 0
        cut = 0
        for d in meta:
            if d['id'] not in P[m]:
                continue
            pred, gold = P[m][d['id']], G[d['id']]
            if is_cut(A[m][d['id']], max_new):
                cut += 1
            ts = match_count(pred, gold, 'strict'); tl = match_count(pred, gold, 'loose')
            spur_all += len(pred) - tl; boundary_all += tl - ts; miss_all += len(gold) - ts
            cp = [x for x in pred if x[1] == 'Capability']; cg = [x for x in gold if x[1] == 'Capability']
            cts = match_count(cp, cg, 'strict'); ctl = match_count(cp, cg, 'loose')
            cP += len(cp); cFP += len(cp) - ctl; cB += ctl - cts; cFN += len(cg) - cts
        comp[m] = dict(spur_all=spur_all, boundary_all=boundary_all, miss_all=miss_all,
                       cap_pred=cP, cap_spur=cFP, cap_boundary=cB, cap_miss=cFN,
                       cap_precision=100 * (cP - cFP) / cP if cP else 0.0,
                       cap_recall=100 * (cP - cFP - cB) / (cP - cFP - cB + cFN) if (cP - cFP - cB + cFN) else 0.0,
                       cut=cut, n=len(P[m]))
    cons = {}
    for a, b in itertools.combinations(sorted(P), 2):
        common = [q for q in P[a] if q in P[b]]
        for lv in levels:
            fs = [f1_of(match_count(P[a][q], P[b][q], lv), len(P[a][q]), len(P[b][q])) for q in common]
            cons[(a, b, lv)] = sum(fs) / len(fs) if fs else 0.0
    def agg(lv):
        vals = [cons[k] for k in cons if k[2] == lv]
        mx = max(vals) if vals else 0.0
        return dict(max=mx, mean=sum(vals) / len(vals) if vals else 0.0)
    out = dict(path=name, models=sorted(P), n_docs=len(meta), acc=acc, comp=comp,
               cons={lv: agg(lv) for lv in levels},
               acc_mean={lv: sum(acc[lv].values()) / len(acc[lv]) if acc[lv] else 0.0 for lv in levels})
    # 假一致性指数：最大逐对一致性 − 该对成员的平均正确率（同档口径）
    for lv in levels:
        best = None
        for a, b in itertools.combinations(sorted(P), 2):
            c = cons[(a, b, lv)]
            if best is None or c > best[0]:
                best = (c, a, b)
        if best:
            mean_acc = (acc[lv][best[1]] + acc[lv][best[2]]) / 2
            out['cons'][lv]['pair'] = (best[1], best[2]); out['cons'][lv]['pair_acc'] = mean_acc
            out['cons'][lv]['hci'] = best[0] - mean_acc
    return out

def show(res):
    print(f"== {res['path']} | {len(res['models'])} 模型 × {res['n_docs']} 篇")
    for lv in ('strict', 'tol', 'loose'):
        c = res['cons'][lv]
        print(f"   [{lv:6s}] 对金标正确率 均值 {res['acc_mean'][lv]:.3f} | 队伍一致性 最大 {c['max']:.3f} 均值 {c['mean']:.3f}"
              f" | 假一致性指数(一致−正确) {c.get('hci', float('nan')):+.3f}  最一致对 {c.get('pair')}")
    tot = collections.Counter()
    for m, v in res['comp'].items():
        for k in ('spur_all', 'boundary_all', 'miss_all', 'cap_spur', 'cap_boundary', 'cap_miss', 'cap_pred', 'cut', 'n'):
            tot[k] += v[k]
    print(f"   偏离参照的构成（合计）: 错放 {tot['spur_all']} | 边界偏移 {tot['boundary_all']} | 漏标 {tot['miss_all']}"
          f"  ‖ Capability: 预测 {tot['cap_pred']} 错放 {tot['cap_spur']} 边界 {tot['cap_boundary']} 漏标 {tot['cap_miss']}"
          f"  ‖ 截断 {tot['cut']}/{tot['n']}")

if __name__ == '__main__':
    M4 = ['qwen2.5-7b', 'qwen3-8b', 'llama3.1-8b', 'falcon3-7b']
    for tag, docs, path in [('D0', 'pilot_docs.jsonl', 'annotations.jsonl'),
                            ('D1', 'pilot_docs.jsonl', 'annotations_v11.jsonl'),
                            ('D2', 'pilot_docs.jsonl', 'annotations_d2.jsonl'),
                            ('D3', 'pilot_docs.jsonl', 'annotations_d3.jsonl'),
                            ('第二域D0', 'pilot_docs_domain2.jsonl', 'annotations_d0_domain2.jsonl'),
                            ('规则v2c修复后D0', 'pilot_docs.jsonl', '_rule_d0.jsonl'),
                            ('人类', 'pilot_docs_human20.jsonl', 'annotations_human.jsonl')]:
        show(eval_batch(path, docs, M4 if tag != '人类' else None))
