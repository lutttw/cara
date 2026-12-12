# -*- coding: utf-8 -*-
"""ESWA 英文版图件的公共设置。
2026-12-06 以前：沿用中文版样式（Times New Roman、灰度学术风），输出到独立目录 eswa_figures/。
坐标比例 K：中文版按双栏 3.07 in 排版，英文稿几何尺寸放大 K 倍而字号不变。
2026-12-06 样式改版（作者令：图表风格学已录论文）：对标 15 篇已录 ESWA 论文的数据图（逐图目检 + eswa_read/_style_digested.txt）。
共性：无衬线字体；刻度约 8 pt、轴题 9 pt（接近正文字号）；饱和的 tab10 蓝橙绿配深色描边；完整边框 + 浅灰网格；
带边框图例；粗体面板字母 + 粗体小标题；数值直接标在数据上。数据图按终尺寸绘制（K 按入稿宽度取值：kfit），不再靠 LaTeX 放大字号。
示意图（ef_pipeline）沿用 Times New Roman——已录论文示意图的常见用法（CXR-LLM-annotation 图 1、2）。"""
import os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib as mpl
import matplotlib.pyplot as plt

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SRC not in sys.path:
    sys.path.insert(0, SRC)
import cara_figstyle as CF                       # noqa: E402
from cara_figstyle import (INK, DARK, MID, MID2, NAVY, LIGHT, PALE, TICK, AXIS, LEG, NOTE, LETTER,   # noqa: E401,F401
                           panel_letter, panel_header, legend_row, swatch, box as _box, arrow as _arrow,
                           require_matplotlib_panel_alignment, ScaledTranslation)

CF.OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
CF.QA = os.path.join(CF.OUT, 'qa')
os.makedirs(CF.QA, exist_ok=True)
K = 1.5                                          # 旧版几何放大倍数（3.07 in → 4.60 in）；数据图改用 kfit()

mpl.rcParams.update({'font.size': TICK, 'font.family': ['sans-serif'], 'font.sans-serif': ['Times New Roman'],
                     'mathtext.fontset': 'stix', 'svg.fonttype': 'none', 'pdf.fonttype': 42,   # PDF 文字保持可编辑，字体以 Type 42 嵌入
                     'axes.unicode_minus': True})
CF.rc()

# ================= 2026-12-06 样式改版：已录 ESWA 论文数据图的外观 =================
TICK, AXIS, LEG, NOTE, LETTER = 8.0, 9.0, 8.0, 8.0, 10.0
SANS = ['Arial', 'Helvetica', 'DejaVu Sans']
GRID = '#D9D9D9'                                 # 浅灰网格
AXEDGE = '#404040'                               # 完整边框
SANS_RC = {'font.family': ['sans-serif'], 'font.sans-serif': SANS,
           'mathtext.fontset': 'custom', 'mathtext.rm': 'Arial', 'mathtext.it': 'Arial:italic', 'mathtext.bf': 'Arial:bold'}
mpl.rcParams.update(SANS_RC)
mpl.rcParams.update({
    'axes.linewidth': 0.8, 'xtick.major.width': 0.8, 'ytick.major.width': 0.8, 'xtick.major.size': 3.0, 'ytick.major.size': 3.0,
    'xtick.major.pad': 3, 'ytick.major.pad': 3, 'axes.labelpad': 3.0,
    'legend.frameon': True, 'legend.framealpha': 1.0, 'legend.edgecolor': '#A6A6A6', 'legend.fancybox': False,
    'legend.borderpad': 0.4, 'legend.handlelength': 1.6, 'legend.handletextpad': 0.6, 'legend.labelspacing': 0.35,
    'svg.fonttype': 'none', 'pdf.fonttype': 42,
})

# 入稿宽度（in）：正文 \textwidth = 494.5 pt = 6.868 in；\columnwidth = 238.25 pt = 3.309 in
FULL = 0.98 * 6.868                              # 跨栏图 0.98\textwidth = 6.73 in
WIDE = 0.84 * 6.868                              # 现象图 + 热图上下叠排 0.84\textwidth = 5.77 in
COL = 238.25 / 72                                # 单栏图 = 3.31 in
SUPP_W = 0.98 * 6.48                             # 补充材料图 0.98\textwidth（cas-sc 版心 466.6 pt）= 6.35 in


def kfit(width_in):
    """几何放大倍数：使 3.07*K 的画布正好等于入稿宽度（数据图按终尺寸绘制）。"""
    return width_in / 3.07


