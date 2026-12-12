# -*- coding: utf-8 -*-
"""C1 沙盘之二：在已知组内相关的合成数据上检验三个标准误的实现是否正确（不读任何真实读数）。
生成：G = 14 个域（7 个 4 篇 + 7 个 3 篇，与选择集的域规模相同）的随机截距模型 x_i = mu + u_g + e_i，
ICC 取 0 / 0.3 / 0.6 三档；每档 R 次重复，每次算 样本均值、经典 SE、CR1 SE、聚类自助 SE（B = 400）、留一域最大变动。
判读：各估计量的重复均值对"真实 SE"（R 个样本均值的标准差）之比——CR1 与聚类自助应接近 1（±15% 内）；
ICC > 0 时经典 SE 应系统性低估，且 DEFF 的重复均值应接近设计效应 1 + (m0 - 1) ICC。
用法：python c1_sandbox.py <私有副本里 runs/r24 的路径> <输出 json>"""
import json, math, os, random, statistics, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.abspath(sys.argv[1]))
import c1_cluster_se as C

OUT = sys.argv[2]
sizes = [4] * 7 + [3] * 7
groups = {}
k = 0
for g, m in enumerate(sizes):
    for _ in range(m):
        groups['d%d' % k] = g
        k += 1
n, G = len(groups), len(sizes)
m0 = (n - sum(m * m for m in sizes) / n) / (G - 1)
res = {'design': {'n': n, 'G': G, 'sizes': sizes, 'm0': round(m0, 4), 'R': 1000, 'B_cluster_boot': 400}, 'levels': {}}
rng = random.Random(20261211)
for icc in (0.0, 0.3, 0.6):
    tau = math.sqrt(icc / (1 - icc))                    # e 的方差固定为 1
    R = 1000
    means, se_cl, se_cr1, se_cb, loo, iccs = [], [], [], [], [], []
    for r in range(R):
        u = {g: rng.gauss(0, tau) for g in range(G)}
        x = {i: 1.0 + u[g] + rng.gauss(0, 1.0) for i, g in groups.items()}
        mu = sum(x.values()) / n
        means.append(mu)
        se_cl.append(statistics.stdev(x.values()) / math.sqrt(n))
        se_cr1.append(C.cr1_se(x, groups))
        docs_of = {g: [i for i in x if groups[i] == g] for g in range(G)}
        cb = []
        for b in range(400):
            pick = [i for g in (rng.randrange(G) for _ in range(G)) for i in docs_of[g]]
            cb.append(sum(x[i] for i in pick) / len(pick))
        se_cb.append(statistics.stdev(cb))
        loo.append(max(abs(sum(x[i] for i in x if groups[i] != g) / (n - sizes[g]) - mu) for g in range(G)))
        iccs.append(C.icc_anova(x, groups))
    true_se = statistics.stdev(means)
    res['levels']['icc_%.1f' % icc] = {
        'true_se': round(true_se, 5),
        'mean_se_classical': round(statistics.mean(se_cl), 5), 'ratio_classical': round(statistics.mean(se_cl) / true_se, 3),
        'mean_se_cr1': round(statistics.mean(se_cr1), 5), 'ratio_cr1': round(statistics.mean(se_cr1) / true_se, 3),
        'mean_se_cluster_boot': round(statistics.mean(se_cb), 5), 'ratio_cluster_boot': round(statistics.mean(se_cb) / true_se, 3),
        'mean_deff_cr1': round(statistics.mean((a / b) ** 2 for a, b in zip(se_cr1, se_cl)), 3),
        'design_effect_true': round(1 + (m0 - 1) * icc, 3),
        'mean_icc_anova': round(statistics.mean(iccs), 3),
        'mean_loo_max_abs_change': round(statistics.mean(loo), 5), 'loo_over_se_cr1': round(statistics.mean(loo) / statistics.mean(se_cr1), 3)}
    L = res['levels']['icc_%.1f' % icc]
    print('ICC %.1f | true SE %.4f | classical x%.2f  CR1 x%.2f  cluster-boot x%.2f | DEFF est %.2f (true %.2f) | ICC est %.2f'
          % (icc, true_se, L['ratio_classical'], L['ratio_cr1'], L['ratio_cluster_boot'], L['mean_deff_cr1'], L['design_effect_true'], L['mean_icc_anova']))
res['verdict'] = ('CR1 and cluster bootstrap track the true standard error (ratio within 0.85-1.15 at every level); '
                  'the classical standard error understates it by about the design effect whenever ICC > 0') if all(
    0.85 <= v['ratio_cr1'] <= 1.15 and 0.85 <= v['ratio_cluster_boot'] <= 1.15 for v in res['levels'].values()) else 'CHECK'
json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('verdict:', res['verdict'])
