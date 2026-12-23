"""StatForge — spc_capability."""

import math
from typing import Dict, Any, Optional, Tuple, Union
import numpy as np
from scipy import stats


def _d2(n: int) -> float:
    """
    获取或计算统计过程控制中的 d2 常数（极差无偏估计修正系数）。

    对于 Minitab 默认的单值连续观测（span=2），严格采用标准常数 1.128379167。
    对于其他子组样本量，利用伽马分布数值积分公式进行高精度计算。

    Args:
        n (int): 移动极差的跨度区间（子组大小），必须大于等于 2。

    Returns:
        float: d2 修正系数值。

    Raises:
        ValueError: 当 n < 2 时抛出异常。
    """
    if n < 2:
        raise ValueError("子组样本量 n 必须大于等于 2。")

    # Minitab 常用标准常数高精度硬编码查找表（确保与商业软件精度完全一致）
    d2_table: Dict[int, float] = {
        2: 1.128379167,
        3: 1.692568751,
        4: 2.058751375,
        5: 2.325928947,
        6: 2.534413155,
        7: 2.704356885,
        8: 2.847201389,
        9: 2.970026244,
        10: 3.077505193,
    }
    if n in d2_table:
        return d2_table[n]

    # 对于 n > 10 的场景，采用数值积分公式精确逼近
    # d2(n) = integral_{-inf}^{inf} [ 1 - (1 - Phi(x))^n - Phi(x)^n ] dx
    from scipy.integrate import quad
    def integrand(x: float) -> float:
        phi_x = stats.norm.cdf(x)
        return 1.0 - (1.0 - phi_x) ** n - phi_x ** n

    result, _ = quad(integrand, -10.0, 10.0)
    return float(result)


def _c4(n: int) -> float:
    """
    计算样本标准差无偏估计修正系数 c4(n)。

    公式为: c4(n) = sqrt(2 / (n - 1)) * Gamma(n / 2) / Gamma((n - 1) / 2)。

    Args:
        n (int): 样本容量大小，必须大于等于 2。

    Returns:
        float: c4 修正系数值。

    Raises:
        ValueError: 当 n < 2 时抛出异常。
    """
    if n < 2:
        raise ValueError("样本容量 n 必须大于等于 2。")
    try:
        ln_gamma_n2 = math.lgamma(n / 2.0)
        ln_gamma_n12 = math.lgamma((n - 1) / 2.0)
        c4_val = math.sqrt(2.0 / (n - 1.0)) * math.exp(ln_gamma_n2 - ln_gamma_n12)
        return float(c4_val)
    except OverflowError:
        # 当样本容量极大时，c4 逼近 1.0 - 1.0 / (4 * (n - 1))
        return float(1.0 - 1.0 / (4.0 * (n - 1)))


def compute_overall_std(data: np.ndarray) -> float:
    """
    计算总体样本标准差（Overall Standard Deviation，ddof=1）。

    公式: sigma_overall = sqrt( sum((x_i - mean)^2) / (n - 1) )。

    Args:
        data (np.ndarray): 一维数值型 NumPy 数组。

    Returns:
        float: 总体标准差。
    """
    data = np.asarray(data, dtype=float)
    if len(data) < 2:
        return 0.0
    return float(np.std(data, ddof=1))