def frame(ax, grid='y', ls='-', lw=0.6):
    """已录论文数据图的常见外观：完整边框 + 浅灰网格（画在刻度处、位于数据之下）。grid: 'x' / 'y' / 'both' / None。"""
    for sp in ax.spines.values():
        sp.set_visible(True); sp.set_color(AXEDGE); sp.set_linewidth(0.8)
    ax.tick_params(which='major', length=2.5, width=0.7, color=AXEDGE)
    if grid:
        ax.set_axisbelow(True)
        ax.grid(True, axis=grid, color=GRID, lw=lw, ls=ls)
    else:
        ax.grid(False)
    return ax


def panel_title(ax, letter, title=None, dy_pt=3.0, size=None, color=INK):
    """粗体面板字母（对齐门的识别对象）+ 同一基线上的粗体小标题（已录论文 CXR、Entropy-DatasetEval、NoiseLLM 的面板标法）。"""
    size = size or AXIS - 1.0
    fig = ax.figure
    t = ax.text(0.0, 1.0, letter, transform=ax.transAxes + ScaledTranslation(0.0, dy_pt / 72, fig.dpi_scale_trans),
                fontsize=LETTER, fontweight='bold', ha='left', va='bottom', color=INK, clip_on=False)
    if title:
        fig.canvas.draw()
        w = t.get_window_extent(fig.canvas.get_renderer()).width / fig.dpi
        ax.text(0.0, 1.0, title, transform=ax.transAxes + ScaledTranslation(w + 5.0 / 72, 0.0, fig.dpi_scale_trans) +
                ScaledTranslation(0.0, dy_pt / 72, fig.dpi_scale_trans),
                fontsize=size, fontweight='bold', ha='left', va='bottom', color=color, clip_on=False)
    return t


def legend(ax, **kw):
    """带浅灰边框的图例（已录论文的默认图例外观）；未指定 frameon 时带边框。"""
    kw.setdefault('fontsize', LEG)
    kw.setdefault('frameon', True)
    kw.setdefault('edgecolor', '#A6A6A6')
    kw.setdefault('framealpha', 1.0)
    return ax.legend(**kw)


def panel_letter(ax, letter, dx_pt=-1.0, dy_pt=3.0):
    """粗体面板字母（10 pt）；覆盖 cara_figstyle 的旧版（8 pt），供仍按旧写法调用它的脚本使用。"""
    fig = ax.figure
    return ax.text(0.0, 1.0, letter, transform=ax.transAxes + ScaledTranslation(dx_pt / 72, dy_pt / 72, fig.dpi_scale_trans),
                   fontsize=LETTER, fontweight='bold', ha='left', va='bottom', color=INK, clip_on=False)


def panel_header(ax, letter, title):
    """粗体面板字母 + 粗体小标题（= panel_title）。"""
    return panel_title(ax, letter, title)


def legend_row(ax, handles, labels, size=LEG, ncol=None, where='right', pad_pt=3.0):
    """坐标区上方的带边框图例行（覆盖 cara_figstyle 的无框旧版）。"""
    h_pt = ax.get_position().height * ax.figure.get_figheight() * 72
    kw = dict(ncol=ncol or len(handles), fontsize=size, frameon=True, edgecolor='#A6A6A6', framealpha=1.0, handlelength=1.2,
              handletextpad=0.6, columnspacing=1.2, borderpad=0.35, borderaxespad=0)
    y = 1.0 + pad_pt / h_pt
    if where == 'right':
        return ax.legend(handles, labels, loc='lower right', bbox_to_anchor=(1.0, y), **kw)
    return ax.legend(handles, labels, loc='lower left', bbox_to_anchor=(0.0, y), **kw)


def canvas(w_in, h_in):
    """1 个数据单位 = 1 pt 的空白画布（示意图用）。"""
    fig = plt.figure(figsize=(w_in, h_in))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w_in * 72); ax.set_ylim(0, h_in * 72); ax.axis('off')
    return fig, ax


def box(ax, x, y, w, h, **kw):
    _box(ax, x, y, w, h, **dict(kw, r=kw.get('r', 3.0) * K))


def arrow(ax, p0, p1, **kw):
    _arrow(ax, p0, p1, **dict(kw, lw=kw.get('lw', 0.7) * 0.9, ms=kw.get('ms', 6) * 0.9))


def save(fig, name, exts=('.pdf', '.png', '.svg', '.eps')):
    """零裁剪导出：PDF（入稿，矢量）+ PNG 600 dpi（预览）+ SVG/EPS（投稿源图）。"""
    import cara_figstyle
    for ext in exts:
        fig.savefig(os.path.join(CF.OUT, name + ext), dpi=600)
    if '.svg' in exts:
        cara_figstyle.strip_doctype(name)
    print(name, 'exported', [round(v, 3) for v in fig.get_size_inches()])
    plt.close(fig)
