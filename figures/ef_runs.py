# -*- coding: utf-8 -*-
"""Figure (the real-gold program; single column, English). New on 2026-12-06: it replaces the ledger table that stood in the main text;
the table itself moved to the supplement unchanged (benchmark, certified scope, notes with the official-scorer readings).
Eleven pre-registered runs: open dot = mean, filled dot = LB95 (lower 95% bound of the run's declared statistic), dashed line = the 0.85 floor.
Colour restates the verdict printed in the right-hand column: orange = rejected, grey = screening probe (not a gate), blue = gate pass,
dark blue = certificate. Run 7 has no bound (mean only).
Data: ef_runs_data.json. Style: the accepted ESWA papers (efig_common): Arial, 8 pt ticks / 9 pt axis title, full frame.
Drawn at the final printed width (\\columnwidth = 3.31 in); fonts >= 8 pt; text kept editable (svg.fonttype none, pdf.fonttype 42)."""
import os, sys, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efig_common import *      # noqa: F401,F403
from matplotlib.lines import Line2D

NAME = 'ef_runs'
D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ef_runs_data.json'), encoding='utf-8'))
RUNS, FLOOR = D['runs'], D['floor']
GREY, LINK = '#7F7F7F', '#C8C8C8'
CLS = {'reject': MID, 'nogate': GREY, 'pass': DARK, 'cert': NAVY}

W = COL                                         # \columnwidth：终尺寸
L, AW, Rm = 1.42, 1.05, 0.80
ROW, TOP, BOT = 0.19, 0.26, 0.36
n = len(RUNS)
Y0, Y1 = -0.6, n - 1 + 0.6
HP = (Y1 - Y0) * ROW
H = TOP + HP + BOT
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([L / W, BOT / H, AW / W, HP / H])
x_ver = L + AW + 0.09                           # verdict column

for r in RUNS:
    y = r['n'] - 1
    c = CLS[r['class']]
    if r['lb'] is not None:
        ax.plot([r['lb'], r['mean']], [y, y], color=LINK, lw=2.0, zorder=2, solid_capstyle='round')
        ax.plot(r['lb'], y, 'o', ms=6.5, mfc=c, mec=INK, mew=0.6, zorder=5)
    ax.plot(r['mean'], y, 'o', ms=4.6, mfc='white', mec=c, mew=1.2, zorder=4)
    bold = r['class'] == 'cert'
    fig.text(x_ver / W, (BOT + (Y1 - y) * ROW) / H, r['verdict'], fontsize=NOTE, fontweight=('bold' if bold else 'normal'),
             ha='left', va='center', color=INK)
ax.axvline(FLOOR, color=INK, lw=0.9, ls=(0, (4, 2)), zorder=1)
ax.set_yticks([r['n'] - 1 for r in RUNS])
ax.set_yticklabels([f"{r['n']}  {r['label']}" for r in RUNS])
ax.tick_params(axis='y', length=0, pad=4)
ax.set_ylim(Y1, Y0); ax.set_xlim(0.0, 1.0)
ax.set_xticks([0, 0.5, 1.0]); ax.set_xticklabels(['0', '0.5', '1'])
ax.set_xlabel('LB95 of the run statistic', fontsize=AXIS, labelpad=2)
frame(ax, grid=None)
fig.legend(handles=[Line2D([], [], marker='o', ls='', mfc='white', mec=INK, mew=1.2, ms=4.6, label='Mean'),
                    Line2D([], [], marker='o', ls='', mfc=INK, mec=INK, ms=6.5, label='LB95'),
                    Line2D([], [], ls='--', color=INK, lw=0.9, label=f'floor {FLOOR:.2f}')],
           loc='upper left', bbox_to_anchor=(0.0, 1.0), ncol=3, fontsize=LEG, frameon=True, edgecolor='#A6A6A6', framealpha=1.0,
           handlelength=1.8, handletextpad=0.6, columnspacing=1.2, borderpad=0.4, borderaxespad=0.0)

# hard guarantees: the longest row label fits its margin; the longest verdict fits its column
fig.canvas.draw()
rnd = fig.canvas.get_renderer()
lw_ = max(t.get_window_extent(renderer=rnd).width for t in ax.get_yticklabels()) / fig.dpi
vt = [t for t in fig.texts if t.get_text() in {r['verdict'] for r in RUNS}]
vw_ = max(t.get_window_extent(renderer=rnd).width for t in vt) / fig.dpi
assert lw_ < L - 0.05, (lw_, L)
assert vw_ < W - x_ver, (vw_, W - x_ver)

require_matplotlib_panel_alignment(fig, axes=[ax], panel_ids=['a'], require_panel_labels=False,
                                   json_out=os.path.join(CF.QA, NAME + '.alignment.json'), tolerance_pt=1.5,
                                   gutter_tolerance_pt=1.5, strict=True)
save(fig, NAME)
print('label width %.2f of %.2f in | verdict width %.2f of %.2f in' % (lw_, L, vw_, W - x_ver))