def compute_within_std(data: np.ndarray,
                       method: str = "moving_range",
                       span: int = 2) -> Tuple[float, str]:
    """
    估算组内变异标准差（Within Standard Deviation）。

    支持四种过程能力方差估计机制：
    1. 'moving_range': 移动极差均值法（Minitab 单值观测默认选项），公式: MR_bar / d2(span)。
    2. 'pooled': 合并标准差无偏估计（针对多组/单组整批使用 c4 修正），公式: s / c4(n)。
    3. 'mssd': 连续差均方根法（Mean Squared Successive Differences），公式: sqrt(MSSD / 2)。
    4. 'subgroup_total': 子组大小等同数据量模式（整个样本容量 N 作为一个单一大子组），
       公式: s（样本标准差，与总体标准差公式一致），此时 StDev(Within) = StDev(Overall)，
       从而使 Cp = Pp, Cpk = Ppk, 理论 PPM 完全一致。

    Args:
        data (np.ndarray): 一维连续数值数组。
        method (str): 估算算法名称，支持 'moving_range', 'pooled', 'mssd', 'subgroup_total'。
        span (int): 移动极差跨度，单值数据默认取 2。

    Returns:
        Tuple[float, str]: (组内标准差估算值, 算法详细说明文本)。

    Raises:
        ValueError: 当传入未知算法名称时抛出。
    """
    data = np.asarray(data, dtype=float)
    n = len(data)
    if n < 2:
        return 0.0, "样本量不足"

    method_clean = method.strip().lower()

    if method_clean == "pooled":
        # 合并标准差无偏估计法
        s = float(np.std(data, ddof=1))
        c4_val = _c4(n)
        sigma_within = s / c4_val
        desc = f"Pooled Standard Deviation (c4 unbiasing: n={n}, c4={c4_val:.4f})"

    elif method_clean == "moving_range":
        # MR_bar / d2 移动极差法
        mr = np.ptp(np.lib.stride_tricks.sliding_window_view(data, span), axis=1)
        mr_bar = float(np.mean(mr))
        d2_val = _d2(span)
        sigma_within = mr_bar / d2_val
        desc = f"Average Moving Range method: MR_bar={mr_bar:.6f} / d2({span})={d2_val:.4f}"

    elif method_clean == "mssd":
        # 连续差均方根法
        diffs = np.diff(data)
        mssd = float(np.mean(diffs ** 2))
        sigma_within = float(np.sqrt(mssd / 2.0))
        desc = f"MSSD method: sqrt(MSSD/2)={sigma_within:.7f}"

    elif method_clean in ("subgroup_total", "subgroup_n", "overall", "total"):
        # 子组大小等同数据量模式 (Subgroup Size = N)
        # 将全部 N 个测量点作为单一子组，此时组内变异与总体变异数学定义完全一致
        # 不施加 c4 修正，使得 Within StDev = Overall StDev = s，从而推导出 Cp ≡ Pp, Cpk ≡ Ppk
        s = float(np.std(data, ddof=1))
        sigma_within = s
        desc = f"Subgroup size = N ({n}) method: sigma_within=s={sigma_within:.7f} (Cp=Pp, Cpk=Ppk)"

    else:
        raise ValueError(f"未知的 within-method: '{method}'，支持 'moving_range', 'pooled', 'mssd', 'subgroup_total'")

    return float(sigma_within), desc


def compute_capability_indices(mean: float,
                               sigma_overall: float,
                               sigma_within: float,
                               lsl: Optional[float] = None,
                               usl: Optional[float] = None,
                               target: Optional[float] = None) -> Dict[str, Optional[float]]:
    """
    计算全套过程能力与性能指数。

    包含:
    - 整体性能能力: Pp, PPL, PPU, Ppk
    - 组内潜在能力: Cp, CPL, CPU, Cpk
    - 田口能力指数: Cpm（当提供 Target 时计算）

    Args:
        mean (float): 样本算术均值。
        sigma_overall (float): 总体样本标准差。
        sigma_within (float): 组内估算标准差。
        lsl (Optional[float]): 规格下限（Lower Specification Limit）。
        usl (Optional[float]): 规格上限（Upper Specification Limit）。
        target (Optional[float]): 设计目标值（Target Value）。

    Returns:
        Dict[str, Optional[float]]: 各项指数计算字典（无规格限项返回 None）。
    """
    result: Dict[str, Optional[float]] = {
        "Pp": None, "PPL": None, "PPU": None, "Ppk": None,
        "Cp": None, "CPL": None, "CPU": None, "Cpk": None,
        "Cpm": None,
    }

    # 若上下限均未指定，无法计算能力指数
    if lsl is None and usl is None:
        return result

    # 1. 计算整体能力指数 (Pp, PPL, PPU, Ppk)
    if sigma_overall is not None and not np.isnan(sigma_overall) and sigma_overall > 0:
        ppl = (mean - lsl) / (3.0 * sigma_overall) if lsl is not None else None
        ppu = (usl - mean) / (3.0 * sigma_overall) if usl is not None else None

        result["PPL"] = float(ppl) if ppl is not None else None
        result["PPU"] = float(ppu) if ppu is not None else None

        if ppl is not None and ppu is not None:
            result["Pp"] = float((usl - lsl) / (6.0 * sigma_overall))
            result["Ppk"] = float(min(ppl, ppu))
        elif ppl is not None:
            result["Ppk"] = float(ppl)
        elif ppu is not None:
            result["Ppk"] = float(ppu)

        # Cpm (Taguchi capability index)
        if target is not None and lsl is not None and usl is not None:
            sigma_tau = math.sqrt(sigma_overall ** 2 + (mean - target) ** 2)
            if sigma_tau > 0:
                result["Cpm"] = float((usl - lsl) / (6.0 * sigma_tau))

    # 2. 计算组内潜在能力指数 (Cp, CPL, CPU, Cpk)
    if sigma_within is not None and not np.isnan(sigma_within) and sigma_within > 0:
        cpl = (mean - lsl) / (3.0 * sigma_within) if lsl is not None else None
        cpu = (usl - mean) / (3.0 * sigma_within) if usl is not None else None

        result["CPL"] = float(cpl) if cpl is not None else None
        result["CPU"] = float(cpu) if cpu is not None else None

        if cpl is not None and cpu is not None:
            result["Cp"] = float((usl - lsl) / (6.0 * sigma_within))
            result["Cpk"] = float(min(cpl, cpu))
        elif cpl is not None:
            result["Cpk"] = float(cpl)
        elif cpu is not None:
            result["Cpk"] = float(cpu)

    return result


