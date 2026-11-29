"""
pptx_primitives.py: 模型机制图的 python-pptx 图元库. 复制到项目 `src/plot/pptx_primitives.py`, 各机制图脚本复用.
坐标单位: inch; 字号: pt; 颜色: "#RRGGBB".
用法举例:
    from src.plot.style import COLORS
    from src.plot.pptx_primitives import new_canvas, box, text, arrow, cube, export_pdf, check_overlap
    prs, sl = new_canvas(6.875, 3.0)
    box(sl, 0.1, 0.1, 2.0, 0.15, fill=COLORS["box_red"], line=None)  # 主干标签条
    cube(sl, 0.3, 0.5, 0.15, 0.6, 0.3); arrow(sl, 0.7, 0.8, 1.2, 0.8)
    text(sl, 0.2, 1.4, 1.5, 0.15, "$q\\times N_{\\nu}$", size=6)
    prs.save("results/slides/fig.pptx"); export_pdf("results/slides/fig.pptx")
依赖: python-pptx>=1.0; 导出需 LibreOffice (`soffice`); 渲染检查需 poppler (`pdftoppm`, `pdffonts`).
"""
import re
import subprocess
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

FONT = "Times New Roman"  # LibreOffice 下若未安装, 会被替换为 Liberation Serif; 用 pdffonts 核对
GRAY = "#8C8C8C"  # 中性灰 (= style.COLORS["base"]): 默认线条/边框, 沿用的标准模块; 语义色取自 style.COLORS

# $...$ 内可用的 LaTeX 宏 -> Unicode. 需要新符号时在此追加.
MACROS = {
    r"\times": "×", r"\cdot": "·", r"\cdots": "⋯", r"\vdots": "⋮", r"\in": "∈", r"\to": "→",
    r"\mathcal{L}": "ℒ", r"\mathcal{G}": "𝒢", r"\mathcal{V}": "𝒱", r"\mathcal{E}": "ℰ",
    r"\alpha": "α", r"\beta": "β", r"\gamma": "γ", r"\lambda": "λ", r"\mu": "μ", r"\nu": "ν",
    r"\tau": "τ", r"\sigma": "σ", r"\theta": "θ", r"\phi": "φ", r"\psi": "ψ", r"\omega": "ω",
}
UPRIGHT = {"ℒ", "𝒢", "𝒱", "ℰ"}  # 花体本身已区分, 不再斜体
# 记号: _{..} | ^{..} | _x | ^x | 字母串 | 其他字符串
TOKEN = re.compile(r"_\{([^}]*)\}|\^\{([^}]*)\}|_(\w)|\^(\w)|([^\W\d_]+)|([^_^]+?(?=[^\W\d_]|[_^]|$))")


def rgb(hex_color: str) -> RGBColor:
    """"#RRGGBB" -> RGBColor."""
    return RGBColor.from_string(hex_color.lstrip("#"))


