# -*- coding: utf-8 -*-
"""Figure (operating characteristic and two randomisations, English).
a  Operating characteristic of the acceptance floor (condition ii): P(floor met) as a function of the true reference accuracy of a
   configuration, for reference batches of 20 and 50 documents (2,000 resamples of mixed hand-written / gold-demonstration outputs).
b  Reference-batch size: mean strict accuracy of the demonstration layer when the two demonstrations are drawn from reference batches of
   10, 20, 30 and 50 documents re-drawn from the replication pool (200 draws each); whiskers = standard error, triangles = worst draw.
c  Demonstration draw: strict accuracy of the final per-annotator configuration (with 95% interval) and of the majority-vote-fused
   output under three random draws of the two demonstration documents.
Data: CIV_OC.json, POOL_BASELINES.json, CIV_SEEDS.json, FINAL_CIV.json, CIV_COMPOSITION.json."""
# Release variant (2026-12-06): inputs are repository-relative; outputs go to figures/out/ next to this script.
import os, sys, json
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efig_common import *      # noqa: F401,F403

NAME = 'ef_oc'
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', 'CONCORD')
J = lambda p: json.load(open(os.path.join(RES, p), encoding='utf-8'))
OC, E6, SD, R, CO = J('CIV_OC.json'), J('POOL_BASELINES.json')['E6_ref_batch_size'], J('CIV_SEEDS.json'), J('FINAL_CIV.json')['repair'], J('CIV_COMPOSITION.json')

K = kfit(SUPP_W)                                   # 补充材料图：按终尺寸绘制（0.98\textwidth = 6.35 in）
W = 3.07 * K
L, GUT, Rm = 0.64, 0.62, 0.06
pw = (W - L - 2 * GUT - Rm) / 3
HP = 1.75
Hh = 0.30 + HP + 0.46
fig = plt.figure(figsize=(W, Hh))
axes = [fig.add_axes([(L + i * (pw + GUT)) / W, 0.46 / Hh, pw / W, HP / Hh]) for i in range(3)]
axa, axb, axc = axes


def clean(ax):
    frame(ax, grid=None)
    ax.tick_params(axis='both', length=2.5, pad=3, labelsize=TICK)


# ---- a: operating characteristic ----
T = sorted(OC['curves'].keys(), key=float)
tx = [float(t) for t in T]
for n, mk, col, lab in (('n=20', 'o', MID, '20 references'), ('n=50', 'o', DARK, '50 references')):
    y = [OC['curves'][t][n]['P_ii'] for t in T]
    axa.plot(tx, y, '-', color=col, lw=1.8, zorder=3)
    axa.plot(tx, y, mk, ms=4.6, mfc=col, mec=INK, mew=0.6, zorder=4, label=lab)
axa.axvline(0.85, color=INK, lw=0.9, ls=(0, (3, 2)), zorder=2)
axa.text(0.8475, 1.03, 'floor', fontsize=NOTE, ha='right', va='top', color=INK)
axa.set_xlim(0.825, 0.905); axa.set_ylim(0, 1.05)
axa.set_xticks([0.83, 0.85, 0.87, 0.89]); axa.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
axa.set_xlabel('True reference accuracy', fontsize=AXIS, labelpad=2)
axa.set_ylabel('P(accuracy floor met)', fontsize=AXIS, labelpad=2)
clean(axa)
axa.legend(loc='lower right', fontsize=LEG, frameon=True, edgecolor='#A6A6A6', framealpha=1.0, handletextpad=0.6, labelspacing=0.3, borderpad=0.35, borderaxespad=0.4, handlelength=1.4)
panel_header(axa, 'a', 'Operating characteristic')

