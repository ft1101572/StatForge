"""StatForge — spc_plot_style1."""

import numpy as np
import warnings
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.lines as mlines
from scipy import stats

import spc_config as cfg
import spc_minitab_style as ms


def generate_report(results, column_name="长度",
                    output_basename=None, output_dpi=None,
                    hist_color=None, options=None):
    """
    生成 Minitab Process Capability Report 报告图片。
    生成 PNG / PDF / SVG 三种格式。
    """
    warnings.filterwarnings("ignore", category=UserWarning)

    # 全局字体设置（优先支持中文字体，确保变量名无方块）
    ms.apply_global_font()

    dpi = output_dpi or cfg.OUTPUT_DPI
    W = cfg.OUTPUT_WIDTH
    H = cfg.OUTPUT_HEIGHT
    basename = output_basename or cfg.OUTPUT_BASENAME

    # 创建 Figure
    fig = plt.figure(figsize=(W / 96, H / 96), dpi=dpi)
    fig.patch.set_facecolor(cfg.COLOR_BACKGROUND)

    # Master Axes（用于绘制面板、文字、图例）
    ax_m = fig.add_axes([0, 0, 1, 1], frameon=False)
    ax_m.set_xlim(0, 1)
    ax_m.set_ylim(0, 1)
    ax_m.axis("off")
    ax_m.set_zorder(1)

    # 坐标转换辅助：像素坐标 (px_x, px_y) 转为 figure 坐标 (fx, fy)
    def px2fig(px_x, px_y):
        return px_x / W, 1.0 - (px_y / H)

    # 绘制矩形框面板辅助函数
    def draw_box(x0_px, y0_px, x1_px, y1_px):
        fx0, fy1 = px2fig(x0_px, y0_px)
        fx1, fy0 = px2fig(x1_px, y1_px)
        rect = mpatches.Rectangle(
            (fx0, fy0), fx1 - fx0, fy1 - fy0,
            facecolor=cfg.COLOR_PANEL_BG,
            edgecolor=cfg.COLOR_PANEL_BORDER,
            linewidth=0.8,
            transform=ax_m.transAxes,
            zorder=2,
        )
        ax_m.add_patch(rect)

    # 1. 绘制各面板背景框
    boxes = cfg.PIXEL_BOXES
    draw_box(*boxes["process_data"])
    hx0,hy0,hx1,hy1=boxes["histogram"]
    draw_box(hx0,hy0,hx1,hy1-(20 if (options or {}).get("xlabel") else 0))
    draw_box(*boxes["legend"])
    draw_box(*boxes["capability"])
    draw_box(*boxes["performance"])

    # 2. 顶部主标题（加粗，居中）
    fx_title, fy_title = px2fig(W / 2.0, 36)
    ax_m.text(
        fx_title, fy_title, f"Process Capability Report for {column_name}",
        ha="center", va="center",
        fontsize=cfg.FONT_SIZE_TITLE, fontweight="bold",
        color=cfg.COLOR_TITLE_TEXT, zorder=10,
    )

    # 3. 左侧 Process Data 面板
    _render_process_data(ax_m, px2fig, results)

    # 4. 中间直方图面板
    _render_histogram(fig, ax_m, px2fig, results, hist_color=hist_color, options=options)

    # 5. 右上独立图例面板
    _render_legend(ax_m, px2fig)

    # 6. 右侧 Capability 面板
    _render_capability(ax_m, px2fig, results)

    # 7. 底部 Performance 面板
    _render_performance(ax_m, px2fig, results)

    # 保存文件
    saved_files = []
    for ext, name in [(".png", "PNG"), (".pdf", "PDF"), (".svg", "SVG")]:
        filepath = basename + ext
        try:
            fig.savefig(filepath, dpi=dpi, facecolor=cfg.COLOR_BACKGROUND)
            saved_files.append(filepath)
            print(f"[Output] {name} 已保存: {filepath}")
        except Exception as e:
            print(f"[Warning] {name} 保存失败: {e}")

    plt.close(fig)
    return saved_files


# ============================================================
# 子模块渲染函数
# ============================================================

