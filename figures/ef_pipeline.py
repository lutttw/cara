# -*- coding: utf-8 -*-
"""Figure 1 (method overview, English): CARA end to end — academic block diagram (redraw of 2026-12-08).

Style: the framework figures of accepted ESWA papers (ADLER, eswa.2026.131224 Fig. 1; NoisyLLM, eswa.2026.132572
Fig. 3): numbered stages with a light header strip, thin-outlined module boxes, serif text, thin orthogonal
connectors with labelled branches. This replaces the 2026-12-06 "navy block" restyle (CXR, eswa.2026.134237),
which read as a business infographic and whose connectors were hard to follow.
Content changes against the previous version, each checked against the article:
  * "30-50 synthetic documents" -> "synthetic reference batch" (the article fixes 50 references per audit unit);
  * "Mixed into one batch and released as usual" -> shuffled into one batch, indistinguishable to the annotators;
  * the certificate box names the fingerprinted objects of Algorithm 1 and is labelled first-party;
  * the rejection branch is shown (revision budget exhausted -> rejection, human spot checking).
Canvas 408 x 376 pt unchanged (0.98\\textwidth), so the page budget is unaffected.
Text stays editable (svg.fonttype none, pdf.fonttype 42)."""
import os, sys
import matplotlib as mpl
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efig_common import CF, canvas      # noqa: F401,F403

mpl.rcParams.update({'svg.fonttype': 'none', 'pdf.fonttype': 42})
mpl.rcParams['font.sans-serif'] = ['Times New Roman']     # schematic figures keep Times New Roman (data figures: Arial)

NAME = 'ef_pipeline'
W, Hpt = 408.0, 376.0                                             # 408 pt wide, placed at 0.98\textwidth; 1 unit = 1 pt
fig, ax = canvas(W / 72, Hpt / 72)
Y = lambda t: Hpt - t                       # t: top-down coordinate in pt

INK = '#1A1A1A'
LINE = '#404040'                            # outlines and connectors
BLUE = '#246CB4'                            # reference documents / extracted spans
ORANGE = '#C55A11'                          # gold span / the annotators' extra span
PEACH = '#FBE5D6'
PALEB = '#DEEBF7'                           # "this paper" reading
GREY = '#F2F2F2'
TINT = {1: '#E2EFDA', 2: '#DEEBF7', 3: '#FFF2CC', 4: '#FBE5D6'}   # stage header strips
S, SB, SH, SN, SL = 6.3, 6.8, 7.0, 6.15, 7.4  # body, box title, stage header, small note, line lead


def T(x, t, s, size=S, ha='center', va='center', color=INK, weight='normal'):
    ax.text(x, Y(t), s, fontsize=size, ha=ha, va=va, color=color, fontweight=weight, zorder=6)


def stage(x, t, w, h, n, label):
    """Numbered stage: light header strip inside a thin rounded outline."""
    ax.add_patch(Rectangle((x + 0.4, Y(t + 10.5)), w - 0.8, 10.5, facecolor=TINT[n], edgecolor='none', zorder=1))
    ax.add_patch(FancyBboxPatch((x, Y(t + h)), w, h, boxstyle='round,pad=0,rounding_size=2.5',
                                facecolor='none', edgecolor=LINE, linewidth=0.7, zorder=3))
    ax.add_patch(Circle((x + 9.5, Y(t + 5.3)), 3.7, facecolor='white', edgecolor=LINE, linewidth=0.6, zorder=4))
    T(x + 9.5, t + 5.4, str(n), 6.0, weight='bold')
    T(x + 17, t + 5.5, label, SH, ha='left', weight='bold')


def box(x, t, w, h, lines, fc='white', ec=LINE, lw=0.6, ls='-', lead=SL, size=S):
    """Thin-outlined module box; first line bold."""
    ax.add_patch(FancyBboxPatch((x, Y(t + h)), w, h, boxstyle='round,pad=0,rounding_size=2',
                                facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=2))
    n = len(lines)
    y0 = t + h / 2 - (n - 1) * lead / 2
    for i, ln in enumerate(lines):
        T(x + w / 2, y0 + i * lead, ln, size if i else size + 0.4, weight='bold' if i == 0 else 'normal')