def tint(hex_color: str, t: float) -> str:
    """向白色混合, 生成某颜色的浅色变体 (立方体各面, 额外的标签底).
    Args:
        hex_color: "#RRGGBB".
        t: 混白比例, 0 为原色, 1 为白; 标签底常用 0.85.
    Returns:
        "#RRGGBB".
    """
    c = [int(hex_color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(v + (255 - v) * t):02X}" for v in c)


def new_canvas(width: float, height: float):
    """新建单页空白画布, 页面尺寸即图尺寸 (导出 PDF 后页宽 = 栏宽).
    Args:
        width, height: 画布宽高 (inch).
    Returns:
        (Presentation, Slide).
    """
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(width), Inches(height)
    return prs, prs.slides.add_slide(prs.slide_layouts[6])  # 6 = 空白版式


def flat(shape) -> None:
    """去除主题继承的阴影: spPr 内写空 <a:effectLst/>, 并把 p:style 的 effectRef 置 0.
    两步都需要, 否则 LibreOffice 导出时可能出现重影.
    Args:
        shape: 任意 python-pptx 形状.
    """
    shape.shadow.inherit = False  # 写入空 effectLst
    ref = shape._element.find(".//" + qn("a:effectRef"))
    if ref is not None:
        ref.set("idx", "0")


def _stroke(line, color: str | None, lw: float, dash: bool) -> None:
    """设置线条颜色/线宽/虚线; color=None 表示无边框."""
    if color is None:
        line.fill.background()
        return
    line.color.rgb, line.width = rgb(color), Pt(lw)
    if dash:
        line.dash_style = MSO_LINE_DASH_STYLE.DASH


def box(slide, x, y, w, h, fill=None, line=GRAY, lw=0.5, dash=False, rounded=False, radius=0.08):
    """矩形/圆角矩形 (模块框, 分支标签底框, training-only 虚线框).
    Args:
        x, y, w, h: 左上角与宽高 (inch).
        fill: 填充色; None 为透明.
        line, lw, dash: 边框色 (None 无边框), 线宽 pt, 是否虚线.
        rounded, radius: 是否圆角及圆角比例 (0-0.5).
    Returns:
        形状对象.
    """
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
    else:
        s.fill.background()
    _stroke(s.line, line, lw, dash)
    if rounded:
        s.adjustments[0] = radius
    flat(s)
    return s


def poly(slide, pts, fill, line="#555555", lw=0.4, closed=True):
    """任意多边形/折线 (立方体面, FC 梯形, 波形折线).
    Args:
        pts: [(x, y), ...] (inch), 至少两点.
        fill: 填充色; None 透明 (折线用).
        closed: 是否闭合.
    Returns:
        形状对象.
    """
    fb = slide.shapes.build_freeform(Inches(pts[0][0]), Inches(pts[0][1]), scale=1.0)
    fb.add_line_segments([(Inches(px), Inches(py)) for px, py in pts[1:]], close=closed)
    s = fb.convert_to_shape()
    if fill:
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
    else:
        s.fill.background()
    _stroke(s.line, line, lw, False)
    flat(s)
    return s


def cube(slide, x, y, w, h, d, color=GRAY, line="#555555"):
    """伪 3D 网络层块: 正面 + 顶面 + 右侧面, 深度方向 45° 向右上.
    Args:
        x, y, w, h: 正面左上角与宽高 (inch). 高常编码空间尺寸, 宽/深编码通道数.
        d: 深度 (inch), 投影偏移为 d/2.
        color: 基色 (沿用模块用 GRAY, 本文模块用 COLORS["ours"]); 三个面由 tint 得到明暗.
    Returns:
        (front, top, side) 三个形状.
    """
    front, top, side = tint(color, 0.75), tint(color, 0.88), tint(color, 0.6)
    o = d * 0.5
    t = poly(slide, [(x, y), (x + o, y - o), (x + w + o, y - o), (x + w, y)], top, line)
    sd = poly(slide, [(x + w, y), (x + w + o, y - o), (x + w + o, y + h - o), (x + w, y + h)], side, line)
    f = poly(slide, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], front, line)
    return f, t, sd


def trapezoid(slide, x, yc, w, h_in, h_out, color=GRAY, line="#555555"):
    """FC 层梯形: 左边高 h_in, 右边高 h_out (降维时 h_out<h_in), 以中线 yc 对齐.
    Returns:
        形状对象.
    """
    return poly(slide, [(x, yc - h_in / 2), (x + w, yc - h_out / 2), (x + w, yc + h_out / 2), (x, yc + h_in / 2)],
                tint(color, 0.75), line)


def arrow(slide, x0, y0, x1, y1, color=GRAY, lw=0.75, dash=False, head="triangle"):
    """直线箭头, 终点 (x1, y1) 带箭头. python-pptx 无箭头 API, 直接写 <a:tailEnd>.
    折线绕行: 多段 arrow, 仅最后一段带箭头 (head=None).
    Args:
        head: "triangle" / "stealth" / "arrow" / None.
    Returns:
        连接线对象.
    """
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x0), Inches(y0), Inches(x1), Inches(y1))
    _stroke(c.line, color, lw, dash)
    if head:
        tail = etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd"))
        tail.set("type", head)
        tail.set("w", "sm")
        tail.set("len", "sm")
    flat(c)
    return c


def tex2uni(tex: str) -> str:
    """LaTeX 宏 -> Unicode, 并去掉宏后 LaTeX 会忽略的空格."""
    for k in sorted(MACROS, key=len, reverse=True):  # 长宏优先, 防止 \cdot 截断 \cdots
        tex = re.sub(re.escape(k) + r"(?![A-Za-z])\s*", MACROS[k], tex)
    return tex


def _run(p, s, size, color, italic=False, baseline=0):
    """向段落追加一个 run; baseline 为上下标偏移 (千分比, 负为下标)."""
    r = p.add_run()
    r.text = s
    f = r.font
    f.size, f.name, f.italic = Pt(size), FONT, italic
    f.color.rgb = rgb(color)
    if baseline:
        r._r.get_or_add_rPr().set("baseline", str(baseline))


def _math(p, tex, size, color):
    """简单数学排版: 单字母斜体, 多字母正体, _{} 下标, ^{} 上标."""
    for sub, sup, sub1, sup1, word, other in TOKEN.findall(tex2uni(tex)):
        script, base = (sub or sub1, -25000) if (sub or sub1) else (sup or sup1, 30000)
        if script:
            _run(p, script, size, color, italic=len(script) == 1 and script.isalpha(), baseline=base)
        elif word:
            _run(p, word, size, color, italic=len(word) == 1 and word not in UPRIGHT)
        else:
            _run(p, other, size, color)