def _render_process_data(ax, px2fig, results):
    """渲染 Process Data 表格"""
    lsl    = results.get("lsl")
    target = results.get("target")
    usl    = results.get("usl")
    mean   = results.get("mean")
    n      = results.get("n")
    s_ov   = results.get("sigma_overall")
    s_wi   = results.get("sigma_within")

    x0, y0, x1, y1 = cfg.PIXEL_BOXES["process_data"]
    cx_px = (x0 + x1) / 2.0
    lbl_x_px = x0 + 10
    val_x_px = x1 - 10

    # 标题: Process Data
    fx_c, fy_hdr = px2fig(cx_px, y0 + 12)
    ax.text(fx_c, fy_hdr, "Process Data",
            ha="center", va="center",
            fontsize=cfg.FONT_SIZE_SECTION, color=cfg.COLOR_LABEL_TEXT, zorder=5)

    def _fmt_spec(v):
        if v is None:
            return "*"
        try:
            f = float(v)
            if np.isnan(f) or np.isinf(f):
                return "*"
            if f == int(f):
                return str(int(f))
            s = f"{f:.4f}".rstrip("0").rstrip(".")
            return s
        except (TypeError, ValueError):
            return str(v)

    rows = [
        ("LSL",            _fmt_spec(lsl)),
        ("Target",         _fmt_spec(target)),
        ("USL",            _fmt_spec(usl)),
        ("Sample Mean",    f"{mean:.4f}" if mean is not None else "*"),
        ("Sample N",       str(n) if n is not None else "*"),
        ("StDev(Overall)", f"{s_ov:.6f}" if s_ov is not None else "*"),
        ("StDev(Within)",  f"{s_wi:.7f}" if s_wi is not None else "*"),
    ]

    cur_y_px = y0 + 28
    y_step_px = 15.5
    for label, val in rows:
        fx_l, fy = px2fig(lbl_x_px, cur_y_px)
        fx_r, _  = px2fig(val_x_px, cur_y_px)
        ax.text(fx_l, fy, label, ha="left", va="center",
                fontsize=cfg.FONT_SIZE_LABEL, color=cfg.COLOR_LABEL_TEXT, zorder=5)
        ax.text(fx_r, fy, val, ha="right", va="center",
                fontsize=cfg.FONT_SIZE_VALUE, color=cfg.COLOR_VALUE_TEXT, zorder=5)
        cur_y_px += y_step_px


