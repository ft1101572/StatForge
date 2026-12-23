"""StatForge — spc_plot_style2."""

import numpy as np
import warnings
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.lines as mlines
from scipy import stats

import spc_config as cfg
import spc_minitab_style as ms


# 风格 2 专有常量配置
STYLE2_WIDTH = 1122
STYLE2_HEIGHT = 841
STYLE2_DPI = 96

# 颜色定义
COLOR_BG_WHITE = "#FFFFFF"
COLOR_OUTER_BORDER = "#E0E0E0"
COLOR_TITLE = "#1A1A1A"
COLOR_LABEL = "#222222"
COLOR_VALUE = "#111111"
COLOR_HIST_BOX = "#9E9E9E"
COLOR_GRID = "#EAEAEA"
COLOR_RED_SPEC = "#931313"
COLOR_OVERALL_CURVE = "#931313"
COLOR_WITHIN_CURVE = "#000000"

# 直方图区域像素坐标 [left, top, right, bottom]
HIST_BOX = (290, 117, 914, 601)


def generate_report_style2(results, column_name="厚度",
                           output_basename=None, output_dpi=None,
                           hist_color=None, options=None):
    """
    生成风格 2（现代白底会议图风格）过程能力分析报告。
    输出 PNG、PDF、SVG 格式。
    """
    warnings.filterwarnings("ignore", category=UserWarning)
    ms.apply_global_font()

    dpi = output_dpi or STYLE2_DPI
    W = STYLE2_WIDTH
    H = STYLE2_HEIGHT
    basename = output_basename or "process_capability_report_style2"

    fig = plt.figure(figsize=(W / 96, H / 96), dpi=dpi)
    fig.patch.set_facecolor(COLOR_BG_WHITE)

    # Master Axes (0,0,1,1) 用于精确绘制文字、线段与卡片
    ax_m = fig.add_axes([0, 0, 1, 1], frameon=False)
    ax_m.set_xlim(0, 1)
    ax_m.set_ylim(0, 1)
    ax_m.axis("off")
    ax_m.set_zorder(1)

    # 坐标转换：像素 (px_x, px_y) -> Figure 坐标 (fx, fy)
    def px2fig(px_x, px_y):
        return px_x / float(W), 1.0 - (px_y / float(H))

    # 绘制外围极细浅灰边框
    rect_outer = plt.Rectangle(
        (0.001, 0.001), 0.998, 0.998,
        fill=False, edgecolor=COLOR_OUTER_BORDER, linewidth=0.8,
        transform=ax_m.transAxes, zorder=2
    )
    ax_m.add_patch(rect_outer)

    # 1. 顶部主标题（适度加大字号，会议与缩放更醒目）
    fx_title, fy_title = px2fig(W / 2.0, 48)
    ax_m.text(
        fx_title, fy_title, f"{column_name} 的过程能力报告",
        ha="center", va="center",
        fontsize=24, fontweight="bold",
        color=COLOR_TITLE, zorder=10,
    )

    # 2. 左侧：过程数据（无外框浮动排版，合理利用留白增大字号）
    _render_process_data_style2(ax_m, px2fig, results)

    # 3. 中间：直方图与正态曲线（内置网格线、LSL/USL 顶部红字标签）
    _render_histogram_style2(fig, ax_m, px2fig, results, hist_color=hist_color, options=options)

    # 4. 右侧：图例与能力指标（整体能力、潜在能力）
    _render_capability_style2(ax_m, px2fig, results)

    # 5. 左下方：性能表格（PPM）
    _render_performance_style2(ax_m, px2fig, results)

    # 保存文件
    saved_files = []
    for ext, name in [(".png", "PNG"), (".pdf", "PDF"), (".svg", "SVG")]:
        filepath = basename + ext
        try:
            fig.savefig(filepath, dpi=dpi, facecolor=COLOR_BG_WHITE)
            saved_files.append(filepath)
            print(f"[风格2 Output] {name} 已保存: {filepath}")
        except Exception as e:
            print(f"[风格2 Warning] {name} 保存失败: {e}")

    plt.close(fig)
    return saved_files


