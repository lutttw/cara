# -*- coding: utf-8 -*-
"""Figure (shape of spurious consensus, English): demonstration doses on the induction set (50 documents, four annotators).
a  Max. pairwise agreement and accuracy against the gold under the four doses D0-D3; the 0.70 agreement gate and the 0.85 floor.
b  Items extracted by >= 3 of 4 annotators and absent from the gold ("shared wrong items"), with their share of all wrong pairs.
Data: CIV_PHENOMENON.json.
Style: 2026-12-06 restyle after the accepted ESWA papers (efig_common): Arial, 8 pt ticks / 9 pt axis titles, bold panel letters and
titles, full frame with light grid, framed legend, values printed on the data. Drawn at the final printed width (0.84\\textwidth = 5.77 in)."""
# Release variant (2026-12-06): inputs are repository-relative; outputs go to figures/out/ next to this script.
import os, sys, json
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efig_common import *      # noqa: F401,F403

NAME = 'ef_shape'
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', 'CONCORD')
PH = {r['arm']: r for r in json.load(open(os.path.join(RES, 'CIV_PHENOMENON.json'), encoding='utf-8'))}
ORDER = ['D0 无示例', 'D1 格式示例', 'D2 误导示例', 'D3 纠错示例']
LAB = ['D0', 'D1', 'D2', 'D3']
x = np.arange(len(ORDER))
agr = np.array([PH[k]['max_pair'] for k in ORDER])
acc = np.array([PH[k]['acc_mean'] for k in ORDER])
sh = np.array([PH[k]['shared_wrong'] for k in ORDER])
shs = np.array([100 * PH[k]['shared_share'] for k in ORDER])

W = WIDE                                   # 0.84\textwidth：终尺寸
HP = 2.10
L, GUT, Rm = 0.62, 0.62, 0.06
pw = (W - L - GUT - Rm) / 2
TOP, BOT = 0.30, 0.30
H = TOP + HP + BOT
fig = plt.figure(figsize=(W, H))
axa = fig.add_axes([L / W, BOT / H, pw / W, HP / H])
axb = fig.add_axes([(L + pw + GUT) / W, BOT / H, pw / W, HP / H])

# ---- a: agreement vs accuracy ----
Y0, Y1 = 0.55, 0.88
axa.fill_between(x, acc, agr, where=agr >= acc, color=PALE, alpha=0.45, lw=0, zorder=1)
axa.axhline(0.70, color=INK, lw=0.9, ls=(0, (4, 2)), zorder=2)
axa.axhline(0.85, color=INK, lw=0.9, ls=(0, (1.5, 2)), zorder=2)
axa.text(1.95, 0.703, 'agreement gate', fontsize=NOTE, ha='center', va='bottom', color=INK)
axa.text(len(x) - 0.55, 0.846, 'accuracy floor', fontsize=NOTE, ha='right', va='top', color=INK)
axa.plot(x, agr, '-', color=DARK, lw=1.8, zorder=3)
axa.plot(x, agr, 'o', ms=6.5, mfc=DARK, mec=INK, mew=0.6, zorder=4, label='Max. pairwise agreement')
axa.plot(x, acc, '-', color=MID, lw=1.8, zorder=3)
axa.plot(x, acc, 'o', ms=6.5, mfc=MID, mec=INK, mew=0.6, zorder=4, label='Accuracy against the gold')
XL = (-0.78, len(x) - 0.5)                 # 左侧留出一个标签宽：D0 的两个读数放在点的左边
for xi, a_, b_ in zip(x, agr, acc):
    if xi == 0:      # D0: both series rise to the right, so each value sits on the free side of its point
        axa.text(xi - 0.09, a_ + 0.004, f'{a_:.3f}', fontsize=NOTE, ha='right', va='bottom', color=DARK)
        axa.text(xi - 0.09, b_ - 0.005, f'{b_:.3f}', fontsize=NOTE, ha='right', va='top', color=MID)
    else:
        axa.text(xi, a_ + 0.019, f'{a_:.3f}', fontsize=NOTE, ha='center', va='bottom', color=DARK)
        if xi == 1:   # the rising segment D0-D1 ends at this point; put the value to its right
            axa.text(xi + 0.09, b_ - 0.013, f'{b_:.3f}', fontsize=NOTE, ha='left', va='top', color=MID)
        else:
            axa.text(xi, b_ - 0.013, f'{b_:.3f}', fontsize=NOTE, ha='center', va='top', color=MID)
legend(axa, loc='lower right', bbox_to_anchor=(1.0, 0.0), handlelength=1.4, borderaxespad=0.5)
axa.set_xticks(x); axa.set_xticklabels(LAB)
axa.set_xlim(*XL); axa.set_ylim(Y0, Y1)
axa.set_yticks([0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85])
axa.set_ylabel('Strict set-F1', fontsize=AXIS)
frame(axa, grid=None)                         # 每个点都标数值：不加网格（同 CXR 已录论文图 5 的做法）
panel_title(axa, 'a', 'Agreement and accuracy')

# ---- b: shared wrong items ----
axb.bar(x, sh, width=0.58, color=DARK, edgecolor=INK, linewidth=0.8, zorder=3)
for xi, n_, s_ in zip(x, sh, shs):
    axb.text(xi, n_ + 5, f'{n_}', fontsize=NOTE, fontweight='bold', ha='center', va='bottom', color=INK)
    axb.text(xi, n_ + 36, f'{s_:.1f}%', fontsize=NOTE, ha='center', va='bottom', color=INK)
axb.set_xticks(x); axb.set_xticklabels(LAB)
axb.set_xlim(*XL); axb.set_ylim(0, 185)
axb.set_yticks([0, 40, 80, 120, 160])
axb.set_ylabel('Items', fontsize=AXIS)
frame(axb, grid=None)                         # 每根柱都标数值：不加网格
panel_title(axb, 'b', 'Shared wrong items')

require_matplotlib_panel_alignment(fig, axes=[axa, axb], panel_ids=['a', 'b'], row_groups=[['a', 'b']], column_groups=[],
                                   json_out=os.path.join(CF.QA, NAME + '.alignment.json'), tolerance_pt=1.5,
                                   gutter_tolerance_pt=1.5, require_panel_labels=True, strict=True)
save(fig, NAME)