def _render_histogram(fig, ax_m, px2fig, results, hist_color=None, options=None):
    import plot_options as po
    options=options or {}
    """渲染直方图面板（含正态分布曲线及 LSL/USL 标记）"""
    data     = results["data"]
    lsl      = results.get("lsl")
    usl      = results.get("usl")
    mean     = results.get("mean")
    s_ov     = results.get("sigma_overall")
    s_wi     = results.get("sigma_within")
    n        = results["n"]

    W = cfg.OUTPUT_WIDTH
    H = cfg.OUTPUT_HEIGHT
    x0, y0, x1, y1 = cfg.PIXEL_BOXES["histogram"]
    if options.get("xlabel"): y1-=20

    # 直方图 Axes 覆盖 [x0, y0, x1, y1]
    ax_rect = [x0 / W, (H - y1) / H, (x1 - x0) / W, (y1 - y0) / H]
    ax = fig.add_axes(ax_rect)
    ax.set_facecolor(cfg.COLOR_PANEL_BG)
    ax.set_zorder(3)

    for spine in ax.spines.values():
        spine.set_color(cfg.COLOR_PANEL_BORDER)
        spine.set_linewidth(0.8)

    # 坐标范围与比例校准
    has_lsl = lsl is not None and not np.isnan(lsl)
    has_usl = usl is not None and not np.isnan(usl)

    if has_lsl and has_usl and usl > lsl:
        spec_span = usl - lsl
        px_span = 292.0
        unit_per_px = spec_span / px_span
        x_min = lsl - 6.0 * unit_per_px
        x_max = usl + 7.0 * unit_per_px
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
    ideal_nbins = int(np.clip(np.ceil(np.sqrt(n)), 6, 16))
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

    face_col = hist_color or cfg.COLOR_HIST_FACE

    # 动态计算屏幕像素宽度，防止超窄分布下深灰描边吞噬填充色
    axis_px_w = x1 - x0
    px_per_unit = axis_px_w / max(x_max - x_min, np.finfo(float).tiny)
    bar_px = actual_bw * px_per_unit

    # 当柱宽在屏幕上过窄（<2.5px）时，保证最小物理渲染宽度（至少2.2px），防止退化为单像素黑线
    plot_bw = max(actual_bw, 2.2 / px_per_unit)

    # 自适应描边：柱宽充足时保留 Minitab 经典中灰边框；柱宽过窄时弱化边框以凸显填充色
    if bar_px >= 3.8:
        edge_col = cfg.COLOR_HIST_EDGE
        edge_lw = 0.8
    elif bar_px >= 2.0:
        edge_col = "#5C82AE"
        edge_lw = 0.4
    else:
        edge_col = face_col
        edge_lw = 0.0

    # 直方图柱（频数 counts）
    ax.bar(
        centers, counts, width=plot_bw,
        color=face_col,
        edgecolor=edge_col,
        linewidth=edge_lw,
        align="center",
        zorder=2,
    )

    # 正态分布曲线：频数缩放 y = n * bw * PDF(x)
    xc = np.linspace(x_min, x_max, 500)
    y_ov = n * actual_bw * stats.norm.pdf(xc, loc=mean, scale=s_ov)
    y_wi = n * actual_bw * stats.norm.pdf(xc, loc=mean, scale=s_wi)

    # Overall（深红实线）
    ax.plot(
        xc, y_ov,
        color=cfg.COLOR_OVERALL_LINE,
        lw=cfg.OVERALL_LINE_WIDTH,
        ls="-",
        zorder=5,
    )

    # Within（黑色虚线）
    ax.plot(
        xc, y_wi,
        color=cfg.COLOR_WITHIN_LINE,
        lw=cfg.WITHIN_LINE_WIDTH,
        ls=cfg.WITHIN_LINE_STYLE,
        zorder=5,
    )

    # LSL / USL 竖向虚线
    if lsl is not None and x_min <= lsl <= x_max:
        ax.axvline(
            lsl, color=cfg.COLOR_LSL_USL_LINE,
            lw=cfg.LSL_USL_LINE_WIDTH, ls=cfg.LSL_USL_LINE_STYLE, zorder=4,
        )
    if usl is not None and x_min <= usl <= x_max:
        ax.axvline(
            usl, color=cfg.COLOR_LSL_USL_LINE,
            lw=cfg.LSL_USL_LINE_WIDTH, ls=cfg.LSL_USL_LINE_STYLE, zorder=4,
        )

    # Y 轴高度限制
    peak_val = max(np.max(counts), np.max(y_ov), np.max(y_wi))
    y_top_limit = peak_val * 1.16 if peak_val > 0 else 1.0

    ax.set_ylim(0, y_top_limit)
    ax.yaxis.set_visible(False)
    po.capability_labels(ax,results,centers,counts,options)

    # X 轴刻度
    span = x_max - x_min
    initial_step = ms.nice_step(span, n_ticks=6)
    sample_label = ms.fmt_tick(x_max, initial_step)
    approx_lbl_w = max(len(sample_label) * 7.0, 28.0)
    max_ticks = int(300.0 / (approx_lbl_w + 10.0))
    max_ticks = max(3, min(max_ticks, 7))

    step = options.get("xstep") or ms.nice_step(span, n_ticks=max_ticks)
    t_start = np.ceil(round(x_min / step, 8)) * step
    xticks = np.arange(t_start, x_max + step * 0.001, step)
    xticks = [x for x in xticks if x_min - step*1e-8 <= x <= x_max + step*1e-8]
    xticklabels = [ms.fmt_tick(x, step) for x in xticks]

    ax.set_xticks(xticks)
    ax.set_xticklabels(xticklabels, fontsize=cfg.FONT_SIZE_AXIS, color=cfg.COLOR_LABEL_TEXT)
    ax.tick_params(
        axis="x", direction="out", length=4, width=0.8,
        colors=cfg.COLOR_PANEL_BORDER, pad=3,
    )
    for label in ax.get_xticklabels():
        label.set_color(cfg.COLOR_LABEL_TEXT)

    # 在直方图上方灰色背景处绘制 LSL 和 USL 标签
    def data2fig_x(xv):
        disp = ax.transData.transform([xv, 0])
        return fig.transFigure.inverted().transform(disp)[0]

    if lsl is not None and x_min <= lsl <= x_max:
        fx_lsl = data2fig_x(lsl)
        _, fy_tag = px2fig(0, 81)
        ax_m.text(
            fx_lsl, fy_tag, "LSL",
            ha="center", va="center",
            fontsize=cfg.FONT_SIZE_LABEL, color=cfg.COLOR_LABEL_TEXT, zorder=10,
        )

    if usl is not None and x_min <= usl <= x_max:
        fx_usl = data2fig_x(usl)
        _, fy_tag = px2fig(0, 81)
        ax_m.text(
            fx_usl, fy_tag, "USL",
            ha="center", va="center",
            fontsize=cfg.FONT_SIZE_LABEL, color=cfg.COLOR_LABEL_TEXT, zorder=10,
        )