def _render_process_data_style2(ax, px2fig, results):
    """渲染风格 2 左侧过程数据（充分布局左侧留白，字号放大至 13.5pt）"""
    lsl    = results.get("lsl")
    target = results.get("target")
    usl    = results.get("usl")
    mean   = results.get("mean")
    n      = results.get("n")
    s_ov   = results.get("sigma_overall")
    s_wi   = results.get("sigma_within")

    # 区域标题：过程数据（居中于左侧数据列上方）
    cx_header = 145
    fx_h, fy_h = px2fig(cx_header, 142)
    ax.text(fx_h, fy_h, "过程数据", ha="center", va="center",
            fontsize=16, fontweight="bold", color=COLOR_LABEL, zorder=5)

    def _fmt_spec(v):
        if v is None:
            return "*"
        try:
            f = float(v)
            if np.isnan(f) or np.isinf(f):
                return "*"
            if f == int(f):
                return str(int(f))
            return f"{f:.4f}".rstrip("0").rstrip(".")
        except:
            return "*"

    items = [
        ("规格下限", _fmt_spec(lsl)),
        ("目标", _fmt_spec(target)),
        ("规格上限", _fmt_spec(usl)),
        ("样本均值", f"{mean:.5f}" if mean is not None else "*"),
        ("样本 N", f"{int(n)}" if n is not None else "*"),
        ("标准差（整体）", f"{s_ov:.6f}" if s_ov is not None else "*"),
        ("标准差（组内）", f"{s_wi:.7f}" if s_wi is not None else "*"),
    ]

    lbl_x = 22
    val_x = 268
    cur_y = 178
    y_step = 29

    for label, val in items:
        fx_l, fy = px2fig(lbl_x, cur_y)
        fx_v, _  = px2fig(val_x, cur_y)

        ax.text(fx_l, fy, label, ha="left", va="center",
                fontsize=13.5, color=COLOR_LABEL, zorder=5)
        ax.text(fx_v, fy, val, ha="right", va="center",
                fontsize=13.5, color=COLOR_VALUE, zorder=5)
        cur_y += y_step


