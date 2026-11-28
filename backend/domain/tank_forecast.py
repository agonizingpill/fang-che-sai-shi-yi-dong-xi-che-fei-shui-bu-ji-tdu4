"""回收量回归与 95% 预测上界。

用同工位已签桶样（baseline=True）的 (expected_l, actual_l) 做最小二乘一元线性回归，
对计划用水量 x* 给出回收量预测，并按单侧 95% 预测区间取上界：

    y_hat(x*) = a + b * x*
    上界 = y_hat + t_(0.95, n-2) * s * sqrt(1 + 1/n + (x*-x_mean)^2 / Sxx)

其中 s 为残差标准误。样本不足或计划用水量没有变差（Sxx=0）时无法估计，
调用方应让该单暂缓开洗，而不是凭空给数。
"""
import math

CONFIDENCE = 0.95
MIN_SAMPLES = 3


def _norm_ppf(p):
    """标准正态分位数，Acklam 有理逼近。"""
    if not 0.0 < p < 1.0:
        raise ValueError('分位概率须在 (0,1) 内')
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00)
    plow, phigh = 0.02425, 1 - 0.02425
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
               ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
               ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / \
           (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


def _student_t_ppf(p, df):
    """学生 t 分布分位数，由正态分位数出发做牛顿迭代。"""
    z = _norm_ppf(p)
    # 初值用正态分位数，自由度越大越准；再用 CDF 牛顿修正。
    x = z
    for _ in range(20):
        cdf, pdf = _student_t_cdf_pdf(x, df)
        delta = (cdf - p) / pdf
        x -= delta
        if abs(delta) < 1e-12:
            break
    return x


def _student_t_cdf_pdf(x, df):
    """t 分布的 CDF 与 PDF，CDF 经正则化不完全贝塔函数计算。"""
    h = df / (df + x * x)
    ib = _reg_incomplete_beta(h, df / 2.0, 0.5)
    cdf = 1 - 0.5 * ib if x >= 0 else 0.5 * ib
    log_pdf = math.lgamma((df + 1) / 2.0) - math.lgamma(df / 2.0) \
        - 0.5 * math.log(df * math.pi) - (df + 1) / 2.0 * math.log1p(x * x / df)
    return cdf, math.exp(log_pdf)


def _reg_incomplete_beta(x, a, b):
    """正则化不完全贝塔函数 I_x(a,b)，连分式（数值配方）。"""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1) / (a + b + 2):
        return front * _beta_cf(x, a, b) / a
    return 1 - front * _beta_cf(1 - x, b, a) / b


def _beta_cf(x, a, b, max_iter=200, eps=1e-14):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < 1e-30:
        d = 1e-30
    d = 1.0 / d
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-30:
            d = 1e-30
        c = 1.0 + aa / c
        if abs(c) < 1e-30:
            c = 1e-30
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-30:
            d = 1e-30
        c = 1.0 + aa / c
        if abs(c) < 1e-30:
            c = 1e-30
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


class ForecastError(ValueError):
    """无法据此桶样估计回收上界。"""


def fit_upper_bound(samples, planned_l, confidence=CONFIDENCE):
    """拟合回收量并返回单侧预测上界及可审计的拟合信息。

    samples: 同工位已签桶样，每项含 expected_l 与 actual_l。
    planned_l: 本单计划用水量（水表出水口径，L）。
    """
    points = [(float(s['expected_l']), float(s['actual_l'])) for s in samples]
    n = len(points)
    if n < MIN_SAMPLES:
        raise ForecastError(f'已签桶样不足 {MIN_SAMPLES} 条，无法估计回收上界，暂缓开洗')
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x_mean = sum(xs) / n
    y_mean = sum(ys) / n
    sxx = sum((x - x_mean) ** 2 for x in xs)
    if sxx <= 0:
        raise ForecastError('已签桶样计划用水量没有变差，回归无法估计，暂缓开洗')
    sxy = sum((x - x_mean) * (y - y_mean) for x, y in points)
    slope = sxy / sxx
    intercept = y_mean - slope * x_mean
    residuals = [y - (intercept + slope * x) for x, y in points]
    # n-2 个自由度的残差标准误；退化（完全共线、残差为 0）时以 0 处理。
    sse = sum(r * r for r in residuals)
    std_err = math.sqrt(sse / (n - 2)) if n > 2 else 0.0
    t_crit = _student_t_ppf(confidence, n - 2)
    point = intercept + slope * planned_l
    band = t_crit * std_err * math.sqrt(1 + 1 / n + (planned_l - x_mean) ** 2 / sxx)
    upper = point + band
    if not math.isfinite(upper):
        raise ForecastError('拟合结果非有限值，暂缓开洗')
    return {
        'upper_bound_l': round(max(upper, 0.0), 4),
        'point_estimate_l': round(point, 4),
        'intercept': round(intercept, 6),
        'slope': round(slope, 6),
        'std_err_l': round(std_err, 6),
        't_critical': round(t_crit, 6),
        'sample_size': n,
        'confidence': confidence,
    }