def _render_legend(ax, px2fig):
    """渲染右上独立图例面板"""
    x0, y0, x1, y1 = cfg.PIXEL_BOXES["legend"]

    # Overall (深红实线)
    y1_px = y0 + 11
    fx1_s, fy1 = px2fig(x0 + 7, y1_px)
    fx1_e, _   = px2fig(x0 + 37, y1_px)
    fx_lbl1, _ = px2fig(x0 + 47, y1_px)

    ax.add_line(mlines.Line2D(
        [fx1_s, fx1_e], [fy1, fy1],
        lw=cfg.OVERALL_LINE_WIDTH, color=cfg.COLOR_OVERALL_LINE, ls="-",
        transform=ax.transAxes, zorder=6,
    ))
    ax.text(fx_lbl1, fy1, "Overall",
            ha="left", va="center",
            fontsize=cfg.FONT_SIZE_LEGEND, color=cfg.COLOR_LABEL_TEXT, zorder=6)

    # Within (黑色虚线)
    y2_px = y0 + 27
    fx2_s, fy2 = px2fig(x0 + 7, y2_px)
    fx2_e, _   = px2fig(x0 + 37, y2_px)
    fx_lbl2, _ = px2fig(x0 + 47, y2_px)

    ax.add_line(mlines.Line2D(
        [fx2_s, fx2_e], [fy2, fy2],
        lw=cfg.WITHIN_LINE_WIDTH, color=cfg.COLOR_WITHIN_LINE, ls=cfg.WITHIN_LINE_STYLE,
        transform=ax.transAxes, zorder=6,
    ))
    ax.text(fx_lbl2, fy2, "Within",
            ha="left", va="center",
            fontsize=cfg.FONT_SIZE_LEGEND, color=cfg.COLOR_LABEL_TEXT, zorder=6)


def _render_capability(ax, px2fig, results):
    """渲染右侧 Capability 面板（包含 Overall 和 Potential 两个子区域）"""
    x0, y0, x1, y1 = cfg.PIXEL_BOXES["capability"]
    cx_px = (x0 + x1) / 2.0
    lbl_x_px = x0 + 15
    val_x_px = x1 - 15

    def _fmt_cap(v):
        if v is None:
            return "*"
        return f"{v:.2f}"

    # 1. 顶部区域：Overall Capability
    fx_c, fy_hdr1 = px2fig(cx_px, y0 + 12)
    ax.text(fx_c, fy_hdr1, "Overall Capability",
            ha="center", va="center",
            fontsize=cfg.FONT_SIZE_SECTION, color=cfg.COLOR_LABEL_TEXT, zorder=5)

    rows_ov = [
        ("Pp",  _fmt_cap(results.get("Pp"))),
        ("PPL", _fmt_cap(results.get("PPL"))),
        ("PPU", _fmt_cap(results.get("PPU"))),
        ("Ppk", _fmt_cap(results.get("Ppk"))),
        ("Cpm", _fmt_cap(results.get("Cpm"))),
    ]

    cur_y_px = y0 + 28
    y_step_px = 15.0
    for label, val in rows_ov:
        fx_l, fy = px2fig(lbl_x_px, cur_y_px)
        fx_r, _  = px2fig(val_x_px, cur_y_px)
        ax.text(fx_l, fy, label, ha="left", va="center",
                fontsize=cfg.FONT_SIZE_LABEL, color=cfg.COLOR_LABEL_TEXT, zorder=5)
        ax.text(fx_r, fy, val, ha="right", va="center",
                fontsize=cfg.FONT_SIZE_VALUE, color=cfg.COLOR_VALUE_TEXT, zorder=5)
        cur_y_px += y_step_px

    # 中间水平分隔线 (y = 232)
    y_div_px = 232
    fx_d0, fy_div = px2fig(x0, y_div_px)
    fx_d1, _      = px2fig(x1, y_div_px)
    ax.add_line(mlines.Line2D(
        [fx_d0, fx_d1], [fy_div, fy_div],
        lw=0.8, color=cfg.COLOR_PANEL_BORDER,
        transform=ax.transAxes, zorder=4,
    ))

    # 2. 底部区域：Potential (Within) Capability
    fx_c, fy_hdr2 = px2fig(cx_px, y_div_px + 12)
    ax.text(fx_c, fy_hdr2, "Potential (Within) Capability",
            ha="center", va="center",
            fontsize=cfg.FONT_SIZE_SECTION - 0.5, color=cfg.COLOR_LABEL_TEXT, zorder=5)

    rows_wi = [
        ("Cp",  _fmt_cap(results.get("Cp"))),
        ("CPL", _fmt_cap(results.get("CPL"))),
        ("CPU", _fmt_cap(results.get("CPU"))),
        ("Cpk", _fmt_cap(results.get("Cpk"))),
    ]

    cur_y_px = y_div_px + 28
    for label, val in rows_wi:
        fx_l, fy = px2fig(lbl_x_px, cur_y_px)
        fx_r, _  = px2fig(val_x_px, cur_y_px)
        ax.text(fx_l, fy, label, ha="left", va="center",
                fontsize=cfg.FONT_SIZE_LABEL, color=cfg.COLOR_LABEL_TEXT, zorder=5)
        ax.text(fx_r, fy, val, ha="right", va="center",
                fontsize=cfg.FONT_SIZE_VALUE, color=cfg.COLOR_VALUE_TEXT, zorder=5)
        cur_y_px += y_step_px


