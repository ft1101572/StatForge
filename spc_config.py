"""StatForge — spc_config."""

# ============================================================
# 1. 画布与分辨率基础配置
# ============================================================
OUTPUT_WIDTH: int = 704             # 风格 1 宽度（像素 px）
OUTPUT_HEIGHT: int = 576            # 风格 1 高度（像素 px）
OUTPUT_DPI: int = 96                # 默认分辨率

STYLE1_WIDTH: int = 704
STYLE1_HEIGHT: int = 576

STYLE2_WIDTH: int = 1122            # 风格 2 宽度（像素 px）
STYLE2_HEIGHT: int = 841            # 风格 2 高度（像素 px）
STYLE2_DPI: int = 96

OUTPUT_BASENAME: str = "process_capability_report"

# ============================================================
# 2. 风格 1 经典配色（Minitab 灰底原版）
# ============================================================
COLOR_BACKGROUND: str = "#E5E5E5"        # 画布底色（淡灰，RGB 229, 229, 229）
COLOR_PANEL_BG: str = "#FFFFFF"          # 面板白底
COLOR_PANEL_BORDER: str = "#999999"      # 面板边框中灰（RGB 153, 153, 153）
COLOR_TITLE_TEXT: str = "#000000"        # 标题黑色
COLOR_LABEL_TEXT: str = "#000000"        # 标签黑色
COLOR_VALUE_TEXT: str = "#000000"        # 数值黑色

COLOR_HIST_FACE: str = "#7DA7D9"         # 直方图经典天蓝填充（RGB 125, 167, 217）
COLOR_HIST_EDGE: str = "#515151"         # 直方图边框深灰（RGB 81, 81, 81）
COLOR_OVERALL_LINE: str = "#931313"      # Overall 总体能力正态曲线（深红实线）
COLOR_WITHIN_LINE: str = "#000000"       # Within 组内能力正态曲线（纯黑虚线）
COLOR_LSL_USL_LINE: str = "#931313"      # LSL/USL 规格限红虚线
COLOR_SPEC_LINE: str = "#931313"         # 规格限通用别名

# ============================================================
# 3. 风格 2 现代会议白底配色（针对投屏、Excel 缩放优化）
# ============================================================
COLOR_S2_BG: str = "#FFFFFF"             # 纯白底色
COLOR_S2_OUTER_BORDER: str = "#E0E0E0"   # 外围细浅灰线
COLOR_S2_TITLE: str = "#1A1A1A"          # 主标题深黑
COLOR_S2_LABEL: str = "#222222"          # 标签深灰
COLOR_S2_VALUE: str = "#111111"          # 数值深黑
COLOR_S2_HIST_BOX: str = "#9E9E9E"       # 直方图外框
COLOR_S2_GRID: str = "#EAEAEA"           # 直方图浅灰精致网格
COLOR_S2_RED_SPEC: str = "#931313"       # 规格限红字红线
COLOR_S2_OVERALL_CURVE: str = "#931313"  # 总体正态曲线
COLOR_S2_WITHIN_CURVE: str = "#000000"   # 组内正态曲线

# ============================================================
# 4. 字体与排版字号配置
# ============================================================
FONT_FAMILY: str = "sans-serif"
FONT_SIZE_TITLE: int = 14                # 风格 1 主标题字号
FONT_SIZE_SECTION: int = 9               # 风格 1 区域小标题
FONT_SIZE_LABEL: float = 8.5             # 风格 1 标签字号
FONT_SIZE_VALUE: float = 8.5             # 风格 1 数值字号
FONT_SIZE_AXIS: int = 8                  # 风格 1 轴刻度字号
FONT_SIZE_LEGEND: float = 8.5            # 风格 1 图例字号

# 风格 2 大字号配置
FONT_SIZE_S2_TITLE: int = 24             # 风格 2 醒目大标题
FONT_SIZE_S2_SECTION: int = 16           # 风格 2 区域标头
FONT_SIZE_S2_LABEL: float = 13.5         # 风格 2 标签字号
FONT_SIZE_S2_VALUE: float = 13.5         # 风格 2 数值字号
FONT_SIZE_S2_TICK: int = 12              # 风格 2 刻度字号

# ============================================================
# 5. 线条样式与粗细
# ============================================================
OVERALL_LINE_WIDTH: float = 1.4          # Overall 曲线粗细
WITHIN_LINE_WIDTH: float = 1.2           # Within 曲线粗细
WITHIN_LINE_STYLE = (0, (4, 2))          # Within 虚线线型
LSL_USL_LINE_WIDTH: float = 1.2          # 规格限粗细
LSL_USL_LINE_STYLE = (0, (6, 4))         # 规格限虚线线型

# ============================================================
# 6. 数值格式化模板
# ============================================================
FMT_MEAN: str = "{:.4f}"
FMT_STDEV_OV: str = "{:.6f}"
FMT_STDEV_WI: str = "{:.7f}"
FMT_INDEX: str = "{:.2f}"
FMT_PPM: str = "{:.2f}"
FMT_SPEC: str = "{}"

# ============================================================
# 7. 算法与默认参数
# ============================================================
DEFAULT_WITHIN_METHOD: str = "moving_range"
DEFAULT_SUBGROUP_SIZE: int = 1
DEFAULT_MOVING_RANGE_SPAN: int = 2
DEFAULT_HIST_BINS = None

# ============================================================
# 8. 风格 1 像素区域绝对坐标定义（基于 704×576 px）
# 格式: (left, top, right, bottom)
# ============================================================
PIXEL_BOXES = {
    # 左侧 Process Data 过程数据卡片
    "process_data": (18, 92, 180, 223),

    # 中间直方图轴矩形
    "histogram": (198, 92, 503, 440),

    # 右上独立图例面板
    "legend": (520, 92, 621, 129),

    # 右侧 Capability 能力指数面板
    "capability": (520, 135, 686, 321),

    # 底部 Performance 性能表格面板
    "performance": (18, 471, 375, 555),
}
