# -*- coding: utf-8 -*-
"""G1 分析（不调用任何模型）：读 g1_items.jsonl 与 g1_judge.jsonl，输出 G1_OPERANDS.json（计数）、G1_READINGS.json（比率与区间）、G1_REPORT.md。
读数定义在本文件里固定，随预注册一起哈希；读数后不改。
  检出率 = 判“不应当抽取”的比例（分裁判计；“两裁判均拒”= 协议里决定移除的规则）
  假阳率 = 完好金标（A 臂）上同一规则的比例；对照（B 臂）同式
  区间   = Wilson 95%（主）；按文档聚类的自助 95%（次，10,000 次，种子 20261209）
  无门、无假设检验；判不出（None）的裁判判定不进该裁判的分母，“两裁判均拒”里计为未拒并单列条数。"""
import io, os, sys, json, math, random, collections, hashlib, datetime
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
import g1_prompts as P
YES, NO, AMB = '应当抽取', '不应当', '歧义'      # 勘误 1：g1_prompts.py 无这三个常量；与 parse_verdict 的返回值相同
Z = 1.959964
SEED = 20261209
NBOOT = 10000


def wilson(k, n):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def rate(rows, pred):
    n = len(rows)
    k = sum(1 for r in rows if pred(r))
    return {'k': k, 'n': n, 'rate': round(k / n, 4) if n else None, 'wilson95': wilson(k, n)}


def cluster_boot(rows, pred, rng):
    """按文档聚类自助：对文档集合有放回重抽，返回比率的 95% 百分位区间。"""
    by = collections.defaultdict(list)
    for r in rows:
        by[r['qid']].append(r)
    docs = list(by)
    if not docs:
        return [None, None]
    out = []
    ks = {d: sum(1 for r in by[d] if pred(r)) for d in docs}
    ns = {d: len(by[d]) for d in docs}
    m = len(docs)
    for _ in range(NBOOT):
        sample = [docs[rng.randrange(m)] for _ in range(m)]
        n = sum(ns[d] for d in sample)
        out.append(sum(ks[d] for d in sample) / n if n else 0.0)
    out.sort()
    return [round(out[int(0.025 * NBOOT)], 4), round(out[int(0.975 * NBOOT) - 1], 4)]


def kappa(pairs):
    cats = [YES, NO, AMB]
    n = len(pairs)
    if not n:
        return None
    po = sum(1 for a, b in pairs if a == b) / n
    ca = collections.Counter(a for a, _ in pairs)
    cb = collections.Counter(b for _, b in pairs)
    pe = sum((ca[c] / n) * (cb[c] / n) for c in cats)
    return round((po - pe) / (1 - pe), 4) if pe < 1 else None


