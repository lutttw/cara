# -*- coding: utf-8 -*-
"""C1（第二十四轮修订方案 A1 项）：Table 10 十四个配置在选择集（50 篇）上的按域聚类稳健标准误——
对 runs/r16/A1_SELECTION_SE.json（文档级自助标准误）的敏感性读数，回应外部评审"文档级自助忽略域内相关"的意见。
方法：复用发布包自带验证器的评分函数（load_batch / doc_f1 / vcap / fused_of），逐文档算实体级 strict set-F1
（四标注者每篇均值，与印值及 A1 记录同口径、同一组臂）；聚类变量 = 文档所属的 14 个域。
三个读数，每个臂各报：
  (1) CR1 三明治标准误（主读数）：SE^2 = G/(G-1) * (n-1)/(n-k) * sum_g (sum_{i in g} e_i)^2 / n^2，e_i = x_i - xbar，k = 1；
  (2) 聚类自助：有放回抽 14 个域（整域带入），B、种子取预注册值；均值 = 抽中文档得分之和 / 抽中文档数；
  (3) 留一域：依次去掉一个域重算均值，报相对全样本均值的最大变动。
并列报：经典标准误 sd/sqrt(n)、文档级自助标准误（与 A1 同种子同 B，自检门要求逐位复现 A1 记录）、
设计效应 DEFF = (SE_CR1 / SE_classical)^2、ANOVA 估计的组内相关 ICC。
与裁决有关的量：每个臂在文档级 SE 与 CR1 SE 下的 余量/SE（余量 = 印值 - 0.85）及条件 (vi) 状态。
自检门（正式样本 = 选择集）：点估计均值复现验收记录的 4 位操作数到 4 位小数；文档级自助 SE 复现 A1 记录到 6 位小数；
任一不过即终止，不写记录。
用法：python c1_cluster_se.py [--sample heldout|pool] [--out 路径]   （解释器 = conda pytorch；CARA_RELEASE 可指发布包根；
      --sample pool 只用于沙盘试跑，不是预注册的正式样本）"""
import datetime, hashlib, io, json, math, os, random, statistics, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REL = os.environ.get('CARA_RELEASE') or os.path.abspath(os.path.join(HERE, '..', '..'))
assert os.path.isfile(os.path.join(REL, 'verify_readings.py')), 'release root not found: ' + REL
sys.path.insert(0, os.path.join(REL, 'scoring'))
sys.path.insert(0, REL)
import verify_readings as VR          # 发布包验证器（main 有 __main__ 保护，导入安全）

argv = sys.argv[1:]
SAMPLE = argv[argv.index('--sample') + 1] if '--sample' in argv else 'heldout'
OUT = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(HERE, 'C1_CLUSTER_SE.json')
assert SAMPLE in ('heldout', 'pool'), SAMPLE

# ---- 预注册常数（与 A1 记录对齐的部分逐字相同）----
A1_SEED, A1_B = 20261208, 2000          # A1 的文档级自助（自检复现用）
C1_SEED, C1_B = 20261210, 2000          # 本记录的聚类自助（预注册值）
FLOOR = 0.85
PRINTED = {                             # Table 10 (tab:verdicts) 印值，3 位小数
    'd0': 0.616, 'rand_raw': 0.964, 'rand_rules': 0.965,
    'b6_raw': 0.840, 'b6_rules': 0.845,
    'boot_raw': 0.911, 'boot_rules': 0.921,
    'zo_raw': 0.936, 'zo_rules': 0.940,
    'opro_raw': 0.375, 'opro_rules': 0.392,
    'opro_rand_raw': 0.022, 'opro_rand_rules': 0.024,
    'fused': 0.983,
}
RECORD_KEY = {'d0': 'proto', 'rand_raw': 'rand_raw', 'rand_rules': 'rand_rules', 'b6_raw': 'b6_raw', 'b6_rules': 'b6_rules',
              'boot_raw': 'boot_raw', 'boot_rules': 'boot_rules', 'zo_raw': 'zo_raw', 'zo_rules': 'zo_rules',
              'opro_raw': 'opro_raw', 'opro_rules': 'opro_rules', 'opro_rand_raw': 'opro_rand_raw',
              'opro_rand_rules': 'opro_rand_rules', 'fused': 'deployable'}          # CIV_ACCEPTANCE.arms.heldout 的 4 位操作数
if SAMPLE == 'heldout':
    RAW = {'d0': 'civ_heldout_d0.jsonl', 'rand_raw': 'civ_heldout_rand.jsonl', 'b6_raw': 'civ_heldout_b6.jsonl',
           'boot_raw': 'civ_heldout_boot.jsonl', 'zo_raw': 'civ_heldout_zo.jsonl',
           'opro_raw': 'civ_heldout_opro.jsonl', 'opro_rand_raw': 'civ_heldout_opro_rand.jsonl'}
    GOLD = os.path.join('CONCORD', 'civ_heldout.jsonl')
