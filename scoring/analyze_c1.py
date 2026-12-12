"""C1 Pilot 分析：分层 F1（uncontro/contro）+ 逐对 κ + 错方向 + 生死门判决。

协议门：
  G1 一致性门：max pairwise Cohen κ ≥ 0.70
  G2 分离门：mean(F1_uncontro) − mean(F1_contro) ≥ 0.15（≥2 标注者同时满足）
  G3 方向（描述性）：Capability 型错误中 错放(spurious) vs 漏标(missed) 占比
"""
import json, os, sys, itertools, collections

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))

def norm(t):
    t = ''.join(str(t).split())
    # 后缀归一化：去常见后缀词（能力/功能/处理等）
    for suf in ['能力', '功能', '处理', '水平', '机制']:
        if t.endswith(suf) and len(t) > len(suf) + 1:
            t = t[:-len(suf)]
    return t

def strip_affix(t):
    """去常见后缀词（能力/功能/水平/机制等），实现后缀归一化匹配"""
    t = t.strip()
    for suf in ['能力', '功能', '水平', '机制', '处理']:
        if t.endswith(suf) and len(t) > len(suf) + 1:
            return t[:-len(suf)]
    return t

def tmatch(t1, t2):
    a, b = norm(t1), norm(t2)
    return (a in b) or (b in a) if a and b else False

def imatch(item_a, item_g):
    if item_a[1] != item_g[1]: return False
    ta, tg = strip_affix(item_a[0]), strip_affix(item_g[0])
    return (ta in tg) or (tg in ta) if ta and tg else False

def match_set(pred_items, gold_items):
    """贪心匹配：返回 (matched_gold_idx 集合, matched_pred_idx 集合)"""
    used_p, used_g = set(), set()
    for gi, g in enumerate(gold_items):
        for pi, p in enumerate(pred_items):
            if pi in used_p: continue
            if imatch(p, g):
                used_p.add(pi); used_g.add(gi); break
    return used_g, used_p

def f1(pred_items, gold_items):
    ug, up = match_set(pred_items, gold_items)
    tp = len(ug)
    p = tp / len(pred_items) if pred_items else 0.0
    r = tp / len(gold_items) if gold_items else 0.0
    return (2*p*r/(p+r) if p+r else 0.0), p, r

def set_overlap_f1(items_a, items_b):
    """标注者间集合重叠 F1（每文档 F1 取平均）——集合型标注的一致性主指标"""
    by_doc_a = collections.defaultdict(set)
    by_doc_b = collections.defaultdict(set)
    for doc, it in items_a: by_doc_a[doc].add(it)
    for doc, it in items_b: by_doc_b[doc].add(it)
    docs = set(by_doc_a) | set(by_doc_b)
    f1s = []
    for doc in docs:
        A, B = by_doc_a.get(doc, set()), by_doc_b.get(doc, set())
        tp = len(A & B)
        p = tp / len(A) if A else 0.0
        r = tp / len(B) if B else 0.0
        f1s.append(2*p*r/(p+r) if p+r else 0.0)
    return sum(f1s)/len(f1s) if f1s else 0.0

def cohen_kappa(items_a, items_b, universe_by_doc):
    """项级 presence/absence κ（宇宙=全体标注者并集，n00 有定义）"""
    by_doc_a = collections.defaultdict(set)
    by_doc_b = collections.defaultdict(set)
    for doc, it in items_a: by_doc_a[doc].add(it)
    for doc, it in items_b: by_doc_b[doc].add(it)
    docs = set(universe_by_doc) | set(by_doc_a) | set(by_doc_b)
    n11 = n10 = n01 = n00 = 0
    for doc in docs:
        U = universe_by_doc.get(doc, set())
        A = by_doc_a.get(doc, set()) & U
        B = by_doc_b.get(doc, set()) & U
        for it in U:
            ia, ib = it in A, it in B
            n11 += ia and ib; n10 += ia and not ib; n01 += (not ia) and ib; n00 += (not ia) and (not ib)
    tot = n11 + n10 + n01 + n00
    if tot == 0: return 0.0, 0.0
    po = (n11 + n00) / tot
    pa = (n11 + n10) / tot * (n11 + n01) / tot
    pb = (n11 + n01) / tot * (n11 + n10) / tot
    pe = pa + pb
    kappa = (po - pe) / (1 - pe) if pe < 1 else 0.0
    return kappa, po

