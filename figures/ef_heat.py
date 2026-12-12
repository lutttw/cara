# -*- coding: utf-8 -*-
"""Figure (detection comparison, English): one heat map on the CONCORD selection set, unrevised outputs.
Columns 1-5  by detector: precision, recall, F1, recall of shared errors and of idiosyncratic errors (operating point as named in the row);
columns 6-9  recall of wrong items stratified by how many annotators extracted them (1-4 votes): vote-based detectors have no
information in the 3-4 vote strata, reconciliation reads every stratum by construction.
Blocks: reconciliation on the references (oracle) | two detectors given constructive gold | label-free detectors. Rows sorted by F1.
Blue sequential scale: light = 0, dark = 1; values printed in the cells; dash = stratum recall not computed for that detector.
Data: CIV_DET_MATRIX.json (compute_civ_det_matrix.py) + CIV_DETECT_EXTRA.json (per-vote stratum recall), superseded on the strict-match
wrongness rule by ef_heat_matrix_strict.json and ef_heat_strata_strict.json (R8-010), plus ef_heat_matrix_strict_extra.json (ef_heat_extra.py).
Style: 2026-12-06 restyle after the accepted ESWA papers (efig_common). Drawn at the final printed width (0.84\\textwidth = 5.77 in)."""
# Release variant (2026-12-06): inputs are repository-relative; outputs go to figures/out/ next to this script.
import os, sys, json
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efig_common import *      # noqa: F401,F403

NAME = 'ef_heat'
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', 'CONCORD')
M = json.load(open(os.path.join(RES, 'CIV_DET_MATRIX.json'), encoding='utf-8'))
# 2026-12-05 (R8-030): detector matrix recomputed on the strict-match wrongness rule (an extracted occurrence is wrong iff it is not a gold
# item of its document); the override supersedes the legacy CIV_DET_MATRIX.json readings (alignment labels, 195 shared occurrences of which 14 are
# artefacts). Operating points unchanged. Legacy result file left unchanged.
_OVM = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ef_heat_matrix_strict.json')
if os.path.exists(_OVM):
    _mm = json.load(open(_OVM, encoding='utf-8'))['matrix']
    M = {k: dict(M[k], **{kk: _mm[k][kk] for kk in ('P', 'R', 'F1', 'shared', 'idio')}) for k in _mm}
DX = json.load(open(os.path.join(RES, 'CIV_DETECT_EXTRA.json'), encoding='utf-8'))
SR = DX.get('stratum_recall', {})
# 2026-12-05 (R8-010): wrong-item denominators corrected to the strict-match rule (666/143/43/13); the override file
# supersedes the legacy stratum_recall cells (legacy result file left unchanged).
_OV = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ef_heat_strata_strict.json')
if os.path.exists(_OV):
    SR = json.load(open(_OV, encoding='utf-8'))['stratum_recall']
# 2026-12-06 (table-to-figure): four detectors of the former main-text detection table (now in the supplement) join the heat map:
# confident learning under a precision floor, the GLM-4.6 judge with the gold demonstrations, the gold-supervised classifier (not
# label-free, dagger) and verbalised confidence. No per-vote stratum recall is computed for them (dash cells, as for SC and the DeepSeek judge).
_OVX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ef_heat_matrix_strict_extra.json')
assert os.path.exists(_OVX), _OVX
_mx = json.load(open(_OVX, encoding='utf-8'))['matrix']
M = {k: dict(M.get(k, {}), **v) for k, v in list(M.items()) + list(_mx.items())}

rows = [('Reconciliation (ours)', 'RECON', None),
        ('Gold-supervised classifier †', 'GL', None),
        ('GLM-4.6 judge, gold demos', 'P19J', None),
        ('Dawid–Skene posterior', 'DS', 'DS'),
        ('GLAD posterior', 'GLAD', 'GLAD'),
        ('Confident learning', 'CL', 'CL'),
        ('Majority-vote posterior', 'MV', 'MV'),
        ('Confident learning, floor 0.6', 'CLF', None),
        ('LLM judge (DeepSeek)', 'JUDGE', 'JUDGE'),
        ('Self-consistency disagreement', 'SC', 'SC'),
        ('Verbalised confidence', 'VC', None)]
data = []
for label, key, srck in rows:
    if key == 'RECON':
        m = dict(P=1.0, R=1.0, F1=1.0, shared=1.0, idio=1.0)
        strat = {1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0}
    else:
        v = M[key]
        m = dict(P=v['P'], R=v['R'], F1=v['F1'], shared=v['shared'], idio=v['idio'])
        strat = {int(kk): float(vv) for kk, vv in SR[srck].items()} if (srck and srck in SR) else {}
    data.append((label, key, m, strat))