def _render_histogram_style2(fig, ax_m, px2fig, results, hist_color=None, options=None):
    import plot_options as po
    options=options or {}
    """渲染风格 2 直方图面板（含浅灰网格、顶部红字 LSL/USL 标签、正态曲线）"""
    data     = results["data"]
    lsl      = results.get("lsl")
    usl      = results.get("usl")
    mean     = results.get("mean")
    s_ov     = results.get("sigma_overall")
    s_wi     = results.get("sigma_within")
    n        = results["n"]

    W = STYLE2_WIDTH
    H = STYLE2_HEIGHT
    x0, y0, x1, y1 = HIST_BOX

    # 嵌入直方图 Axes
    ax_rect = [x0 / float(W), (H - y1) / float(H), (x1 - x0) / float(W), (y1 - y0) / float(H)]
    ax = fig.add_axes(ax_rect)
    ax.set_facecolor(COLOR_BG_WHITE)
    ax.set_zorder(3)

    for spine in ax.spines.values():
        spine.set_color(COLOR_HIST_BOX)
        spine.set_linewidth(0.9)

    # 坐标范围与比例校准
    has_lsl = lsl is not None and not np.isnan(lsl)
    has_usl = usl is not None and not np.isnan(usl)

    if has_lsl and has_usl and usl > lsl:
        spec_span = usl - lsl
        unit_per_px = spec_span / 600.0
        x_min = lsl - 12.0 * unit_per_px
        x_max = usl + 12.0 * unit_per_px
    else:
        d_min = np.min(data)
        d_max = np.max(data)
        margin = max(s_ov * 1.5, (d_max - d_min) * 0.15)
        if has_lsl and not has_usl:
            x_min = min(lsl - margin * 0.5, d_min - margin)
            x_max = max(d_max + margin, lsl + margin * 3.0)
        elif has_usl and not has_lsl:
            x_min = min(d_min - margin, usl - margin * 3.0)
            x_max = max(usl + margin * 0.5, d_max + margin)
        else:
            x_min = d_min - margin
            x_max = d_max + margin

    # Keep all observations visible, including observations outside specifications.
    margin_data = max(float(np.ptp(data)) * 0.05, float(s_ov) * 0.15)
    x_min = min(x_min, float(np.min(data)) - margin_data)
    x_max = max(x_max, float(np.max(data)) + margin_data)
    x_min,x_max=po.capability_bounds(ax,options,x_min,x_max,data,lsl,usl)
    ax.set_xlim(x_min, x_max)

    # 组边界（bins）
    data_span = np.ptp(data)
    ideal_nbins = int(np.clip(np.ceil(np.sqrt(n)), 8, 18))
    raw_bw = data_span / ideal_nbins
    mag = 10 ** np.floor(np.log10(raw_bw))
    norm_bw = raw_bw / mag
    if norm_bw <= 1.5:   bw = 1.0 * mag
    elif norm_bw <= 3.5: bw = 2.0 * mag
    elif norm_bw <= 7.5: bw = 5.0 * mag
    else:                bw = 10.0 * mag

    start_edge = np.floor(np.min(data) / bw) * bw
    end_edge = np.ceil(np.max(data) / bw) * bw + bw
    bin_edges = start_edge + np.arange(max(2, int(round((end_edge-start_edge)/bw))+1)) * bw

    counts, edges = np.histogram(data, bins=bin_edges)
    centers = (edges[:-1] + edges[1:]) / 2.0
    actual_bw = edges[1] - edges[0]

    # 动态计算屏幕像素宽度与自适应防黑边
    axis_px_w = x1 - x0
    px_per_unit = axis_px_w / max(x_max - x_min, np.finfo(float).tiny)
    bar_px = actual_bw * px_per_unit

    # 最小物理像素宽度保护
    plot_bw = max(actual_bw, 2.5 / px_per_unit)

    face_col = hist_color or cfg.COLOR_HIST_FACE
    if bar_px >= 4.0:
        edge_col = "#515151"
        edge_lw = 0.8
    elif bar_px >= 2.2:
        edge_col = "#5C82AE"
        edge_lw = 0.4
    else:
        edge_col = face_col
        edge_lw = 0.0

    # 绘制直方图柱
    ax.bar(
        centers, counts, width=plot_bw,
        color=face_col,
        edgecolor=edge_col,
        linewidth=edge_lw,
        align="center",
        zorder=3,
    )

    # 曲线频数缩放：y = n * bw * PDF
    xc = np.linspace(x_min, x_max, 600)
    y_ov = n * actual_bw * stats.norm.pdf(xc, loc=mean, scale=s_ov)
    y_wi = n * actual_bw * stats.norm.pdf(xc, loc=mean, scale=s_wi)

    # 整体正态曲线（深红实线）
    ax.plot(xc, y_ov, color=COLOR_OVERALL_CURVE, lw=2.0, ls="-", zorder=6)

    # 组内正态曲线（黑色虚线）
    ax.plot(xc, y_wi, color=COLOR_WITHIN_CURVE, lw=1.6, ls=(0, (5, 3)), zorder=6)

    # LSL / USL 竖向虚线
    if lsl is not None and x_min <= lsl <= x_max:
        ax.axvline(lsl, color=COLOR_RED_SPEC, lw=1.5, ls=(0, (6, 4)), zorder=5)
    if usl is not None and x_min <= usl <= x_max:
        ax.axvline(usl, color=COLOR_RED_SPEC, lw=1.5, ls=(0, (6, 4)), zorder=5)

    # Y 轴范围限制
    peak_val = max(np.max(counts), np.max(y_ov), np.max(y_wi))
    y_top_limit = peak_val * 1.15 if peak_val > 0 else 1.0
    ax.set_ylim(0, y_top_limit)
    ax.yaxis.set_visible(False)
    po.capability_labels(ax,results,centers,counts,options)

    # X 轴刻度与标签
    span_x = x_max - x_min
    raw_step = span_x / 7.0
    mag_step = 10 ** np.floor(np.log10(raw_step))
    norm_s = raw_step / mag_step
    if norm_s <= 1.5:   step = 1.0 * mag_step
    elif norm_s <= 3.5: step = 2.0 * mag_step
    elif norm_s <= 7.5: step = 5.0 * mag_step
    else:               step = 10.0 * mag_step

    step = options.get("xstep") or step
    t_start = np.ceil(x_min / step) * step
    t_end = np.floor(x_max / step) * step
    ticks = np.arange(t_start, t_end + step * 0.5, step)

    # 避免常规刻度与 LSL / USL 距离过近造成标签紧挨
    if not options.get("xstep") and has_lsl and x_min <= lsl <= x_max:
        ticks = [t for t in ticks if abs(t - lsl) >= step * 0.65]
        ticks = np.append(ticks, lsl)
    if not options.get("xstep") and has_usl and x_min <= usl <= x_max:
        ticks = [t for t in ticks if abs(t - usl) >= step * 0.65]
        ticks = np.append(ticks, usl)

    ticks = np.unique(np.sort(ticks))
    ticks = ticks[(ticks >= x_min-step*1e-8)&(ticks <= x_max+step*1e-8)]

    ax.set_xticks(ticks)
    def _fmt_s2_tick(t, s):
        if s < 0.001: return f"{t:.4f}"
        elif s < 0.01: return f"{t:.3f}"
        elif s < 1.0: return f"{t:.2f}"
        elif s < 10.0 and t != int(t): return f"{t:.1f}"
        else: return str(int(round(t))) if abs(t - round(t)) < 1e-6 else f"{t:.1f}"

    tick_labels = [ms.fmt_tick(t, step) if options.get("xstep") else _fmt_s2_tick(t, step) for t in ticks]
    ax.set_xticklabels(tick_labels, fontsize=13, color="#1A1A1A")
    ax.tick_params(axis="x", direction="out", length=5, width=1.0, color=COLOR_HIST_BOX, pad=7)

    # 内置网格线（水平与垂直浅灰网格）
    ax.grid(True, which="major", axis="both", color=COLOR_GRID, linestyle="-", linewidth=0.7, zorder=1)

    # 绘制直方图上方红字【规格下限】与【规格上限】（放大至 14pt 加粗）
    y_tag_px = y0 - 15
    _, fy_tag = px2fig(0, y_tag_px)

    if lsl is not None and x_min <= lsl <= x_max:
        lsl_px = x0 + (lsl - x_min) / (x_max - x_min) * (x1 - x0)
        fx_lsl, _ = px2fig(lsl_px, 0)
        ax_m.text(fx_lsl, fy_tag, "规格下限",
                  ha="center", va="bottom",
                  fontsize=14, fontweight="bold", color=COLOR_RED_SPEC, zorder=8)

    if usl is not None and x_min <= usl <= x_max:
        usl_px = x0 + (usl - x_min) / (x_max - x_min) * (x1 - x0)
        fx_usl, _ = px2fig(usl_px, 0)
        ax_m.text(fx_usl, fy_tag, "规格上限",
                  ha="center", va="bottom",
                  fontsize=14, fontweight="bold", color=COLOR_RED_SPEC, zorder=8)