# ---- b: reference-batch size ----
sizes = ['10', '20', '30', '50']
xs = np.arange(len(sizes))
mean = np.array([E6[s]['mean'] for s in sizes]); se = np.array([E6[s]['se'] for s in sizes]); mn = np.array([E6[s]['min'] for s in sizes])
axb.errorbar(xs, mean, yerr=se, fmt='o-', ms=6.0, mec=INK, mew=0.6, lw=1.8, color=DARK, capsize=2.5, elinewidth=1.0, zorder=4, label='mean ± s.e.')
axb.plot(xs, mn, '^', ms=6.0, mfc=MID, mec=INK, mew=0.6, zorder=4, label='worst of 200 draws')
axb.plot(xs, mn, '-', color=MID, lw=1.6, zorder=3)
axb.set_xticks(xs); axb.set_xticklabels(sizes)
axb.set_xlim(-0.4, len(sizes) - 0.6); axb.set_ylim(0.90, 0.995)
axb.set_yticks([0.90, 0.92, 0.94, 0.96, 0.98])
axb.set_xlabel('Documents in the reference batch', fontsize=AXIS, labelpad=2)
axb.set_ylabel('Strict set-F1', fontsize=AXIS, labelpad=2)
clean(axb)
axb.legend(loc='lower right', fontsize=LEG, frameon=True, edgecolor='#A6A6A6', framealpha=1.0, handletextpad=0.6, labelspacing=0.3, borderpad=0.35, borderaxespad=0.4, handlelength=1.4)
panel_header(axb, 'b', 'Reference-batch size')

# ---- c: demonstration draw ----
seeds = ['20261129', '20261130', '20261131']
ci = {seeds[0]: R['rand_rules']['ci'], seeds[1]: SD['ci_s2'], seeds[2]: SD['ci_s3']}
fused = {seeds[0]: CO['heldout']['rand_raw']['mv'], seeds[1]: CO['heldout']['rand_s2']['mv'], seeds[2]: CO['heldout']['rand_s3']['mv']}
xs = np.arange(len(seeds))
for x, s in zip(xs, seeds):
    axc.plot([x - 0.12, x - 0.12], [ci[s]['lo'], ci[s]['hi']], color=DARK, lw=2.2, zorder=3)
    axc.plot(x - 0.12, SD['seeds'][s], 'o', ms=6.0, mfc=DARK, mec=INK, mew=0.6, zorder=4, label='Per annotator' if x == 0 else None)
    axc.plot([x + 0.12, x + 0.12], [fused[s]['lo'], fused[s]['hi']], color=MID, lw=2.2, zorder=3)
    axc.plot(x + 0.12, fused[s]['strict'], 'o', ms=6.0, mfc=MID, mec=INK, mew=0.6, zorder=4, label='Fused (majority vote)' if x == 0 else None)
axc.set_xticks(xs); axc.set_xticklabels(['seed 1\n(original)', 'seed 2', 'seed 3'], fontsize=TICK, linespacing=1.2)
axc.set_xlim(-0.5, len(seeds) - 0.5); axc.set_ylim(0.93, 1.0)
axc.set_yticks([0.93, 0.95, 0.97, 0.99, 1.0])
axc.yaxis.set_major_formatter(mpl.ticker.FormatStrFormatter('%.2f'))
axc.set_xlabel('Seed of the draw', fontsize=AXIS, labelpad=2)
axc.set_ylabel('Strict set-F1', fontsize=AXIS, labelpad=2)
clean(axc)
axc.legend(loc='lower right', fontsize=LEG, frameon=True, edgecolor='#A6A6A6', framealpha=1.0, handletextpad=0.6, labelspacing=0.3, borderpad=0.35, borderaxespad=0.4, handlelength=1.4)
panel_header(axc, 'c', 'Demonstration draw')

require_matplotlib_panel_alignment(fig, axes=axes, panel_ids=['a', 'b', 'c'], row_groups=[['a', 'b', 'c']], column_groups=[],
                                   json_out=os.path.join(CF.QA, NAME + '.alignment.json'), tolerance_pt=1.5,
                                   gutter_tolerance_pt=1.5, require_panel_labels=True, strict=True)
save(fig, NAME)