else:                                    # 沙盘：复现池（180 篇）上的四个臂（CIV_ACCEPTANCE.arms.pool 的键）
    RAW = {'d0': 'civ_pool_d0.jsonl', 'rand_raw': 'civ_pool_rand.jsonl'}
    GOLD = os.path.join('CONCORD', 'civ_pool.jsonl')
    PRINTED = {k: v for k, v in PRINTED.items() if k in ('d0', 'rand_raw', 'rand_rules', 'fused')}
    RECORD_KEY = {k: v for k, v in RECORD_KEY.items() if k in PRINTED}


def load(name):
    return VR.load_batch(RAW[name], GOLD, VR.M4, results_dir=VR.RES)


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def cr1_se(x, groups):
    """CR1 三明治标准误（仅截距的均值模型）。x: {id: value}；groups: {id: group}"""
    n = len(x)
    mean = sum(x.values()) / n
    S = {}
    for i, v in x.items():
        S[groups[i]] = S.get(groups[i], 0.0) + (v - mean)
    G = len(S)
    return math.sqrt(G / (G - 1) * (n - 1) / (n - 1) * sum(s * s for s in S.values()) / (n * n))


def icc_anova(x, groups):
    """单向随机效应模型的 ANOVA 组内相关估计：ICC = (MSB - MSW) / (MSB + (m0 - 1) MSW)。"""
    by = {}
    for i, v in x.items():
        by.setdefault(groups[i], []).append(v)
    n, G = len(x), len(by)
    gm = sum(x.values()) / n
    ssb = sum(len(v) * (sum(v) / len(v) - gm) ** 2 for v in by.values())
    ssw = sum(sum((u - sum(v) / len(v)) ** 2 for u in v) for v in by.values())
    msb, msw = ssb / (G - 1), ssw / (n - G)
    m0 = (n - sum(len(v) ** 2 for v in by.values()) / n) / (G - 1)
    return (msb - msw) / (msb + (m0 - 1) * msw)


def status(margin, se):
    """条件 (ii)/(vi) 的状态：余量 <= 0 为未达地板；余量在自助标准误的两倍以内为 sample-dependent；否则 stable。"""
    if margin <= 0:
        return 'below_floor'
    return 'sample_dependent' if margin <= 2 * se else 'stable'


