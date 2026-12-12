# -*- coding: utf-8 -*-
"""Figure (repair comparison, English): per-document paired differences in strict accuracy on the selection set.
a  7B team: CARA minus each same-team baseline.
b  Strong model: CARA migrated to the strong model minus each baseline on the same annotator.
Dots are mean paired differences, bars are document-level bootstrap (1000 resamples) 95% intervals, the dashed line is zero.
Right-hand columns: totals of spurious items / boundary shifts / omissions of the baseline (S/B/O) and its annotation cost
(the number of annotation passes per document), so the figure carries what the former comparison table listed.
Data: FINAL_CIV.json + CIV_DS_PAIRED.json. Drawn at K * 3.07 in wide (uniform LaTeX scaling, like the other figures)."""
# Release variant (2026-12-06): inputs are repository-relative; outputs go to figures/out/ next to this script.
import os, sys, json
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efig_common import *      # noqa: F401,F403

NAME = 'ef_forest'
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', 'CONCORD')
R = json.load(open(os.path.join(RES, 'FINAL_CIV.json'), encoding='utf-8'))['repair']
PDS = json.load(open(os.path.join(RES, 'CIV_DS_PAIRED.json'), encoding='utf-8'))

A_ROWS = [('Unrevised', 'proto', '1×'), ('Judge filter', 'judge_filter', '1× + judge'), ('Self-consistency voting', 'sc', '3×'),
('Vote aggregation', 'mv', '4×'), ('Dawid–Skene aggregation', 'ds', '4×'),
          ('GLAD aggregation', 'glad', '4×'), ('Confident learning', 'cl', '4×'), ('CARA, hand-written examples', 'b6_rules', '1×'),
          ('CARA, min-overlap gold examples', 'zo_rules', '1×'), ('CARA, strong-model outputs as examples', 'boot_rules', '1× + sel.')]
B_ROWS = [('CARA, iterated specification', 'ds_opro', '1× + opt.'), ('Self-refine', 'ds_selfrefine', '2×'), ('Self-consistency voting', 'ds_sc4', '5×'),
          ('MoA adjudication', 'ds_adjudicate', '4× + agg.'), ('CARA, hand-written examples', 'ds_b6_rules', '1×'),
          ('CARA, bootstrap-selected ex.', 'ds_bootguid', '1× + sel.'), ('CARA, gold examples + rule', 'ds_rand_rules', '1×')]
# 2026-12-01 sign convention: panel a = final − arm for every row. proto's paired is relative to itself (proto − final), so it is negated.
FA = {k: R[k]['paired'] for _, k, _ in A_ROWS if k != 'proto'}
if 'proto' in R and R['rand_rules'].get('paired'):
    A_ROWS = [(n, k, c) for n, k, c in A_ROWS if k != 'proto'] + [('Unrevised', 'proto', '1×')]
    _p = R['rand_rules']['paired']; FA['proto'] = dict(mean=-_p['mean'], lo=-_p['hi'], hi=-_p['lo'])
A_ROWS = A_ROWS[-1:] + A_ROWS[:-1]
# panel b: CIV_DS_PAIRED = direct − variant (negative = variant better) → negated to variant − direct
PDSN = {k: dict(mean=-v['mean'], lo=-v['hi'], hi=-v['lo']) for k, v in PDS.items()}
A_ROWS = [(n, k, c) for n, k, c in A_ROWS if k in R and (k in FA)]
B_ROWS = [(n, k, c) for n, k, c in B_ROWS if k in PDS and k in R]
na, nb = len(A_ROWS), len(B_ROWS)

K = kfit(SUPP_W)                                   # 补充材料图：按终尺寸绘制（0.98\textwidth = 6.35 in）
W = 3.07 * K
ROW = 0.235
ha, hb = na * ROW + 0.30, nb * ROW + 0.30
gap = 0.46
H = 0.26 + ha + gap + hb + 0.10 + 0.36
fig = plt.figure(figsize=(W, H))
L, Rr = 2.48, W - 1.50                         # 行名最长 40 字符；右列“1× + sel.”
PW = Rr - L