data.sort(key=lambda r: -(r[2]['F1']))
A = np.array([[m['P'], m['R'], m['F1'], m['shared'], m['idio'], st.get(1, np.nan), st.get(2, np.nan), st.get(3, np.nan), st.get(4, np.nan)]
              for _, _, m, st in data])
cmap = LinearSegmentedColormap.from_list('eswa_blues', ['#F0F7FC', '#9CCCE4', '#4292C6', '#0C246C'])

W = WIDE                                      # 0.84\textwidth：终尺寸
L = 1.85                                      # widest row label: "Self-consistency disagreement"
ROW = 0.225
TOPH = 0.60                                   # two-line column headers + bold group titles
CBH = 0.30                                    # colour bar band
nr, nc = A.shape
assert (nr, nc) == (11, 9), A.shape
HP = nr * ROW + 0.04
H = TOPH + HP + CBH
fig = plt.figure(figsize=(W, H))
AW = W - L - 0.04
ax = fig.add_axes([L / W, CBH / H, AW / W, HP / H])
ax.imshow(A, cmap=cmap, vmin=0, vmax=1, aspect='auto')
for i in range(nr):
    for j in range(nc):
        v = A[i, j]
        if np.isnan(v):
            ax.text(j, i, '—', ha='center', va='center', fontsize=NOTE, color=INK)
            continue
        ax.text(j, i, f'{v:.2f}', ha='center', va='center', fontsize=NOTE, color=('white' if v > 0.55 else INK))
ax.set_xticks(range(nc))
ax.set_xticklabels(['Precision', 'Recall', 'F1', 'Shared\nrecall', 'Idio.\nrecall', '1 vote', '2 votes', '3 votes', '4 votes'],
                   fontsize=TICK, linespacing=1.2)
ax.set_yticks(range(nr)); ax.set_yticklabels([r[0] for r in data], fontsize=TICK)
ax.tick_params(length=0, pad=4)
ax.set_xticks(np.arange(0.5, nc - 0.5, 1), minor=True); ax.set_yticks(np.arange(0.5, nr - 0.5, 1), minor=True)
ax.grid(which='minor', color='white', linewidth=1.4)
ax.tick_params(which='minor', length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.xaxis.tick_top()
# group divider + group titles
ax.plot([4.5, 4.5], [-0.5, nr - 0.5], color='white', lw=3.0, zorder=3)
ax.text(2.0, -1.80, 'By detector', fontsize=AXIS, fontweight='bold', ha='center', va='bottom', color=INK, clip_on=False)
ax.text(6.5, -1.80, 'Recall by votes for the item', fontsize=AXIS, fontweight='bold', ha='center', va='bottom', color=INK, clip_on=False)
# block dividers: reconciliation on the references (oracle) | detectors given constructive gold | label-free detectors
keys = [r[1] for r in data]
assert keys[:3] == ['RECON', 'GL', 'P19J'], keys
for k in ('RECON', 'P19J'):
    y = keys.index(k) + 0.5
    ax.plot([-0.5, nc - 0.5], [y, y], color='white', lw=2.6, zorder=3, solid_capstyle='butt')
    ax.plot([-0.5, nc - 0.5], [y, y], color=INK, lw=0.8, zorder=4, solid_capstyle='butt')
# colour bar (scale of the printed values)
cax = fig.add_axes([L / W, 0.17 / H, AW / W, 0.09 / H])
cb = fig.colorbar(ax.images[0], cax=cax, orientation='horizontal')
cb.set_ticks([0, 0.5, 1.0]); cb.set_ticklabels(['0', '0.5', '1'], fontsize=NOTE - 0.5)
cb.ax.tick_params(length=2, width=0.6, pad=2, color=INK)
cb.outline.set_linewidth(0.6); cb.outline.set_edgecolor(INK)
fig.text((L - 0.06) / W, (0.17 + 0.045) / H, 'Rate', fontsize=NOTE, ha='right', va='center', color=INK)
# hard guarantees: every row label fits in the left margin; the two group titles do not touch each other
fig.canvas.draw()
r = fig.canvas.get_renderer()
inv = ax.transData.inverted()
lab_w = max(t.get_window_extent(renderer=r).width for t in ax.get_yticklabels()) / fig.dpi
assert lab_w < L - 0.04, (lab_w, L)
gt = [t for t in ax.texts if t.get_text() in ('By detector', 'Recall by votes for the item')]
b1, b2 = (t.get_window_extent(renderer=r) for t in gt)
assert b1.x1 + 6 * fig.dpi / 72 < b2.x0, ('group titles too close', b1.x1, b2.x0)

require_matplotlib_panel_alignment(fig, axes=[ax], panel_ids=['a'], require_panel_labels=False,
                                   json_out=os.path.join(CF.QA, NAME + '.alignment.json'), tolerance_pt=1.5,
                                   gutter_tolerance_pt=1.5, strict=True)
save(fig, NAME)
print('rows:', keys, '| label width %.2f in of %.2f' % (lab_w, L))