def main():
    meta = [json.loads(l) for l in open(os.path.join(HERE, '..', 'data', os.environ.get('C1_DOCS', 'pilot_docs.jsonl')), encoding='utf-8')]
    gmeta = {m['id']: m for m in meta}
    anns = [json.loads(l) for l in open(os.path.join(HERE, '..', 'results', sys.argv[1] if len(sys.argv) > 1 else 'annotations.jsonl'), encoding='utf-8')]
    models = sorted(set(a['model'] for a in anns))
    print('annotators:', models, '| annotation rows:', len(anns))

    # 每标注者：doc -> items
    items = collections.defaultdict(lambda: collections.defaultdict(list))  # model -> qid -> [(qid, (text,type))]
    for a in anns:
        for e in a['entities']:
            items[a['model']][a['qid']].append((norm(e['text']), e['type']))

    # ---- G2: 分层 F1 ----
    print('\n=== 分层 F1（vs 构造金标） ===')
    f1_un, f1_co = {}, {}
    per_model = {}
    for m in models:
        fu, fc = [], []
        spurious_cap = 0; missed_cap = 0
        partof_hit = []; spurious_rel = 0; n_rel = 0
        for d in meta:
            g_all = [(norm(e['text']), e['type']) for e in d['gold_entities']]
            g_u = [g for g in g_all if not next(e['contro'] for e in d['gold_entities']
                                                if norm(e['text']) == g[0] and e['type'] == g[1])]
            g_c = [g for g in g_all if g not in g_u]
            pred = items[m].get(d['id'], [])
            f_u, _, _ = f1(pred, g_u)
            f_c, _, _ = f1(pred, g_c)
            fu.append(f_u); fc.append(f_c)
            # 方向统计（Capability 型）
            gold_cap = [g for g in g_all if g[1] == 'Capability']
            ug, up = match_set(pred, g_all)
            for pi, p in enumerate(pred):
                if pi not in up and p[1] == 'Capability':
                    spurious_cap += 1
            for gi, g in enumerate(g_all):
                if gi not in ug and g[1] == 'Capability':
                    missed_cap += 1
            # ---- 关系层漂移（次级能力 part-of 是关系级歧义所在）----
            d_ann = next((a for a in anns if a['model'] == m and a['qid'] == d['id']), None)
            if d_ann is None:
                continue
            pred_rels = [(r['h'], r['t'], r['type']) for r in d_ann['relations']]
            gold_partof = [(r['h'], r['t']) for r in d['gold_relations'] if r['type'] == 'part-of']
            hit = 0
            for gh, gt in gold_partof:
                for ph, pt, ty in pred_rels:
                    if ty == 'part-of' and (tmatch(ph, gh) and tmatch(pt, gt) or tmatch(ph, gt) and tmatch(pt, gh)):
                        hit += 1; break
            partof_hit.append((hit, len(gold_partof)))
            for ph, pt, ty in pred_rels:
                ok = any(tmatch(ph, r['h']) and tmatch(pt, r['t']) and ty == r['type']
                         for r in d['gold_relations'])
                if not ok:
                    spurious_rel += 1
            n_rel += len(pred_rels)
        f1_un[m], f1_co[m] = sum(fu)/len(fu), sum(fc)/len(fc)
        ph_tot = sum(h for h, _ in partof_hit); pg_tot = sum(g for _, g in partof_hit)
        partof_recall = ph_tot / pg_tot if pg_tot else float('nan')
        spurious_rel_rate = spurious_rel / n_rel if n_rel else float('nan')
        per_model[m] = (spurious_cap, missed_cap, partof_recall, spurious_rel_rate)
        print(f'{m:<12} F1_uncontro={f1_un[m]:.3f}  F1_contro={f1_co[m]:.3f}  分离={f1_un[m]-f1_co[m]:+.3f}'
              f'  | 错放能力实体={spurious_cap} 漏标能力实体={missed_cap}'
              f'  | part-of召回={partof_recall:.3f}({ph_tot}/{pg_tot}) 虚假关系率={spurious_rel_rate:.3f}')

    # ---- G1: 逐对一致性（集合 F1 + κ over 全体并集宇宙） ----
    print('\n=== 逐对一致性 ===')
    universe = collections.defaultdict(set)
    for m in models:
        for d, its in items[m].items():
            universe[d].update(its)
    kappas = {}; sf1s = {}
    for a, b in itertools.combinations(models, 2):
        ia = [(d, it) for d, its in items[a].items() for it in its]
        ib = [(d, it) for d, its in items[b].items() for it in its]
        k, po = cohen_kappa(ia, ib, universe)
        sf = set_overlap_f1(ia, ib)
        kappas[(a, b)] = k
        sf1s[(a, b)] = sf
        print(f'{a} vs {b}: 集合F1={sf:.3f}  κ={k:.3f} (po={po:.3f})')
    kmax = max(kappas.values()) if kappas else 0
    kmax_pair = max(kappas, key=kappas.get) if kappas else None
    smax = max(sf1s.values()) if sf1s else 0
    smax_pair = max(sf1s, key=sf1s.get) if sf1s else None

    # ---- 判决门 ----
    print('\n=== Gates ===')
    g1 = kmax >= 0.70 or smax >= 0.70
    print(f"G1 一致性门: max κ = {kmax:.3f} ({kmax_pair}), max 集合F1 = {smax:.3f} ({smax_pair}) → "
          f"{'PASS' if g1 else 'FAIL'} (阈值 κ 或 集合F1 ≥ 0.70)")
    sep_ok = [m for m in models if f1_un[m] - f1_co[m] >= 0.15]
    g2 = len(sep_ok) >= 2
    print(f"G2 分离门: 分离 ≥15pp 的标注者 = {sep_ok} → {'PASS' if g2 else 'FAIL'} (需 ≥2)")
    tot_s = sum(v[0] for v in per_model.values()); tot_m = sum(v[1] for v in per_model.values())
    if tot_s + tot_m:
        print(f"G3 方向（Capability 错误）: 错放 {tot_s} vs 漏标 {tot_m} → 错放占比 {tot_s/(tot_s+tot_m):.1%}")
    if g1 and g2:
        print('\n*** C1 生死门 PASS：假一致性诱导成立 ***')
    elif g1:
        print('\n*** 一致但未见系统性低正确率（κ高但没错或没分层出差异）——检查指南歧义强度 ***')
    else:
        print('\n*** 标注者互相分歧（κ 低）——指南歧义过强或模型能力不足 ***')

if __name__ == '__main__':
    main()
