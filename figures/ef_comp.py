# -*- coding: utf-8 -*-
"""Figure (baselines composed with the guideline layer, English): strict accuracy on the selection set (50 documents) of the
four 7B-8B annotators under each guideline layer, alone and composed with majority-vote (MV) and Dawid-Skene (DS) aggregation,
against the per-annotator final configuration of the same guideline; the last column is the MV-fused output on the
180-document replication pool. Blue sequential scale; the deployable configuration (gold demonstrations, MV-fused) is boxed.
Data: CIV_COMPOSITION.json (compute_composition.py)."""
# Release variant (2026-12-06): inputs are repository-relative; outputs go to figures/out/ next to this script.
import os, sys, json
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efig_common import *      # noqa: F401,F403

NAME = 'ef_comp'
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', 'CONCORD')
C = json.load(open(os.path.join(RES, 'CIV_COMPOSITION.json'), encoding='utf-8'))
H, P = C.get('heldout') or {}, C.get('pool') or {}
ROWS = [('No examples (D0)', 'proto'), ('Gold demonstrations (random draw)', 'rand_raw'), ('Hand-written examples', 'b6_raw'),
        ('Bootstrap-selected outputs', 'boot_raw'), ('Gold demonstrations (min-overlap)', 'zo_raw'),
        ('Gold demonstrations, seed 2', 'rand_s2'), ('Gold demonstrations, seed 3', 'rand_s3')]
COLS = ['Per\nannotator', '+ rule\n(final)', 'MV\nfused', 'DS\nfused', 'MV fused\n(pool)']
vals, labels = [], []
for lab, k in ROWS:
    r = H.get(k) or {}
    mv = r.get('mv') or {}
    if not mv:
        continue
    gl, fp, ds = r.get('guideline_layer') or {}, r.get('final_per_model') or {}, r.get('ds') or {}
    pm = ((P.get(k) or {}).get('mv') or {})
    vals.append([gl.get('strict', np.nan), fp.get('strict', np.nan), mv['strict'], ds.get('strict', np.nan), pm.get('strict', np.nan)])
    labels.append(lab)
A = np.array(vals, dtype=float)
nr, nc = A.shape
vmin = float(np.floor(np.nanmin(A) * 20) / 20)
cmap = LinearSegmentedColormap.from_list('eswa_blues', ['#F0F7FC', '#9CCCE4', '#4292C6', '#0C246C'])
norm = Normalize(vmin=vmin, vmax=1.0)

K = kfit(SUPP_W)                                   # 补充材料图：按终尺寸绘制（0.98\textwidth = 6.35 in）
W = 3.07 * K
L = 2.05                                    # 行名最长 33 字符（Arial 8 pt）
ROW = 0.235
HP = nr * ROW + 0.04
Hh = 0.62 + HP + 0.06
fig = plt.figure(figsize=(W, Hh))
ax = fig.add_axes([L / W, 0.06 / Hh, (W - L - 0.04) / W, HP / Hh])
ax.imshow(np.ma.masked_invalid(A), cmap=cmap, norm=norm, aspect='auto')
for i in range(nr):
    for j in range(nc):
        v = A[i, j]
        if np.isnan(v):
            ax.text(j, i, '—', ha='center', va='center', fontsize=NOTE, color=INK)
            continue
        t = ax.text(j, i, f'{v:.3f}', ha='center', va='center', fontsize=NOTE, color=('white' if norm(v) > 0.6 else INK))
# deployable configuration: gold demonstrations (random draw) × MV fused
ir = [k for _, k in ROWS if (H.get(k) or {}).get('mv')].index('rand_raw')
ax.add_patch(Rectangle((2 - 0.5, ir - 0.5), 1, 1, fill=False, edgecolor=MID, lw=1.6, zorder=5))
ax.set_xticks(range(nc)); ax.set_xticklabels(COLS, fontsize=TICK, linespacing=1.25)
ax.set_yticks(range(nr)); ax.set_yticklabels(labels, fontsize=TICK)
ax.tick_params(length=0, pad=2)
ax.set_xticks(np.arange(0.5, nc - 0.5, 1), minor=True); ax.set_yticks(np.arange(0.5, nr - 0.5, 1), minor=True)
ax.grid(which='minor', color='white', linewidth=1.0)
ax.tick_params(which='minor', length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.xaxis.tick_top(); ax.tick_params(axis='x', pad=2)
ax.plot([1.5, 1.5], [-0.5, nr - 0.5], color='white', lw=3.0, zorder=3)
ax.plot([3.5, 3.5], [-0.5, nr - 0.5], color='white', lw=3.0, zorder=3)
ax.text(0.5, -1.66, 'Guideline layer', fontsize=AXIS - 1, fontweight='bold', ha='center', va='bottom', color=INK, clip_on=False)
ax.text(2.5, -1.66, 'Aggregation added', fontsize=AXIS - 1, fontweight='bold', ha='center', va='bottom', color=INK, clip_on=False)
ax.text(4.0, -1.66, 'Replication pool', fontsize=AXIS - 1, fontweight='bold', ha='center', va='bottom', color=INK, clip_on=False)

require_matplotlib_panel_alignment(fig, axes=[ax], panel_ids=['a'], require_panel_labels=False,
                                   json_out=os.path.join(CF.QA, NAME + '.alignment.json'), tolerance_pt=1.5,
                                   gutter_tolerance_pt=1.5, strict=True)
save(fig, NAME)
