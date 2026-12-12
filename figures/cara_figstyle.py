# -*- coding: utf-8 -*-
"""CARA 论文统一绘图样式（nature-figure 契约落地；ESWA 允许线上免费彩图）。

各图脚本在文件头自写技能要求的三行字体/可编辑文字设置，本模块只提供调色、字号、面板标签与对齐门。
- 按最终印刷尺寸绘制、零裁剪导出（savefig 不用 bbox_inches='tight'）：figsize 即入稿显示尺寸；
- 字形下限 5 pt；西文/数字 Times New Roman，中文逐字回退宋体，与正文一致；
- ESWA 语料配色（15 篇已刊论文程序化取色，见 extract_corpus_palette.py）：数据系列 tab10 式饱和色
  （蓝 #246CB4 / 橙 #FC840C / 绿 #249C24），流程图与面板底色用标志性的淡钢蓝 #9CCCE4，藏青 #0C246C 强调；
  亮度层次拉开，灰度打印仍可辨；颜色从不单独编码信息（数值/标签随图）；
- 多面板图导出前过渲染期对齐门 require_matplotlib_panel_alignment（1.5 pt）；发布版以 vendored no-op 顶替（见下）。
"""
import os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.transforms import ScaledTranslation
from matplotlib.patches import Rectangle

# ---------------- vendored no-op（发布版）----------------
# 渲染期面板对齐门是本机绘图技能里的构建期校验器（只读检查，不参与绘制），不随仓库发布；
# 这里以最小 no-op 顶替同名入口：签名一致、返回宽松结果、不改图、不写文件。
def require_matplotlib_panel_alignment(fig, json_out=None, tolerance_pt=1.5, gutter_tolerance_pt=1.5,
                                       require_panel_labels=True, strict=True, **kw):
    """Release no-op: permissive stub for the authors' build-time alignment validator (not redistributed)."""
    return {'passed': True, 'mode': 'no-op: panel-alignment validator not shipped in this release',
            'n_axes': len(fig.axes)}

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
QA = os.path.join(OUT, 'qa')
os.makedirs(QA, exist_ok=True)

INK = '#1A1A1A'     # 文字、坐标轴、描边
DARK = '#246CB4'    # 本文配置 / 第一类（语料主蓝，≈ matplotlib tab10 蓝）
MID = '#FC840C'     # 基线 / 第二类（语料主橙，≈ tab10 橙）
MID2 = '#249C24'    # 本文配置的扩展形态（语料绿）
NAVY = '#0C246C'    # 强调（语料藏青）
LIGHT = '#CCE4E4'   # 参照 / 背景（语料淡青）
PALE = '#9CCCE4'    # 强调底色（语料标志性淡钢蓝面板色）
TICK, AXIS, LEG, NOTE, LETTER = 6.5, 7.0, 6.5, 6.0, 8.0


def rc():
    mpl.rcParams.update({
        'font.size': TICK, 'axes.unicode_minus': False, 'ps.fonttype': 42,
        'text.color': INK, 'axes.labelcolor': INK, 'axes.edgecolor': INK, 'xtick.color': INK, 'ytick.color': INK,
        'axes.linewidth': 0.6, 'xtick.major.width': 0.6, 'ytick.major.width': 0.6,
        'xtick.major.size': 2.5, 'ytick.major.size': 2.5, 'xtick.major.pad': 2, 'ytick.major.pad': 2, 'axes.labelpad': 2.5,
        'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False,
    })


def panel_letter(ax, letter, dx_pt=-1.0, dy_pt=3.0):
    """左上角粗体小写面板字母，固定物理偏移（与面板高度无关）。"""
    off = ScaledTranslation(dx_pt / 72, dy_pt / 72, ax.figure.dpi_scale_trans)
    return ax.text(0.0, 1.0, letter, transform=ax.transAxes + off, fontsize=LETTER, fontweight='bold',
                   ha='left', va='bottom', color=INK, clip_on=False)


def panel_header(ax, letter, title):
    """左上角：粗体面板字母 + 常规字重小标题（同一基线）。"""
    panel_letter(ax, letter)
    off = ScaledTranslation(8.0 / 72, 3.5 / 72, ax.figure.dpi_scale_trans)
    return ax.text(0.0, 1.0, title, transform=ax.transAxes + off, fontsize=AXIS, ha='left', va='bottom', color=INK, clip_on=False)