axb = fig.add_axes([L / W, (0.10 + 0.36) / H, PW / W, hb / H])
axa = fig.add_axes([L / W, (0.10 + 0.36 + hb + gap) / H, PW / W, ha / H])


def clean(ax):
    frame(ax, grid=None)


hi = max([FA[k]['hi'] for _, k, _ in A_ROWS] + [PDSN[k]['hi'] for _, k, _ in B_ROWS])
lo = min([FA[k]['lo'] for _, k, _ in A_ROWS] + [PDSN[k]['lo'] for _, k, _ in B_ROWS])
XMAX = float(np.ceil(hi * 1.34 / 0.05) * 0.05)
XLO = min(-0.01, float(np.floor(lo * 1.15 / 0.05) * 0.05))
STEP = 0.1 if XMAX > 0.25 else 0.05


def off(ax, dx_in, dy_pt=0.0):
    """x = axes fraction + dx_in inches, y = axes fraction + dy_pt points."""
    return ax.transAxes + ScaledTranslation(dx_in, dy_pt / 72, fig.dpi_scale_trans)


def offy(ax, dx_in):
    """x = axes right edge + dx_in inches, y = data coordinate."""
    return ax.get_yaxis_transform() + ScaledTranslation(dx_in, 0.0, fig.dpi_scale_trans)


def draw(ax, rows, key, src=R):
    ys = np.arange(len(rows))[::-1]
    for y, (nm, k, cost) in zip(ys, rows):
        p = src[k]
        c = MID if src is PDSN else DARK
        ax.plot([p['lo'], p['hi']], [y, y], color=c, lw=1.6, zorder=3)
        ax.plot(p['mean'], y, 'o', ms=6.0, mfc=c, mec=INK, mew=0.6, zorder=4)
        ax.text(XMAX - 0.008, y, f'{p["mean"]:+.3f}', fontsize=NOTE, ha='right', va='center', color=INK)
        v = R[k]
        ax.text(1.0, y, f"{v['spur']:.0f}/{v['bd']:.0f}/{v['miss']:.0f}", fontsize=NOTE, ha='left', va='center', color=INK,
                transform=offy(ax, 0.08))
        ax.text(1.0, y, cost, fontsize=NOTE, ha='left', va='center', color=INK, transform=offy(ax, 0.72))
    ax.text(1.0, 1.0, 'S/B/O', fontsize=NOTE, fontweight='bold', ha='left', va='bottom', color=INK, transform=off(ax, 0.08, 3.5))
    ax.text(1.0, 1.0, 'Cost', fontsize=NOTE, fontweight='bold', ha='left', va='bottom', color=INK, transform=off(ax, 0.72, 3.5))
    ax.axvline(0, color=INK, lw=0.9, ls=(0, (3, 2)), zorder=1)
    ax.set_yticks(ys); ax.set_yticklabels([nm for nm, _, _ in rows], fontsize=TICK)
    ax.tick_params(axis='y', length=0, pad=4); ax.tick_params(axis='x', labelsize=TICK, pad=3, length=2.5)
    ax.set_ylim(-0.6, len(rows) - 0.4); ax.set_xlim(XLO, XMAX)
    ticks = [t if abs(t) > 1e-9 else 0.0 for t in np.arange(np.ceil(XLO * 10 + 1e-9) / 10, XMAX, STEP)]   # integral ticks; 0 not printed as -0.00
    ax.set_xticks(ticks)
    ax.xaxis.set_major_formatter(mpl.ticker.FormatStrFormatter('%.2f'))
    clean(ax)


draw(axa, A_ROWS, 'paired', src=FA)
draw(axb, B_ROWS, 'paired', src=PDSN)
axb.set_xlabel('Paired difference in Strict set-F1 (per document)', fontsize=AXIS, labelpad=2)
panel_header(axa, 'a', '7B team: CARA − baseline')
panel_header(axb, 'b', 'Strong model: CARA − baseline')

require_matplotlib_panel_alignment(fig, axes=[axa, axb], panel_ids=['a', 'b'], column_groups=[['a', 'b']],
                                   json_out=os.path.join(CF.QA, NAME + '.alignment.json'), tolerance_pt=1.5,
                                   gutter_tolerance_pt=1.5, require_panel_labels=True, strict=True)
save(fig, NAME)
