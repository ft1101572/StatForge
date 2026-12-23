"""StatForge — spc_minitab_style."""

from typing import Optional, Union, Set
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

import spc_config as cfg


def apply_global_font() -> None:
    """
    配置 Matplotlib 全局字体环境。

    优先加载 Windows 平台自带的 'Microsoft YaHei'（微软雅黑）与 'SimHei'（黑体），
    杜绝中文字符乱码或豆腐块方框；同时对英文和数值字符继承无衬线 Arial 视觉观感。
    """
    # 获取系统已注册的全部字体名称集合
    available_fonts: Set[str] = {f.name for f in fm.fontManager.ttflist}

    # 字体优先级回退列表
    font_priority = [
        "Microsoft YaHei", "SimHei", "Arial", "Segoe UI",
        "Calibri", "Tahoma", "DejaVu Sans", "sans-serif"
    ]

    selected_fonts = [f for f in font_priority if f in available_fonts or f == "sans-serif"]

    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": selected_fonts,
        "font.size": cfg.FONT_SIZE_LABEL,
        "axes.unicode_minus": False,  # 确保负号 '-' 正常显示而非乱码方块
        "figure.autolayout": False,   # 关闭自动排版，完全由像素绝对定位驱动
    })


def nice_step(span: float, n_ticks: int = 7) -> float:
    """
    计算适合坐标轴刻度的平滑步长数值。

    依据 1、2、5 常用工程步进分级，使坐标轴刻度线具有良好的可读性。

    Args:
        span (float): 坐标轴总跨度（最大值 - 最小值）。
        n_ticks (int): 目标刻度标签数量，默认约为 7。

    Returns:
        float: 最优平滑步长。
    """
    if span <= 0:
        return 1.0
    raw_step = span / float(n_ticks)
    magnitude = 10 ** np.floor(np.log10(raw_step))
    norm_step = raw_step / magnitude

    if norm_step <= 1.5:
        nice = 1.0
    elif norm_step <= 3.5:
        nice = 2.0
    elif norm_step <= 7.5:
        nice = 5.0
    else:
        nice = 10.0

    return float(nice * magnitude)


def fmt_value(value: Optional[Union[float, int]],
              fmt_str: str = "{:.2f}",
              none_str: str = "*") -> str:
    """
    将统计指标数值格式化为字符串；若为空值、NaN 或 Inf 则显示占位符（Minitab 标准星号 '*'）。

    Args:
        value (Optional[Union[float, int]]): 待格式化数值。
        fmt_str (str): 浮点格式化模式字符串，默认保留两位小数 "{:.2f}"。
        none_str (str): 空值占位符，默认为 "*"。

    Returns:
        str: 格式化后的显示字符串。
    """
    if value is None:
        return none_str
    try:
        val_float = float(value)
        if np.isnan(val_float) or np.isinf(val_float):
            return none_str
        return fmt_str.format(val_float)
    except (TypeError, ValueError):
        return none_str


def fmt_ppm(value: Optional[Union[float, int]], none_str: str = "*") -> str:
    """
    将 PPM 缺陷率格式化为标准两位小数显示字符串。

    Args:
        value (Optional[Union[float, int]]): PPM 缺陷率数值。
        none_str (str): 空值占位符。

    Returns:
        str: 格式化后的 PPM 字符串。
    """
    if value is None:
        return none_str
    try:
        val_float = float(value)
        if np.isnan(val_float) or np.isinf(val_float):
            return none_str
        return f"{val_float:.2f}"
    except (TypeError, ValueError):
        return none_str


def fmt_tick(val: float, step: float) -> str:
    """
    根据刻度步长自适应格式化轴刻度数值标签，去除多余小数位并消除 '-0.0'。

    Args:
        val (float): 刻度点数值。
        step (float): 当前使用的平滑刻度步长。

    Returns:
        str: 适于图表显示的刻度字符串。
    """
    if abs(val) < 1e-10:
        val = 0.0

    # 若步长为整数且数值也为整数，直接输出整数形式
    if step >= 1.0 and abs(step - round(step)) < 1e-6 and abs(val - round(val)) < 1e-6:
        return str(int(round(val)))

    # 计算步长有效小数位数
    s_step = f"{step:.8f}".rstrip("0")
    decimals = len(s_step.split(".")[1]) if "." in s_step else 0
    decimals = min(max(decimals, 0), 5)
    return f"{val:.{decimals}f}"