def main():
    t0 = datetime.datetime.now()
    meta, _ = load('rand_raw')
    groups = {d['id']: d['domain'] for d in meta}
    ids = sorted(groups)
    n = len(ids)
    doms = sorted(set(groups.values()))
    docs_of = {g: [i for i in ids if groups[i] == g] for g in doms}
    G = len(doms)
    arms, doc = {}, {}
    for name in RAW:
        _, A = load(name)
        arms[name] = A
        doc[name] = VR.doc_f1(meta, A)
        if name != 'd0':
            R = VR.vcap(meta, A)
            arms[name[:-4] + '_rules'] = R
            doc[name[:-4] + '_rules'] = VR.doc_f1(meta, R)
    F, _ = VR.fused_of(meta, arms['rand_raw'])
    doc['fused'] = VR.doc_f1(meta, F)
    names = list(PRINTED)
    for name in names:
        assert sorted(doc[name]) == ids, ('arm does not cover every document', name)

    # ---- 自检门 1：点估计复现验收记录的 4 位操作数 ----
    acc = json.load(io.open(os.path.join(REL, 'runs', 'CONCORD', 'CIV_ACCEPTANCE.json'), encoding='utf-8'))
    H = acc['arms'][SAMPLE]
    means = {name: sum(doc[name][i] for i in ids) / n for name in names}
    for name in names:
        assert round(means[name], 4) == round(H[RECORD_KEY[name]]['ii'], 4), (name, means[name], H[RECORD_KEY[name]]['ii'])
    # ---- 自检门 2：文档级自助 SE 复现 A1 记录（同种子、同 B、同一抽样循环）----
    rng = random.Random(A1_SEED)
    bm = {name: [] for name in names}
    for b in range(A1_B):
        pick = [ids[rng.randrange(n)] for _ in range(n)]
        for name in names:
            d = doc[name]
            bm[name].append(sum(d[i] for i in pick) / n)
    se_doc = {name: statistics.stdev(bm[name]) for name in names}
    if SAMPLE == 'heldout':
        a1 = json.load(io.open(os.path.join(REL, 'runs', 'r16', 'A1_SELECTION_SE.json'), encoding='utf-8'))
        for name in names:
            assert round(se_doc[name], 6) == a1['arms'][name]['se'], (name, se_doc[name], a1['arms'][name]['se'])
            # A1 记录的 mean 是自助分布的均值（与点估计相差约 SE/sqrt(B)），不要求相等；点估计由自检门 1 对验收记录
    print('self-check ok: %s | %d documents | %d domains | point estimates reproduce the acceptance record%s' % (
        SAMPLE, n, G, '; document-level bootstrap SE reproduces A1' if SAMPLE == 'heldout' else ''))

    # ---- 聚类自助（预注册的 B 与种子）----
    rng2 = random.Random(C1_SEED)
    cm = {name: [] for name in names}
    for b in range(C1_B):
        draw = [doms[rng2.randrange(G)] for _ in range(G)]
        pick = [i for g in draw for i in docs_of[g]]
        m = len(pick)
        for name in names:
            d = doc[name]
            cm[name].append(sum(d[i] for i in pick) / m)
    out = {'record': 'C1_CLUSTER_SE', 'created': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
           'sample': 'selection set (data/CONCORD/civ_heldout.jsonl, 50 documents)' if SAMPLE == 'heldout' else 'replication pool (sandbox)',
           'n_docs': n, 'n_domains': G, 'domain_sizes': {g: len(docs_of[g]) for g in doms},
           'A1_seed': A1_SEED, 'A1_B': A1_B, 'C1_seed': C1_SEED, 'C1_B': C1_B, 'floor': FLOOR,
           'statistic': 'entity-level strict set-F1, document-level mean over the four annotators (same functions as verify_readings.py and runs/r16/a1_selection_se.py); fused = mv_fused(rand_raw, tau=0.3)',
           'cluster_variable': "the document's domain (data/CONCORD: field 'domain')",
           'cr1': 'SE^2 = G/(G-1) * sum_g (sum_{i in g} (x_i - xbar))^2 / n^2 (mean-only model, k = 1)',
           'cluster_bootstrap': 'resample the %d domains with replacement (%d draws), whole documents of every drawn domain enter with multiplicity; mean = sum of drawn scores / number of drawn documents' % (G, C1_B),
           'leave_one_domain_out': 'mean recomputed without each domain in turn; min and max deviation from the full-sample mean',
           'status_rule': 'below_floor if margin <= 0; sample_dependent if margin <= 2 * SE; else stable (margin = printed strict - 0.85)',
           'release_root_sha': {f: sha(os.path.join(REL, *f.split('/'))) for f in (
               'verify_readings.py', 'scoring/label_models.py', 'scoring/eval_v2.py', 'scoring/r4_common.py',
               'runs/CONCORD/CIV_ACCEPTANCE.json', 'data/CONCORD/civ_heldout.jsonl' if SAMPLE == 'heldout' else 'data/CONCORD/civ_pool.jsonl')},
           'script_sha256': sha(os.path.abspath(__file__)),
           'arms': {}}
    for name in names:
        x = doc[name]
        mu = means[name]
        sd = statistics.stdev(x[i] for i in ids)
        se_cl = sd / math.sqrt(n)
        se_cr1 = cr1_se(x, groups)
        ms = sorted(cm[name])
        loo = [abs(sum(x[i] for i in ids if groups[i] != g) / (n - len(docs_of[g])) - mu) for g in doms]
        margin = PRINTED[name] - FLOOR
        out['arms'][name] = {
            'printed_strict': PRINTED[name], 'mean': round(mu, 6), 'margin_to_floor_085': round(margin, 6),
            'se_classical': round(se_cl, 6), 'se_boot_doc': round(se_doc[name], 6),
            'se_cr1': round(se_cr1, 6), 'se_cluster_boot': round(statistics.stdev(cm[name]), 6),
            'ci95_cluster_boot': [round(ms[int(0.025 * C1_B)], 6), round(ms[int(0.975 * C1_B) - 1], 6)],
            'loo_max_abs_change': round(max(loo), 6), 'loo_domain_of_max': doms[loo.index(max(loo))],
            'deff_cr1': round((se_cr1 / se_cl) ** 2, 4) if se_cl else None, 'icc_anova': round(icc_anova(x, groups), 4),
            'margin_over_se_doc': round(margin / se_doc[name], 4) if se_doc[name] else None,
            'margin_over_se_cr1': round(margin / se_cr1, 4) if se_cr1 else None,
            'status_doc_se': status(margin, se_doc[name]), 'status_cr1': status(margin, se_cr1)}
        a = out['arms'][name]
        print('%-16s mean %.4f | SE doc %.4f  CR1 %.4f  cluster-boot %.4f | DEFF %.2f | M/SE doc %6.2f  CR1 %6.2f | %s -> %s' % (
            name, mu, se_doc[name], se_cr1, statistics.stdev(cm[name]), a['deff_cr1'] or 0,
            a['margin_over_se_doc'] or 0, a['margin_over_se_cr1'] or 0, a['status_doc_se'], a['status_cr1']))
    changed = [n_ for n_ in names if out['arms'][n_]['status_doc_se'] != out['arms'][n_]['status_cr1']]
    out['status_changes_under_cr1'] = changed
    out['max_deff_cr1'] = max((out['arms'][n_]['deff_cr1'] or 0) for n_ in names)
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
    print('written %s | status changes under CR1: %s | max DEFF %.2f | elapsed %.0f s' % (
        OUT, changed or 'none', out['max_deff_cr1'], (datetime.datetime.now() - t0).total_seconds()))


if __name__ == '__main__':
    main()