def compute_ppm(mean: float,
                sigma: float,
                lsl: Optional[float] = None,
                usl: Optional[float] = None) -> Dict[str, float]:
    """
    基于正态分布理论模型计算百万分之缺陷数 (Parts Per Million, PPM)。

    Args:
        mean (float): 过程均值。
        sigma (float): 对应的过程标准差（总体或组内）。
        lsl (Optional[float]): 规格下限。
        usl (Optional[float]): 规格上限。

    Returns:
        Dict[str, float]: 包含 'ppm_below', 'ppm_above', 'ppm_total' 的字典。
    """
    res: Dict[str, float] = {"ppm_below": 0.0, "ppm_above": 0.0, "ppm_total": 0.0}
    if sigma is None or np.isnan(sigma) or sigma <= 0:
        return res

    if lsl is not None and not np.isnan(lsl):
        z_lsl = (lsl - mean) / sigma
        p_below = float(stats.norm.cdf(z_lsl))
        res["ppm_below"] = float(p_below * 1e6)

    if usl is not None and not np.isnan(usl):
        z_usl = (usl - mean) / sigma
        p_above = float(stats.norm.sf(z_usl))
        res["ppm_above"] = float(p_above * 1e6)

    res["ppm_total"] = float(res["ppm_below"] + res["ppm_above"])
    return res


def compute_observed_ppm(data: np.ndarray,
                         lsl: Optional[float] = None,
                         usl: Optional[float] = None) -> Dict[str, float]:
    """
    计算实测观测 PPM 缺陷率（根据实际样本超出规格限的比例统计）。

    Args:
        data (np.ndarray): 一维实测数据数组。
        lsl (Optional[float]): 规格下限。
        usl (Optional[float]): 规格上限。

    Returns:
        Dict[str, float]: 包含实测 'ppm_below', 'ppm_above', 'ppm_total' 的字典。
    """
    data = np.asarray(data, dtype=float)
    n = len(data)
    res: Dict[str, float] = {"ppm_below": 0.0, "ppm_above": 0.0, "ppm_total": 0.0}
    if n == 0:
        return res

    n_below = int(np.sum(data < lsl)) if (lsl is not None and not np.isnan(lsl)) else 0
    n_above = int(np.sum(data > usl)) if (usl is not None and not np.isnan(usl)) else 0

    res["ppm_below"] = float(n_below / n * 1e6)
    res["ppm_above"] = float(n_above / n * 1e6)
    res["ppm_total"] = float((n_below + n_above) / n * 1e6)
    return res


