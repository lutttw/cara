# -*- coding: utf-8 -*-
"""Figure (transfer to real texts; full-width, two panels, English).
Two panels: the real-text transfer batches of the article.
a  SciERC batch: strict F1 of each annotator-guideline pair on the 20 synthetic references (x) and on the 40 real abstracts (y).
b  HacRED batch: the same on 20 synthetic references and 40 real documents. Dashed lines: the 0.85 floor on each axis.
Data: SCIERC_TRANSFER.json, HACRED_TRANSFER.json.
Style: as ef_transfer_wide.py (efig_common; accepted ESWA papers). Drawn at the final printed width (0.98\\textwidth)."""
# Release variant (2026-12-06): inputs are repository-relative; outputs go to figures/out/ next to this script.
import os, sys, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efig_common import *      # noqa: F401,F403
from matplotlib.lines import Line2D

NAME = 'ef_transfer2'
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', 'CONCORD')
J = lambda p: json.load(open(os.path.join(RES, p), encoding='utf-8'))
S, H = J('SCIERC_TRANSFER.json'), J('HACRED_TRANSFER.json')
MODELS = [('qwen2.5-7b', 'Qwen2.5-7B', 'o'), ('qwen3-8b', 'Qwen3-8B', 's'), ('llama3.1-8b', 'Llama-3.1-8B', '^'), ('falcon3-7b', 'Falcon3-7B', 'D')]
GREY = '#7F7F7F'
COL = {'d0': GREY, 'b0': GREY, 'b6': MID, 'rand': DARK}
MS, MEW = 6.0, 0.6                                # marker size and dark edge (accepted-paper look)

W = 6.80                                         # 正文 \textwidth = 494.5 pt = 6.87 in；按终尺寸绘制
L, Rm, TOP, BOT, HP = 0.62, 0.22, 0.50, 0.40, 1.80      # TOP = 共用图例行 + 面板小标题
g = 0.80                                         # 两面板间距
pw = (W - L - g - Rm) / 2
assert abs(L + 2 * pw + g + Rm - W) < 1e-9
Hh = TOP + HP + BOT
fig = plt.figure(figsize=(W, Hh))
mk = lambda x0: fig.add_axes([x0 / W, BOT / Hh, pw / W, HP / Hh])
axa, axb = mk(L), mk(L + pw + g)


def val(v):
    return v['f1'] if isinstance(v, dict) else v


def scatter(ax, arms, refk, realk, letter, title):
    for g_, ao in arms.items():
        for m, _, mk_ in MODELS:
            ax.plot(val(ao[m][refk]), val(ao[m][realk]), mk_, ms=MS, mfc=COL[g_], mec=INK, mew=MEW, zorder=4)
    ax.axvline(0.85, color=INK, lw=0.9, ls=(0, (4, 2)), zorder=2)
    ax.axhline(0.85, color=INK, lw=0.9, ls=(0, (4, 2)), zorder=2)
    ax.text(0.838, 0.98, 'floor 0.85', fontsize=NOTE, ha='right', va='top', color=INK)   # 竖线左侧、横线上方，不出框
    ax.set_xlim(0.4, 1.0); ax.set_ylim(0.0, 1.0)
    ax.set_xticks([0.4, 0.6, 0.8, 1.0]); ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.xaxis.set_major_formatter(mpl.ticker.FormatStrFormatter('%.1f'))
    ax.yaxis.set_major_formatter(mpl.ticker.FormatStrFormatter('%.1f'))
    ax.set_xlabel('F1 on references', fontsize=AXIS, labelpad=2)
    ax.set_ylabel('F1 on real documents', fontsize=AXIS, labelpad=2)
    frame(ax, grid=None)
    panel_title(ax, letter, title)


scatter(axa, S['arms'], 'ref_strict', 'real_strict', 'a', 'SciERC batch')
scatter(axb, H['arms'], 'ref', 'real', 'b', 'HacRED batch')
# one shared legend row above the panels, outside the frames (the arrangement of FedHNR, Fig. 7): marker shape = annotator, colour = guideline
LKW = dict(fontsize=LEG, frameon=True, edgecolor='#A6A6A6', framealpha=1.0, handlelength=1.0, handletextpad=0.7,
           columnspacing=1.4, borderpad=0.45, borderaxespad=0.0)
fig.legend(handles=[Line2D([], [], marker=mk, ls='', mfc='white', mec=INK, mew=MEW, ms=MS, label=lab) for _, lab, mk in MODELS],
           loc='upper left', bbox_to_anchor=(0.0, 1.0), ncol=4, **LKW)
fig.legend(handles=[Line2D([], [], marker='o', ls='', mfc=COL['b0'], mec=INK, mew=MEW, ms=MS, label='Definitions'),
                    Line2D([], [], marker='o', ls='', mfc=COL['b6'], mec=INK, mew=MEW, ms=MS, label='Hand-written'),
                    Line2D([], [], marker='o', ls='', mfc=COL['rand'], mec=INK, mew=MEW, ms=MS, label='Gold demos')],
           loc='upper right', bbox_to_anchor=(1.0, 1.0), ncol=3, **LKW)

require_matplotlib_panel_alignment(fig, axes=[axa, axb], panel_ids=['a', 'b'], row_groups=[['a', 'b']], column_groups=[],
                                   json_out=os.path.join(CF.QA, NAME + '.alignment.json'), tolerance_pt=1.5,
                                   gutter_tolerance_pt=1.5, require_panel_labels=True, strict=True)
save(fig, NAME)