def _render_capability_style2(ax, px2fig, results):
    """渲染风格 2 右侧图例与能力指标（整体能力、潜在能力，字号放大至 13.5pt，标头 16pt）"""
    pp   = results.get("Pp")
    ppl  = results.get("PPL")
    ppu  = results.get("PPU")
    ppk  = results.get("Ppk")
    cpm  = results.get("Cpm")
    cp   = results.get("Cp")
    cpl  = results.get("CPL")
    cpu  = results.get("CPU")
    cpk  = results.get("Cpk")

    # 1. 右上角图例（整体/组内）
    lx0 = 945
    lx1 = 995
    fx_l0, fy_ov = px2fig(lx0, 142)
    fx_l1, _     = px2fig(lx1, 142)
    line_ov = mlines.Line2D([fx_l0, fx_l1], [fy_ov, fy_ov],
                            color=COLOR_OVERALL_CURVE, lw=2.2,
                            transform=ax.transAxes, zorder=5)
    ax.add_line(line_ov)
    fx_txt, _ = px2fig(lx1 + 10, 142)
    ax.text(fx_txt, fy_ov, "整体", ha="left", va="center",
            fontsize=13, fontweight="bold", color=COLOR_LABEL, zorder=5)

    _, fy_wi = px2fig(lx0, 172)
    line_wi = mlines.Line2D([fx_l0, fx_l1], [fy_wi, fy_wi],
                            color=COLOR_WITHIN_CURVE, lw=1.8, ls=(0, (4, 2)),
                            transform=ax.transAxes, zorder=5)
    ax.add_line(line_wi)
    ax.text(fx_txt, fy_wi, "组内", ha="left", va="center",
            fontsize=13, fontweight="bold", color=COLOR_LABEL, zorder=5)

    # 2. 整体能力
    cx_ov_title = 1020
    fx_ovt, fy_ovt = px2fig(cx_ov_title, 216)
    ax.text(fx_ovt, fy_ovt, "整体能力", ha="center", va="center",
            fontsize=16, fontweight="bold", color=COLOR_LABEL, zorder=5)

    lbl_x = 945
    val_x = 1095
    cur_y = 248
    y_step = 28

    ov_items = [
        ("Pp", f"{pp:.2f}" if pp is not None else "*"),
        ("PPL", f"{ppl:.2f}" if ppl is not None else "*"),
        ("PPU", f"{ppu:.2f}" if ppu is not None else "*"),
        ("Ppk", f"{ppk:.2f}" if ppk is not None else "*"),
        ("Cpm", f"{cpm:.2f}" if cpm is not None else "*"),
    ]

    for lbl, val in ov_items:
        fx_l, fy = px2fig(lbl_x, cur_y)
        fx_v, _  = px2fig(val_x, cur_y)
        ax.text(fx_l, fy, lbl, ha="left", va="center", fontsize=13.5, color=COLOR_LABEL, zorder=5)
        ax.text(fx_v, fy, val, ha="right", va="center", fontsize=13.5, color=COLOR_VALUE, zorder=5)
        cur_y += y_step

    # 3. 潜在（组内）能力
    cur_y += 16
    fx_wit, fy_wit = px2fig(cx_ov_title, cur_y)
    ax.text(fx_wit, fy_wit, "潜在（组内）能力", ha="center", va="center",
            fontsize=16, fontweight="bold", color=COLOR_LABEL, zorder=5)
    cur_y += 32

    wi_items = [
        ("Cp", f"{cp:.2f}" if cp is not None else "*"),
        ("CPL", f"{cpl:.2f}" if cpl is not None else "*"),
        ("CPU", f"{cpu:.2f}" if cpu is not None else "*"),
        ("Cpk", f"{cpk:.2f}" if cpk is not None else "*"),
    ]

    for lbl, val in wi_items:
        fx_l, fy = px2fig(lbl_x, cur_y)
        fx_v, _  = px2fig(val_x, cur_y)
        ax.text(fx_l, fy, lbl, ha="left", va="center", fontsize=13.5, color=COLOR_LABEL, zorder=5)
        ax.text(fx_v, fy, val, ha="right", va="center", fontsize=13.5, color=COLOR_VALUE, zorder=5)
        cur_y += y_step


