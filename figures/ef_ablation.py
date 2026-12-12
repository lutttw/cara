# -*- coding: utf-8 -*-
"""Figure (ablation, English): two stacked panels.
a  Cumulative layers on the held-out 7B team: protocol → guideline layer (manual vs automatically selected examples)
   → validation layer. Bars show the composition of deviations per annotation; the number on top of each bar is strict
   accuracy. The final configuration (auto-selected examples + validation) is the rightmost bar.
b  Strict accuracy per iteration round on the induction set (strong model as annotator; round 0 = manual guideline);
   the filled marker is the round adopted.
Data: FINAL_CIV.json (panel a); specification-optimisation rounds (panel b, logged run). Drawn at final size (K * 3.07 in wide)."""
# Release variant (2026-12-06): inputs are repository-relative; outputs go to figures/out/ next to this script.
import os, sys, json
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efig_common import *      # noqa: F401,F403

NAME = 'ef_ablation'
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', 'CONCORD')
F = json.load(open(os.path.join(RES, 'FINAL_CIV.json'), encoding='utf-8'))
R = F['repair']
KEYS = [('Protocol', 'proto'), ('+ Guideline\n(hand-written)', 'b6_raw'), ('+ Valid.', 'b6_rules'),
        ('+ Guideline\n(strong-model outputs)', 'boot_raw'), ('+ Valid.', 'boot_rules'),
        ('+ Guideline\n(gold)', 'rand_raw'), ('+ Valid.\n(final)', 'rand_rules')]

K = kfit(SUPP_W)                                   # 补充材料图：按终尺寸绘制（0.98\textwidth = 6.35 in）
W = 3.07 * K
TOP, ha, hb, g = 0.23 * K, 1.05 * K, 0.95 * K, 0.48 * K       # TOP: panel letter and legend row
H = TOP + ha + g + hb + 0.42 * K
fig = plt.figure(figsize=(W, H))
L, Rr = 0.50, W - 0.05


def pos(x0, y0, w, h): return [x0 / W, y0 / H, w / W, h / H]


axa = fig.add_axes(pos(L, H - TOP - ha, Rr - L, ha))
axb = fig.add_axes(pos(L, 0.42 * K, Rr - L, hb))


def clean(ax):
    frame(ax, grid=None)


# ---- a cumulative layers ----
tot = [(R[k]['spur'] + R[k]['bd'] + R[k]['miss']) / 200 for _, k in KEYS]      # 每次标注（1 篇 × 1 模型）的平均偏离数
ymax = 5 * int((max(tot) + 5) // 5 + 1)
for xx, (_, k) in enumerate(KEYS):
    v = R[k]; s, b, m = v['spur'] / 200, v['bd'] / 200, v['miss'] / 200
    kw = dict(edgecolor=INK, linewidth=0.8)
    axa.bar(xx, s, 0.58, color=DARK, **kw); axa.bar(xx, b, 0.58, bottom=s, color=MID, **kw)
    axa.bar(xx, m, 0.58, bottom=s + b, color='white', **kw)
    axa.text(xx, s + b + m + ymax * 0.03, f'{v["strict"]:.3f}', fontsize=NOTE, fontweight='bold', ha='center', va='bottom')
axa.set_xticks(range(len(KEYS))); axa.set_xticklabels([n for n, _ in KEYS], fontsize=TICK, linespacing=1.25)
axa.tick_params(axis='x', length=2, pad=2); axa.tick_params(axis='y', labelsize=TICK, pad=2, length=2)
axa.set_ylabel('Deviations per annotation', fontsize=AXIS, labelpad=2); axa.set_ylim(0, ymax)
axa.set_yticks(np.arange(2, ymax, 2))                           # 不标 0：刻度数字会与横轴轴线相碰
axa.spines['bottom'].set_bounds(-0.5, len(KEYS) - 0.5)
clean(axa)
panel_letter(axa, 'a', dx_pt=-1, dy_pt=3)
legend_row(axa, [swatch(DARK, 'Spurious'), swatch(MID, 'Boundary'), swatch('white', 'Omission')], ['Spurious', 'Boundary', 'Omission'], pad_pt=3.5)

# ---- b iteration trajectory ----
T = [{'round': i, 'strict': v} for i, v in enumerate((0.829, 0.825, 0.920, 0.950, 0.981, 1.000))]  # specification-optimisation rounds (DeepSeek optimiser, induction set)
best = max(t['strict'] for t in T)
xs = [t['round'] for t in T]; ys = [t['strict'] for t in T]
axb.plot(xs, ys, '-', color=INK, lw=1.6, zorder=2)
ylo = min(ys) - 0.03
for i, (xx, yy) in enumerate(zip(xs, ys)):
    taken = abs(yy - best) < 1e-12
    axb.plot(xx, yy, 'o', ms=6.0, mfc=(INK if taken else 'white'), mec=INK, mew=0.9, zorder=3)
    rise_in = i > 0 and yy - ys[i - 1] > 0.03          # a steep segment arrives at this point
    rise_out = i + 1 < len(ys) and ys[i + 1] - yy > 0.03  # a steep segment leaves this point
    if i == 0 and rise_out:                              # start point: label below, clear of the rising line and the y axis
        axb.text(xx, yy - (1.03 - ylo) * 0.035, f'{yy:.3f}', fontsize=NOTE, ha='center', va='top')
    elif rise_in and rise_out:                           # mid-rise point: label on the left
        axb.text(xx - 0.12, yy + (1.03 - ylo) * 0.02, f'{yy:.3f}', fontsize=NOTE, ha='right', va='bottom')
    elif rise_out:                                   # 线从此点陡升：标签放左侧避开线
        axb.text(xx - 0.12, yy + (1.03 - ylo) * 0.02, f'{yy:.3f}', fontsize=NOTE, ha='right', va='bottom')
    else:
        axb.text(xx, yy + (1.03 - ylo) * 0.03, f'{yy:.3f}', fontsize=NOTE, ha='center', va='bottom')
axb.set_xticks(xs); axb.set_xlim(-0.4, len(xs) - 0.6); axb.set_ylim(ylo, 1.03)
axb.set_yticks([t for t in (0.85, 0.90, 0.95, 1.00) if t >= ylo])
axb.yaxis.set_major_formatter(mpl.ticker.FormatStrFormatter('%.2f'))
axb.tick_params(labelsize=TICK, pad=2, length=2)
axb.set_xlabel('Iteration round (round 0 = manual guideline)', fontsize=AXIS, labelpad=2); axb.set_ylabel('Strict set-F1 (induction set)', fontsize=AXIS, labelpad=2)
clean(axb)
panel_letter(axb, 'b', dx_pt=-1, dy_pt=3)

require_matplotlib_panel_alignment(fig, axes=[axa, axb], panel_ids=['a', 'b'], column_groups=[['a', 'b']],
                                   json_out=os.path.join(CF.QA, NAME + '.alignment.json'), tolerance_pt=1.5,
                                   gutter_tolerance_pt=1.5, require_panel_labels=True, strict=True)
save(fig, NAME)