def main():
    items = {x['item_id']: x for x in (json.loads(l) for l in io.open(os.path.join(HERE, 'g1_items.jsonl'), encoding='utf-8'))}
    judged = [json.loads(l) for l in io.open(os.path.join(HERE, 'g1_judge.jsonl'), encoding='utf-8')]
    by_id = {r['item_id']: r for r in judged}
    rows = []
    for iid, r in by_id.items():
        x = items[iid]
        rows.append({'item_id': iid, 'qid': x['qid'], 'group': x['arm'] if x['arm'] != 'inj' else x['defect'],
                     'rule': x['rule'], 'typ': x['typ'], 'ds': r['ds'], 'glm': r['glm'],
                     'orig_ds': x['orig_ds'], 'orig_glm': x['orig_glm']})
    groups = collections.OrderedDict((g, [r for r in rows if r['group'] == g]) for g in ('gold', 'ctrl', 'D1', 'D2', 'D3'))
    groups['D2_extend'] = [r for r in groups['D2'] if r['rule'].startswith('extend')]
    rng = random.Random(SEED)
    ops, rd = collections.OrderedDict(), collections.OrderedDict()
    for g, rs in groups.items():
        o = collections.OrderedDict()
        o['n_items'] = len(rs)
        o['n_documents'] = len({r['qid'] for r in rs})
        for j in ('ds', 'glm'):
            v = collections.Counter(r[j] for r in rs)
            o['%s_counts' % j] = {'yes': v[YES], 'no': v[NO], 'amb': v[AMB], 'none': v[None]}
        o['both_reject'] = sum(1 for r in rs if r['ds'] == NO and r['glm'] == NO)
        o['either_reject'] = sum(1 for r in rs if NO in (r['ds'], r['glm']))
        o['any_none'] = sum(1 for r in rs if r['ds'] is None or r['glm'] is None)
        o['both_yes'] = sum(1 for r in rs if r['ds'] == YES and r['glm'] == YES)
        ops[g] = o
        t = collections.OrderedDict()
        for j in ('ds', 'glm'):
            ok = [r for r in rs if r[j] is not None]
            t['%s_reject' % j] = rate(ok, lambda r: r[j] == NO)
            t['%s_endorse' % j] = rate(ok, lambda r: r[j] == YES)
            t['%s_amb' % j] = rate(ok, lambda r: r[j] == AMB)
        t['both_reject'] = rate(rs, lambda r: r['ds'] == NO and r['glm'] == NO)
        t['both_reject_cluster95'] = cluster_boot(rs, lambda r: r['ds'] == NO and r['glm'] == NO, rng)
        t['either_reject'] = rate(rs, lambda r: NO in (r['ds'], r['glm']))
        rd[g] = t
    # 与原锚定读数的漂移对照
    orig = {}
    for g, key in (('gold', 'orig'), ('ctrl', 'orig')):
        rs = groups[g]
        orig[g] = {'orig_endorse_ds': round(sum(1 for r in rs if r['orig_ds'] == YES) / len(rs), 4),
                   'orig_endorse_glm': round(sum(1 for r in rs if r['orig_glm'] == YES) / len(rs), 4),
                   'now_endorse_ds': rd[g]['ds_endorse']['rate'], 'now_endorse_glm': rd[g]['glm_endorse']['rate']}
    sep = {}
    for j in ('ds', 'glm'):
        a = rd['gold']['%s_endorse' % j]['rate']; b = rd['ctrl']['%s_endorse' % j]['rate']
        sep[j] = {'now': round(a - b, 4), 'orig': round(orig['gold']['orig_endorse_%s' % j] - orig['ctrl']['orig_endorse_%s' % j], 4)}      # 勘误 2：运算优先级笔误
    pairs = [(r['ds'], r['glm']) for r in rows if r['ds'] is not None and r['glm'] is not None]
    agree = {'n': len(pairs), 'exact': round(sum(1 for a, b in pairs if a == b) / len(pairs), 4) if pairs else None,
             'cohen_kappa_3cat': kappa(pairs), 'orig_exact_gold_ctrl': None}
    out_ops = {'experiment': 'G1_anchor_injection', 'analyzed_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
               'n_judged': len(rows), 'n_items': len(items), 'seed': SEED, 'operands': ops}
    out_rd = {'experiment': 'G1_anchor_injection', 'readings': rd, 'drift_vs_original': orig, 'separation_gold_minus_ctrl': sep,
              'judge_agreement': agree, 'intervals': 'Wilson 95%% (primary); document-cluster bootstrap 95%%, %d resamples, seed %d (secondary)' % (NBOOT, SEED),   # 勘误 3：字面百分号
              'script_sha256': hashlib.sha256(open(os.path.abspath(__file__), 'rb').read()).hexdigest()}
    json.dump(out_ops, io.open(os.path.join(HERE, 'G1_OPERANDS.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(out_rd, io.open(os.path.join(HERE, 'G1_READINGS.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    L = ['# G1 有效性锚缺陷注入分析 — 读数', '', '生成：%s；条目 %d / %d 已判；无门。' % (out_ops['analyzed_at'], len(rows), len(items)), '',
         '| 组 | n | DeepSeek 拒 | GLM 拒 | 两裁判均拒 [Wilson 95%] | 任一裁判拒 | 歧义(ds/glm) |', '|---|---|---|---|---|---|---|']
    for g, t in rd.items():
        f = lambda x: '—' if x['rate'] is None else '%.3f' % x['rate']
        L.append('| %s | %d | %s | %s | %s %s | %s | %s/%s |' % (
            g, t['both_reject']['n'], f(t['ds_reject']), f(t['glm_reject']), f(t['both_reject']), t['both_reject']['wilson95'], f(t['either_reject']),
            f(t['ds_amb']), f(t['glm_amb'])))
    L += ['', '按文档聚类的自助 95% 区间（两裁判均拒）：' + '；'.join('%s %s' % (g, t['both_reject_cluster95']) for g, t in rd.items()), '',
          '漂移对照（背书率，原 → 今）：gold DeepSeek %.3f → %.3f、GLM %.3f → %.3f；ctrl DeepSeek %.3f → %.3f、GLM %.3f → %.3f' % (
              orig['gold']['orig_endorse_ds'], orig['gold']['now_endorse_ds'], orig['gold']['orig_endorse_glm'], orig['gold']['now_endorse_glm'],
              orig['ctrl']['orig_endorse_ds'], orig['ctrl']['now_endorse_ds'], orig['ctrl']['orig_endorse_glm'], orig['ctrl']['now_endorse_glm']),
          '金标−对照分离度：DeepSeek 原 %.3f → 今 %.3f；GLM 原 %.3f → 今 %.3f' % (sep['ds']['orig'], sep['ds']['now'], sep['glm']['orig'], sep['glm']['now']),
          '裁判间一致：精确一致 %.3f，Cohen κ（三类）%s（n = %d）' % (agree['exact'], agree['cohen_kappa_3cat'], agree['n']), '']
    io.open(os.path.join(HERE, 'G1_REPORT.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L))
    print('\n'.join(L))


if __name__ == '__main__':
    main()