def arrow(p0, p1, color=LINE, lw=0.7, ls='-', ms=6.0):
    ax.annotate('', xy=p1, xytext=p0, zorder=5,
                arrowprops=dict(arrowstyle='-|>', color=color, lw=lw, linestyle=ls, mutation_scale=ms, shrinkA=0, shrinkB=0))


def path(pts, **kw):
    """Orthogonal polyline; the head is drawn on the last segment only."""
    col, lw, ls = kw.get('color', LINE), kw.get('lw', 0.7), kw.get('ls', '-')
    for a, b in zip(pts[:-2], pts[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=col, lw=lw, ls=ls, solid_capstyle='butt', zorder=4)
    arrow(pts[-2], pts[-1], **kw)


def dot(x, t):
    ax.add_patch(Circle((x, Y(t)), 1.5, facecolor=LINE, edgecolor=LINE, zorder=6))


fig.text(2 / 72, 1 - 4.5 / Hpt, 'a', fontsize=10, fontweight='bold', ha='left', va='top', color=INK)

# ================= Step 1: construct references =================
stage(2, 13, 404, 46, 1, 'Construct references')
box(10, 25, 84, 17, ['Domain vocabulary', 'templates, random seed'])
arrow((94, Y(33.5)), (106, Y(33.5)))
box(106, 25, 118, 17, ['Template–slot generator'])
arrow((224, Y(33.5)), (236, Y(33.5)))
box(236, 25, 162, 17, ['Synthetic reference batch', 'gold fixed by construction'])
ax.add_patch(Rectangle((106, Y(54)), 292, 9, facecolor=GREY, edgecolor=LINE, linewidth=0.5, zorder=2))
T(252, 49.7, 'Validity anchor (step zero): judge models screen the gold; the data owner confirms it', SN)
arrow((56, Y(59)), (56, Y(67)))

# ================= Step 2: mix and annotate =================
stage(2, 67, 404, 37, 2, 'Mix and annotate')
for k, ref in enumerate([1, 0, 0, 1, 0, 1, 1, 0, 1, 0]):
    ax.add_patch(Rectangle((12 + 8.4 * k, Y(90)), 5.2, 4.4, facecolor=(BLUE if ref else 'white'), edgecolor=INK, linewidth=0.5, zorder=3))
T(12, 97.5, 'filled: reference documents; open: target documents', SN, ha='left')
arrow((106, Y(88)), (198, Y(88)))
box(202, 79, 196, 20, ['Annotating team completes the batch', 'annotators cannot tell references from targets'])
arrow((56, Y(104)), (56, Y(115)))

# ================= Step 3: the two readings =================
stage(2, 115, 404, 50, 3, 'Two readings')
box(10, 128, 190, 34, ['Agreement reading  (one acceptance practice)', 'pairwise F1, κ, majority agreement', 'reads every document',
                        'blind to errors shared by all'], lead=7.3)
box(208, 128, 190, 34, ['Reconciliation reading  (this paper)', 'counts of spurious items, boundary shifts, omissions',
                         'reads the reference documents only', 'locates each deviation by type and direction'], fc=PALEB, lead=7.3)
# the reconciliation readings are the acceptance evidence (the agreement reading has no arrow to the decision)
path([(303, Y(162)), (303, Y(172)), (96, Y(172)), (96, Y(200))])
T(382, 169.5, 're-annotate and', SN, ha='right')
T(382, 177, 'reconcile again', SN, ha='right')

# ================= Step 4: audit and decide =================
stage(2, 183, 404, 108, 4, 'Audit and decide')
cx, ct, hw, hh = 96, 219, 40, 19
ax.add_patch(Polygon([(cx - hw, Y(ct)), (cx, Y(ct - hh)), (cx + hw, Y(ct)), (cx, Y(ct + hh))], closed=True,
                      facecolor='white', edgecolor=LINE, linewidth=0.7, zorder=2))
T(cx, ct - 3.4, 'all acceptance', SN)
T(cx, ct + 3.8, 'conditions met?', SN)
arrow((cx + hw, Y(ct)), (150, Y(ct)))
T(143, ct - 4.2, 'yes', SN)
box(152, ct - 21, 202, 42, ['Issue first-party certificate',
                            'fingerprints of generator, guideline, references and annotators',
                            'readings before and after repair',
                            'entity level only; void on a failed real-gold calibration sample (v)'], lw=0.9, lead=7.6)
# "no": revise the named layer (three layers in one container, so the loop leaves the container, not one layer)
ax.plot([cx, cx], [Y(ct + hh), Y(254)], color=LINE, lw=0.7, zorder=4)
dot(cx, 254)
arrow((cx, Y(254)), (150, Y(254)))
T(123, 249.8, 'no: revise', SN)
ax.add_patch(FancyBboxPatch((150, Y(269.5)), 208, 28.5, boxstyle='round,pad=0,rounding_size=2',
                            facecolor='#FAFAFA', edgecolor=LINE, linewidth=0.6, zorder=2))
T(254, 246.4, 'Revise the named layer, then re-annotate the references', 6.3, weight='bold')
box(155, 251, 62, 16, ['Protocol layer', 'compact line format'], size=SN)
box(223, 251, 62, 16, ['Guideline layer', 'gold demonstrations'], size=SN)
box(291, 251, 62, 16, ['Validation layer', 'deterministic rules'], size=SN)
# budget exhausted: rejection
path([(cx, Y(254)), (cx, Y(280)), (150, Y(280))], ls=(0, (2.2, 1.8)))
T(123, 275.8, 'budget exhausted', SN)
box(150, 272.5, 208, 16, ['Rejection; the batch falls back to human spot checking'], size=SN)
# repair loop: container -> back to the readings
path([(358, Y(254)), (388, Y(254)), (388, Y(165))])

# ================= panel b: one sentence, one shared mistake =================
fig.text(2 / 72, 1 - 300 / Hpt, 'b', fontsize=10, fontweight='bold', ha='left', va='top', color=INK)
T(2, 312, 'Sentence: “The system shall provide capability A and monitor its operating status.”', 6.2, ha='left')
rows = [('Gold', 323), ('Annotator 1', 332.5), ('Annotator 2', 342), ('Annotator 3', 351.5), ('Annotator 4', 361)]
for i, (lab, t) in enumerate(rows):
    T(2, t, lab, 6.0, ha='left')
    ax.add_patch(FancyBboxPatch((48, Y(t + 4)), 44, 8, boxstyle='round,pad=0,rounding_size=1.5',
                                facecolor=(ORANGE if i == 0 else BLUE), edgecolor=(ORANGE if i == 0 else BLUE), linewidth=0.4, zorder=3))
    T(70, t, 'capability A', 6.1, color='white')
    if i:
        ax.add_patch(FancyBboxPatch((98, Y(t + 4)), 56, 8, boxstyle='round,pad=0,rounding_size=1.5',
                                    facecolor=PEACH, edgecolor=ORANGE, linewidth=0.7, zorder=3))
        T(126, t, 'status monitoring', 6.1)
ax.plot([176, 176], [Y(318), Y(366)], color='#BFBFBF', lw=0.5, zorder=1)
T(184, 323, 'Agreement reading', 6.8, ha='left', weight='bold')
T(184, 332, 'four identical outputs', SN, ha='left')
T(184, 341, 'pairwise F1 = 1.00: batch accepted', SN, ha='left')
T(184, 351.5, 'Reconciliation reading', 6.8, ha='left', weight='bold')
T(184, 360.5, '“status monitoring” is not in the gold', SN, ha='left')
T(184, 369.5, 'spurious in 4 of 4 annotations: batch flagged', SN, ha='left')

CF.gate(fig, NAME)
for ext in ('.pdf', '.png', '.svg', '.eps'):
    fig.savefig(os.path.join(CF.OUT, NAME + ext), dpi=600)
CF.strip_doctype(NAME)
print(NAME, 'exported', [round(float(v), 3) for v in fig.get_size_inches()])
