"""
plot_style.py: 统一作图样式. 复制到项目 src/plot/style.py, 所有作图脚本复用.
用法举例:
    from src.plot.style import set_style, fig_size, save_fig, method_styles
    set_style("neurips")
    fig, ax = plt.subplots(figsize=fig_size("neurips", "single", aspect=0.6))
    sty = method_styles(["Ours", "GAT", "GCN"], ours="Ours")  # 基线按强弱降序; Ours 为红
    for m, y in results.items(): ax.plot(x, y, label=m, **sty[m])
    save_fig(fig, "results/figures/rq1_main.pdf")
注: VENUES中尺寸为常见模板取值, 使用前须对照目标会议当年官方LaTeX模板核对.
"""
from pathlib import Path
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# 会议版面参数(inch / pt). single: 单栏宽; double: 跨双栏宽; 单栏排版会议两者相同.
VENUES = {
    "neurips": {"single": 5.50, "double": 5.50, "body_pt": 10},
    "iclr":    {"single": 5.50, "double": 5.50, "body_pt": 10},
    "icml":    {"single": 3.25, "double": 6.75, "body_pt": 10},
    "aaai":    {"single": 3.30, "double": 7.00, "body_pt": 10},
    "cvpr":    {"single": 3.25, "double": 6.875, "body_pt": 10},
    "acl":     {"single": 3.03, "double": 6.30, "body_pt": 11},
    "kdd":     {"single": 3.33, "double": 7.00, "body_pt": 9},
}

# 默认配色: 清透克制的顶会风格. 数据图与模型机制图共用; 改色只改此处.
# 角色 -> 颜色. 文字一律纯黑; 红只用于本文方法与关键异常变化.
COLORS = {
    "ours":    "#B83A3A",  # 砖红: 本文方法, 关键异常变化
    "second":  "#2E5B88",  # 深钢青: 稳定态, 次级对比 (如最强基线)
    "base":    "#8C8C8C",  # 中性灰: 基线, 无变化参考, 默认线条/边框
    "bg":      "#FAF6F6",  # 极浅暖粉灰: 模块背景, 坐标区底色
    "white":   "#FFFFFF",  # 纯白: 画布, 容器底
    "box_red": "#F2DEDE",  # 粉白: 红色路径标签底, 强调区间底色
    "box_blue": "#DCE6F1", # 淡灰蓝: 蓝色路径标签底
    "box_yellow": "#FFF8E7",  # 浅暖黄: training-only 框底
    "edge_yellow": "#C9A227", # training-only 虚线框描边 (浅暖黄在白底上需描边才可见)
    "text":    "#000000",
}
# 基线颜色: 不含红 (红留给本文方法). 前两色为主色, 后四色为低饱和扩展色;
# 已做色觉缺陷模拟 (CAM02-UCS), 任意两色在红绿/蓝黄色弱下 ΔE ≥ 9, 与砖红 ΔE ≥ 16.
PALETTE = [
    "#2E5B88",  # 深钢青: 最强基线
    "#8C8C8C",  # 中性灰: 经典基线
    "#DDCC77",  # 沙黄
    "#6FA8DC",  # 天蓝
    "#7A6AA8",  # 灰紫
    "#2F7A72",  # 深青
]
MAX_COLORED = len(PALETTE)  # 基线数超过此值时, 切换为 "突出" 模式 (见 method_styles)
OURS_MARKER = "^"
MARKERS = ["s", "o", "D", "v", "P", "X", "<", ">", "h", "p", "*", "d"]  # 基线标记, 按顺序分配
LINESTYLES = ["-", "--", "-.", ":"]  # 突出模式下灰色基线循环使用
CMAP_DIV = LinearSegmentedColormap.from_list("div_blue_red", ["#2E5B88", "#FFFFFF", "#B83A3A"])  # 有正负号的矩阵/差值
CMAP_SEQ = LinearSegmentedColormap.from_list("seq_red", ["#FFFFFF", "#F2DEDE", "#B83A3A"])  # 非负强度 (注意力, 计数)
for _cm in (CMAP_DIV, CMAP_SEQ):
    if _cm.name not in mpl.colormaps:
        mpl.colormaps.register(_cm)
CMAP = CMAP_SEQ.name  # 默认连续色图