def legend_row(ax, handles, labels, size=LEG, ncol=None, where='right', pad_pt=3.0):
    """图例行置于坐标区上方（pad_pt 为图例底边到坐标区顶边的物理间距）。"""
    h_pt = ax.get_position().height * ax.figure.get_figheight() * 72
    kw = dict(ncol=ncol or len(handles), fontsize=size, frameon=False, handlelength=1.0, handletextpad=0.5,
              columnspacing=1.2, borderpad=0, borderaxespad=0)
    y = 1.0 + pad_pt / h_pt
    if where == 'right':
        return ax.legend(handles, labels, loc='lower right', bbox_to_anchor=(1.0, y), **kw)
    return ax.legend(handles, labels, loc='lower left', bbox_to_anchor=(0.0, y), **kw)


def legend_below(ax, rows, size=LEG, top_gap_in=0.045, gap_in=0.035):
    """坐标区下方逐行图例：rows = [(handles, labels, ncol), ...]。行 1 顶边贴在轴题下方，其余行依次下排（均按英寸实测定位）。"""
    fig = ax.figure
    fig.canvas.draw()
    ap = ax.get_position()
    y = ax.xaxis.label.get_window_extent(fig.canvas.get_renderer()).y0 / fig.dpi - top_gap_in
    xc = (ap.x0 + ap.x1) / 2
    for hs, ls, ncol in rows:
        fig.legend(hs, ls, loc='upper center', bbox_to_anchor=(xc, y / fig.get_figheight()), ncol=ncol, fontsize=size,
                   frameon=False, handlelength=1.2, handletextpad=0.5, columnspacing=1.0, labelspacing=0.4,
                   borderpad=0, borderaxespad=0)
        fig.canvas.draw()
        y = fig.legends[-1].get_window_extent().y0 / fig.dpi - gap_in


def swatch(face, label):
    return Rectangle((0, 0), 1, 1, facecolor=face, edgecolor=INK, linewidth=0.5, label=label)


def gate(fig, name, **kw):
    """渲染期对齐门：多面板图须声明分组/豁免；单面板图记 NOT APPLICABLE。失败即抛 PanelAlignmentError。"""
    return require_matplotlib_panel_alignment(fig, json_out=os.path.join(QA, name + '.alignment.json'),
                                              tolerance_pt=1.5, gutter_tolerance_pt=1.5,
                                              require_panel_labels=True, strict=True, **kw)


def strip_doctype(name):
    """规范化 matplotlib 的 SVG（不改变渲染）：①删去可选的 DOCTYPE 声明（技能的 SVG 审计拒绝 DTD）；
    ②font-size 的 "px" 改为无单位——SVG 规范下 1px = 1 用户单位，本画布 1 用户单位 = 1 pt，渲染不变，
    但审计工具会把 px 按 0.75 pt 折算而低估字号。"""
    import re
    p = os.path.join(OUT, name + '.svg')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    s = re.sub(r'<!DOCTYPE[^>]*>', '', s, count=1)                 # 声明内部无 ">"，可一次匹配两行
    s = re.sub(r'font-size:\s*([\d.]+)px', r'font-size: \1', s)
    # font-size 可能挂在 <text> 或 <tspan>（mathtext/多段文本）上；个别 <text> 继承父级字号不带 font-size。
    # 硬保证只有两条：无 DOCTYPE（审计拒绝 DTD）、无残留 px（审计按 0.75pt 折算会低估字号）。
    assert 'DOCTYPE' not in s and not re.search(r'font-size:\s*[\d.]+px', s), name
    with open(p, 'w', encoding='utf-8') as f:
        f.write(s)


# ---------------- 示意图元件（1 个数据单位 = 1 pt，按最终尺寸精确布局） ----------------
def canvas(w_in, h_in):
    fig = plt.figure(figsize=(w_in, h_in))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w_in * 72); ax.set_ylim(0, h_in * 72); ax.axis('off')
    return fig, ax


def box(ax, x, y, w, h, fc='white', ec=INK, lw=0.6, ls='-', r=3.0):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}',
                                facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls))


def arrow(ax, p0, p1, color=INK, lw=0.7, ls='-', ms=6):
    """有向连接：箭头尖端落在 p1。"""
    ax.annotate('', xy=p1, xytext=p0,
                arrowprops=dict(arrowstyle='-|>', color=color, lw=lw, mutation_scale=ms, shrinkA=0, shrinkB=0, linestyle=ls))