def _render_performance(ax, px2fig, results):
    """渲染底部 Performance 表格（对齐位置严格参照参考截图）"""
    x0, y0, x1, y1 = cfg.PIXEL_BOXES["performance"]
    cx_px = (x0 + x1) / 2.0

    # 标题: Performance
    fx_c, fy_hdr = px2fig(cx_px, y0 + 11)
    ax.text(fx_c, fy_hdr, "Performance",
            ha="center", va="center",
            fontsize=cfg.FONT_SIZE_SECTION, color=cfg.COLOR_LABEL_TEXT, zorder=5)

    # 像素对齐测量：
    # 标签列居左 (x0 + 8 = 26 px)
    # Observed 列：表头中心 129 px，数值右对齐 153 px
    # Expected Overall 列：表头中心 212 px，数值右对齐 252 px
    # Expected Within 列：表头中心 315 px，数值右对齐 356 px
    lbl_x_px = x0 + 8
    headers = [
        ("Observed", 129),
        ("Expected Overall", 212),
        ("Expected Within", 315),
    ]
    val_rights = [153, 252, 356]

    y_header_px = y0 + 26
    for title, cx in headers:
        fx, fy = px2fig(cx, y_header_px)
        ax.text(fx, fy, title,
                ha="center", va="center",
                fontsize=cfg.FONT_SIZE_LABEL, color=cfg.COLOR_LABEL_TEXT, zorder=5)

    po  = results.get("ppm_observed", {})
    pov = results.get("ppm_overall", {})
    pwi = results.get("ppm_within", {})

    def _fp(v):
        if v is None:
            return "*"
        return f"{v:.2f}"

    perf_rows = [
        ("PPM < LSL",
         _fp(po.get("ppm_below")), _fp(pov.get("ppm_below")), _fp(pwi.get("ppm_below"))),
        ("PPM > USL",
         _fp(po.get("ppm_above")), _fp(pov.get("ppm_above")), _fp(pwi.get("ppm_above"))),
        ("PPM Total",
         _fp(po.get("ppm_total")), _fp(pov.get("ppm_total")), _fp(pwi.get("ppm_total"))),
    ]

    cur_y_px = y0 + 43
    y_step_px = 15.5
    for label, obs, ov, wi in perf_rows:
        fx_lbl, fy = px2fig(lbl_x_px, cur_y_px)
        ax.text(fx_lbl, fy, label,
                ha="left", va="center",
                fontsize=cfg.FONT_SIZE_LABEL, color=cfg.COLOR_LABEL_TEXT, zorder=5)

        for i, val in enumerate([obs, ov, wi]):
            fx_val, _ = px2fig(val_rights[i], cur_y_px)
            ax.text(fx_val, fy, val,
                    ha="right", va="center",
                    fontsize=cfg.FONT_SIZE_VALUE, color=cfg.COLOR_VALUE_TEXT, zorder=5)
        cur_y_px += y_step_px