def method_styles(methods: list[str], ours: str) -> dict[str, dict]:
    """为各方法分配颜色/标记/线型 (用于折线图, 散点图; 柱状图配色暂不规定).
    规则:
        - 本文方法: 砖红, 三角标记, 加粗, 置于最上层.
        - 基线 ≤ MAX_COLORED(6) 个: 按 PALETTE 顺序上色, 标记各不相同.
        - 基线 > 6 个 (突出模式): 仅最强基线用钢青, 其余全为灰, 以标记与线型区分.
    Args:
        methods: 方法名列表 (含本文方法); 基线按强弱降序传入, 第一个基线视为最强基线.
        ours: 本文方法名.
    Returns:
        {方法名: {"color", "marker", "linestyle", "linewidth", "zorder"}}, 可直接 **展开传给 ax.plot.
    """
    baselines = [m for m in methods if m != ours]
    highlight = len(baselines) > MAX_COLORED
    styles = {ours: dict(color=COLORS["ours"], marker=OURS_MARKER, linestyle="-", linewidth=1.6, zorder=3)}
    for i, m in enumerate(baselines):
        if highlight:
            color = PALETTE[0] if i == 0 else COLORS["base"]
            ls = "-" if i == 0 else LINESTYLES[(i - 1) % len(LINESTYLES)]
        else:
            color, ls = PALETTE[i], "-"
        styles[m] = dict(color=color, marker=MARKERS[i % len(MARKERS)], linestyle=ls, linewidth=1.0, zorder=2)
    return styles


def set_style(venue: str, font_pt: float | None = None) -> None:
    """全局设置 matplotlib 样式: 暖粉灰底白网格 + 会议字号 + 嵌入字体 + 默认配色 (COLORS/PALETTE).
    Args:
        venue: 目标会议键名, 见VENUES (大小写不敏感).
        font_pt: 图中字号; None 时取正文字号减 1pt.
    Returns:
        None (修改全局 rcParams).
    """
    spec = VENUES[venue.lower()]
    size = font_pt or spec["body_pt"] - 1  # 图中文字略小于正文
    plt.style.use("ggplot")  # 白网格骨架; 颜色由下方 rcParams 覆盖
    mpl.rcParams.update({
        # 字体: 与论文正文一致的衬线体; TrueType 嵌入, 满足投稿系统要求
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Nimbus Roman", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        # 字号
        "font.size": size,
        "axes.titlesize": size,
        "axes.labelsize": size,
        "xtick.labelsize": size - 1,
        "ytick.labelsize": size - 1,
        "legend.fontsize": size - 1,
        # 配色与线条
        "axes.prop_cycle": mpl.cycler(color=PALETTE),
        "image.cmap": CMAP,
        "lines.linewidth": 1.2,
        "lines.markersize": 4,
        # 细线, 低饱和: 暖粉灰坐标区 + 白网格, 无边框; 文字纯黑
        "figure.facecolor": COLORS["white"],
        "axes.facecolor": COLORS["bg"],
        "grid.color": COLORS["white"],
        "grid.linewidth": 0.6,
        "axes.edgecolor": "none",
        "axes.labelcolor": COLORS["text"],
        "text.color": COLORS["text"],
        "xtick.color": COLORS["text"],
        "ytick.color": COLORS["text"],
        "legend.frameon": False,
        # 输出
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
    })


def fig_size(venue: str, width: str = "single", aspect: float = 0.62) -> tuple[float, float]:
    """计算符合会议栏宽的图片尺寸.
    Args:
        venue: 目标会议键名.
        width: "single"(单栏) 或 "double"(跨双栏); 也可传 "0.5" 等表示单栏宽的比例.
        aspect: 高/宽比, 默认约黄金比例.
    Returns:
        (宽, 高), 单位 inch, 直接用于 plt.subplots(figsize=...).
    """
    spec = VENUES[venue.lower()]
    w = spec[width] if width in spec else spec["single"] * float(width)  # 支持比例宽度(子图并排)
    return w, w * aspect


def save_fig(fig: plt.Figure, path: str | Path) -> Path:
    """保存为矢量PDF并关闭图像.
    Args:
        fig: matplotlib Figure.
        path: 输出路径, 后缀强制为 .pdf; 父目录不存在则创建.
    Returns:
        实际保存路径.
    """
    path = Path(path).with_suffix(".pdf")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)  # 批量作图时释放内存
    return path