def _render_performance_style2(ax, px2fig, results):
    """渲染风格 2 左下方性能表格（PPM，充分布局留白，字号放大至 13.5pt）"""
    obs_b = results.get("ppm_observed_below", 0.0)
    obs_a = results.get("ppm_observed_above", 0.0)
    obs_t = results.get("ppm_observed_total", 0.0)

    ov_b  = results.get("ppm_overall_below", 0.0)
    ov_a  = results.get("ppm_overall_above", 0.0)
    ov_t  = results.get("ppm_overall_total", 0.0)

    wi_b  = results.get("ppm_within_below", 0.0)
    wi_a  = results.get("ppm_within_above", 0.0)
    wi_t  = results.get("ppm_within_total", 0.0)

    # 标题：性能（居中于表格上方）
    fx_h, fy_h = px2fig(264, 648)
    ax.text(fx_h, fy_h, "性能", ha="center", va="center",
            fontsize=16, fontweight="bold", color=COLOR_LABEL, zorder=5)

    # 列头：观测 / 预期 整体 / 预期 组内
    c_obs_x = 255
    c_ov_x  = 380
    c_wi_x  = 505
    hdr_y = 684

    fx_o, fy_hdr = px2fig(c_obs_x, hdr_y)
    fx_ov, _     = px2fig(c_ov_x, hdr_y)
    fx_wi, _     = px2fig(c_wi_x, hdr_y)

    ax.text(fx_o, fy_hdr, "观测", ha="right", va="center", fontsize=13.5, fontweight="bold", color=COLOR_LABEL, zorder=5)
    ax.text(fx_ov, fy_hdr, "预期 整体", ha="right", va="center", fontsize=13.5, fontweight="bold", color=COLOR_LABEL, zorder=5)
    ax.text(fx_wi, fy_hdr, "预期 组内", ha="right", va="center", fontsize=13.5, fontweight="bold", color=COLOR_LABEL, zorder=5)

    # 3 行数据
    row_lbl_x = 22
    rows = [
        ("PPM < 规格下限", f"{obs_b:.2f}", f"{ov_b:.2f}", f"{wi_b:.2f}"),
        ("PPM > 规格上限", f"{obs_a:.2f}", f"{ov_a:.2f}", f"{wi_a:.2f}"),
        ("合计 PPM",       f"{obs_t:.2f}", f"{ov_t:.2f}", f"{wi_t:.2f}"),
    ]

    cur_y = 718
    y_step = 30
    for label, v_o, v_ov, v_wi in rows:
        fx_l, fy = px2fig(row_lbl_x, cur_y)
        fx_vo, _ = px2fig(c_obs_x, cur_y)
        fx_vov, _ = px2fig(c_ov_x, cur_y)
        fx_vwi, _ = px2fig(c_wi_x, cur_y)

        ax.text(fx_l, fy, label, ha="left", va="center", fontsize=13.5, color=COLOR_LABEL, zorder=5)
        ax.text(fx_vo, fy, v_o, ha="right", va="center", fontsize=13.5, color=COLOR_VALUE, zorder=5)
        ax.text(fx_vov, fy, v_ov, ha="right", va="center", fontsize=13.5, color=COLOR_VALUE, zorder=5)
        ax.text(fx_vwi, fy, v_wi, ha="right", va="center", fontsize=13.5, color=COLOR_VALUE, zorder=5)
        cur_y += y_step