def full_analysis(data: Union[np.ndarray, list],
                  lsl: Optional[float] = None,
                  usl: Optional[float] = None,
                  target: Optional[float] = None,
                  within_method: str = "moving_range",
                  verbose: bool = False) -> Dict[str, Any]:
    """
    执行全流程过程能力分析综合计算。

    整合样本均值、总体标准差、组内标准差、各项能力指数及实测/理论 PPM，并打包为标准字典。

    Args:
        data (Union[np.ndarray, list]): 原始数值测量序列。
        lsl (Optional[float]): 规格下限。
        usl (Optional[float]): 规格上限。
        target (Optional[float]): 目标规格中心值。
        within_method (str): 组内方差估计算法 ('moving_range', 'pooled', 'mssd', 'subgroup_total')。
        verbose (bool): 是否向控制台打印格式化报告摘要。

    Returns:
        Dict[str, Any]: 包含所有统计指标与原始数据的完整结果字典。

    Raises:
        ValueError: 样本量少于 2 时抛出。
    """
    # 转换为一维浮点数组并过滤空值与无效值
    data_arr = np.asarray(data, dtype=float)
    data_arr = data_arr[~np.isnan(data_arr) & ~np.isinf(data_arr)]
    n = len(data_arr)

    if n < 2:
        raise ValueError(f"有效数据样本量不足（N={n}），至少需要 2 个数值点方可进行过程能力分析。")

    # 规格清洗
    if lsl is not None and (np.isnan(lsl) or np.isinf(lsl)):
        lsl = None
    if usl is not None and (np.isnan(usl) or np.isinf(usl)):
        usl = None
    if target is not None and (np.isnan(target) or np.isinf(target)):
        target = None

    mean_val = float(np.mean(data_arr))
    sigma_overall = compute_overall_std(data_arr)
    sigma_within, within_desc = compute_within_std(data_arr, method=within_method)

    indices = compute_capability_indices(
        mean=mean_val,
        sigma_overall=sigma_overall,
        sigma_within=sigma_within,
        lsl=lsl,
        usl=usl,
        target=target,
    )

    ppm_obs = compute_observed_ppm(data_arr, lsl, usl)
    ppm_ov  = compute_ppm(mean_val, sigma_overall, lsl, usl)
    ppm_wi  = compute_ppm(mean_val, sigma_within, lsl, usl)

    # 打包综合结果
    results: Dict[str, Any] = {
        "n": n,
        "mean": mean_val,
        "sigma_overall": sigma_overall,
        "sigma_within": sigma_within,
        "within_method_desc": within_desc,
        "lsl": lsl,
        "usl": usl,
        "target": target,
        "ppm_observed": ppm_obs,
        "ppm_overall": ppm_ov,
        "ppm_within": ppm_wi,
        # 兼容风格 2 专有平铺键名
        "ppm_observed_below": ppm_obs["ppm_below"],
        "ppm_observed_above": ppm_obs["ppm_above"],
        "ppm_observed_total": ppm_obs["ppm_total"],
        "ppm_overall_below": ppm_ov["ppm_below"],
        "ppm_overall_above": ppm_ov["ppm_above"],
        "ppm_overall_total": ppm_ov["ppm_total"],
        "ppm_within_below": ppm_wi["ppm_below"],
        "ppm_within_above": ppm_wi["ppm_above"],
        "ppm_within_total": ppm_wi["ppm_total"],
        "data": data_arr,
        **indices,
    }

    if verbose:
        def _f(v: Optional[float], fmt: str = "{:.4f}") -> str:
            return fmt.format(v) if v is not None else "*"

        print("\n[Capability Analysis Summary]")
        print(f"  N              = {n}")
        print(f"  Mean           = {mean_val:.6f}")
        print(f"  StDev(Overall) = {sigma_overall:.6f}")
        print(f"  StDev(Within)  = {sigma_within:.7f}")
        print(f"  Within Method  = {within_desc}")
        print(f"  Pp={_f(indices['Pp'])}  Ppk={_f(indices['Ppk'])}  Cp={_f(indices['Cp'])}  Cpk={_f(indices['Cpk'])}")

    return results