def text(slide, x, y, w, h, s, size=6.0, align="center", color="#000000", bold=False):
    """固定尺寸文本框 (关闭自动撑大, 零内边距, 垂直居中). 支持行内 `$...$` 数学, `\n` 换行.
    Args:
        x, y, w, h: 文本框位置与尺寸 (inch); 需大于文字实际占位, 用 check_overlap 复核.
        s: 文本.
        size: 字号 pt.
        align: "left" / "center" / "right".
    Returns:
        文本框对象.
    """
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.auto_size, tf.word_wrap = MSO_AUTO_SIZE.NONE, False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for li, line in enumerate(s.split("\n")):
        p = tf.paragraphs[0] if li == 0 else tf.add_paragraph()
        p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}[align]
        for i, part in enumerate(line.split("$")):
            if i % 2:
                _math(p, part, size, color)
            elif part:
                _run(p, part, size, color)
        for r in p.runs:
            r.font.bold = bold
    return tb


def heatmap(slide, x, y, w, h, mat, cmap):
    """矩阵/热图: 每格一个原生矩形, 无边框, 保持矢量可编辑. 大矩阵先平均降采样到 ~24x24.
    Args:
        mat: 2D 数组, 值已归一化到 [0, 1].
        cmap: 函数 v -> "#RRGGBB" (如由 matplotlib 发散色标转换).
    """
    n, m = len(mat), len(mat[0])
    cw, ch = w / m, h / n
    for i in range(n):
        for j in range(m):
            box(slide, x + j * cw, y + i * ch, cw, ch, fill=cmap(mat[i][j]), line=None)
    box(slide, x, y, w, h, line="#555555", lw=0.4)  # 外框


def check_overlap(pptx_path, pad=0.0):
    """粗查文本框之间/文本框与非文本形状边框的重叠 (基于声明尺寸, 不含真实字宽).
    只做初筛, 最终以 400 dpi 渲染目检为准.
    Args:
        pptx_path: pptx 路径.
        pad: 容差 (inch), 正值更严格.
    Returns:
        [(名称a, 名称b), ...] 疑似重叠对.
    """
    shapes = list(Presentation(pptx_path).slides[0].shapes)
    to_in = lambda v: Emu(v).inches
    rect = lambda s: (to_in(s.left) - pad, to_in(s.top) - pad, to_in(s.left + s.width) + pad, to_in(s.top + s.height) + pad)
    hit = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
    is_text = lambda s: s.has_text_frame and s.text_frame.text.strip()
    inside = lambda a, b: b[0] <= a[0] and b[1] <= a[1] and a[2] <= b[2] and a[3] <= b[3]  # a 完全在 b 内
    texts = [s for s in shapes if is_text(s)]
    others = [s for s in shapes if not is_text(s)]
    out = []
    for i, a in enumerate(texts):
        ra = rect(a)
        out += [(a.name, b.name) for b in texts[i + 1:] if hit(ra, rect(b))]  # 文字压文字
        # 文字跨越形状的边 (部分重叠而非完全包含) -> 疑似压线/压框
        out += [(a.name, b.name) for b in others if hit(ra, rect(b)) and not inside(ra, rect(b))]
    return out


def export_pdf(pptx_path) -> Path:
    """LibreOffice headless 导出同名 PDF (页面尺寸 = 画布尺寸).
    Returns:
        PDF 路径.
    """
    pptx_path = Path(pptx_path)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(pptx_path.parent), str(pptx_path)],
                   check=True, capture_output=True)
    return pptx_path.with_suffix(".pdf")


def render(pdf_path, dpi=220, crop=None) -> Path:
    """渲染 PNG 供目检. crop=(x, y, w, h) inch 时只渲染该区域 (配合 dpi=400 分区放大).
    Returns:
        PNG 路径.
    """
    pdf_path = Path(pdf_path)
    stem = pdf_path.with_name(f"{pdf_path.stem}_{dpi}" + ("_crop" if crop else ""))
    cmd = ["pdftoppm", "-r", str(dpi), "-png", "-singlefile"]
    if crop:
        cmd += ["-x", str(int(crop[0] * dpi)), "-y", str(int(crop[1] * dpi)),
                "-W", str(int(crop[2] * dpi)), "-H", str(int(crop[3] * dpi))]
    subprocess.run(cmd + [str(pdf_path), str(stem)], check=True)
    return stem.with_suffix(".png")


def fonts_embedded(pdf_path) -> str:
    """返回 `pdffonts` 输出; 核对 emb 列全为 yes, 且无意外的替代字体."""
    return subprocess.run(["pdffonts", str(pdf_path)], check=True, capture_output=True, text=True).stdout
