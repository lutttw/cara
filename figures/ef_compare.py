# -*- coding: utf-8 -*-
"""Figure (comparison with the label-free baselines; full-width, English). New on 2026-12-06: it replaces the comparison table that stood in
the main text; the table itself moved to the supplement unchanged (exact intervals, paired-difference notes).
a  Selection set (50 documents); b  replication pool (180 documents). Strict accuracy (dot) with the document-level bootstrap 95% CI (bar) of the
label-free baselines acting on the unrevised outputs of the four 7B-8B annotators (orange) and of the CARA rows (blue). Right-hand column:
annotation passes per document. Rows without a pool reading were not run on the pool.
Data: ef_compare_data.json (readings of the former main-text table).
Style: the accepted ESWA papers (efig_common): Arial, 8 pt ticks / 9 pt axis titles, full frame, values printed next to the data.
Drawn at the final printed width (0.98\\textwidth = 6.73 in); fonts >= 8 pt; text kept editable (svg.fonttype none, pdf.fonttype 42)."""
import os, sys, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efig_common import *      # noqa: F401,F403
from matplotlib.lines import Line2D

NAME = 'ef_compare'
D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ef_compare_data.json'), encoding='utf-8'))
BASE, CARA = D['baselines'], D['cara']

W = FULL                                        # 0.98\textwidth：终尺寸
L, V, G, G2, COST = 1.55, 0.40, 0.22, 0.14, 0.70
pw = (W - L - 2 * V - G - G2 - COST) / 2
x_a, x_b = L, L + pw + V + G
x_cost = x_b + pw + V + G2
ROW, TOP, BOT = 0.19, 0.52, 0.42                # TOP = 共用图例行 + 面板小标题
Y0, Y1 = -0.6, 11.15
HP = (Y1 - Y0) * ROW
H = TOP + HP + BOT
fig = plt.figure(figsize=(W, H))
axa = fig.add_axes([x_a / W, BOT / H, pw / W, HP / H])
axb = fig.add_axes([x_b / W, BOT / H, pw / W, HP / H])
MS, MEW = 6.5, 0.6
GREY = '#7F7F7F'
ys_base = list(range(len(BASE)))
ys_cara = [len(BASE) + 0.55 + i for i in range(len(CARA))]
SEP = len(BASE) + 0.05                           # separator between the baseline block and the CARA block


def offy(ax, dx_in):
    """x = axes right edge + dx_in inches, y = data coordinate."""
    return ax.get_yaxis_transform() + ScaledTranslation(dx_in, 0.0, fig.dpi_scale_trans)


def panel(ax, key, title, letter, reading):
    for rows, ys, c in ((BASE, ys_base, MID), (CARA, ys_cara, DARK)):
        for r, y in zip(rows, ys):
            v = r[key]
            if v is None:
                ax.text(0.615, y, 'not run', fontsize=NOTE, ha='left', va='center', color=GREY)
                continue
            m, lo, hi = v
            if lo is not None:
                ax.plot([lo, hi], [y, y], color=c, lw=1.6, zorder=3, solid_capstyle='butt')
                ax.plot([lo, hi], [y, y], '|', ms=5.5, mew=1.3, color=c, zorder=4)
            ax.plot(m, y, 'o', ms=MS, mfc=c, mec=INK, mew=MEW, zorder=5)
            ax.text(1.0, y, f'{m:.3f}', fontsize=NOTE, ha='left', va='center', color=INK, clip_on=False, transform=offy(ax, 0.07))
    ax.axhline(SEP, color=INK, lw=0.8, zorder=2)
    ax.set_ylim(Y1, Y0); ax.set_xlim(0.55, 1.0)
    ax.set_xticks([0.6, 0.7, 0.8, 0.9, 1.0])
    ax.xaxis.set_major_formatter(mpl.ticker.FormatStrFormatter('%.1f'))
    ax.set_xlabel('Strict set-F1 [95% CI]', fontsize=AXIS, labelpad=2)
    frame(ax, grid=None)                         # 每行都在右列印出读数：不加网格
    panel_title(ax, letter, title)


panel(axa, 'sel', 'Selection set (50 documents)', 'a', True)
panel(axb, 'pool', 'Replication pool (180 documents)', 'b', False)
axa.set_yticks(ys_base + ys_cara)
axa.set_yticklabels([r['label'] for r in BASE] + [r['label'] for r in CARA])
axa.tick_params(axis='y', length=0, pad=4)
axb.tick_params(axis='y', length=0, labelleft=False)
# annotation passes, one column for both panels
for r, y in zip(BASE, ys_base):
    fig.text(x_cost / W, (BOT + (Y1 - y) * ROW) / H, r['passes'], fontsize=NOTE, ha='left', va='center', color=INK)
for r, y in zip(CARA, ys_cara):
    fig.text(x_cost / W, (BOT + (Y1 - y) * ROW) / H, r['passes'], fontsize=NOTE, ha='left', va='center', color=INK)
fig.text(x_cost / W, (BOT + HP + 0.05) / H, 'Annotation\npasses', fontsize=NOTE, ha='left', va='bottom', color=INK, linespacing=1.15)
fig.legend(handles=[Line2D([], [], marker='o', ls='-', lw=1.6, color=MID, mec=INK, mew=MEW, ms=MS, label='Label-free baselines on the unrevised outputs'),
                    Line2D([], [], marker='o', ls='-', lw=1.6, color=DARK, mec=INK, mew=MEW, ms=MS, label='CARA rows')],
           loc='upper left', bbox_to_anchor=(0.0, 1.0), ncol=2, fontsize=LEG, frameon=True, edgecolor='#A6A6A6', framealpha=1.0,
           handlelength=2.0, handletextpad=0.7, columnspacing=1.6, borderpad=0.45, borderaxespad=0.0)

require_matplotlib_panel_alignment(fig, axes=[axa, axb], panel_ids=['a', 'b'], row_groups=[['a', 'b']], column_groups=[],
                                   json_out=os.path.join(CF.QA, NAME + '.alignment.json'), tolerance_pt=1.5,
                                   gutter_tolerance_pt=1.5, require_panel_labels=True, strict=True)
save(fig, NAME)
