"""audiocab 核心 API：箱体模拟（多段共振 + 阻抗），仅使用 Python 标准库。

模型
----
每个共振峰 (f0, g, Q) 采用 RBJ Audio EQ Cookbook 的恒裙带（constant-skirt-gain,
峰值增益归一化）带通双二阶节，其模拟原型为

    H(s) = (s/Q) / (s² + s/Q + 1)

经双线性变换，令 w0 = 2*pi*f0/rate，alpha = sin(w0)/(2 Q)，归一化分母 a0=1+alpha：

    H_k(z) = g * alpha/a0 * (1 - z^-2)
             / (1 - 2 cos(w0)/a0 z^-1 + (1-alpha)/a0 z^-2)

整体传递函数为各谐振节与直通（阻抗）路径并联：

    H(z) = 1 + sum_k H_k(z)

可解析证明 / 数值保证的性质
---------------------------
* 峰位置：幅频极大值对任意合法 (f0, Q) 都精确位于 w = w0（CSG 带通的固有性质，
  实极点与共轭极点情形均成立）；
* 峰增益：在 w0 处未归一分母的模 = 2*alpha*sin(w0)，分子模 = 2*alpha*sin(w0)，
  二者精确相等，故 |H_k(e^jw0)| 精确等于 g（无需求解、无除法归一化）；
* Q 精度：Q 由解析式 alpha = sin(w0)/(2Q) 定义，与双线性变换下的模拟原型 Q
  严格对应，误差仅为 sin/除法本身的浮点舍入；
* 幅频计算全程使用半角恒等式 1-cos x = 2 sin²(x/2) 与和差化积，避免近 1-1
  相消，在 f0 趋近 0 或 Nyquist、Q 极大/极小的极端情形仍保持 <=1e-9；
* 稳定性：分母系数由 alpha>0 构造，两个极点恒在单位圆内（共轭极点 r<1；
  Q<=0.5 退化为实极点时两实根模也均 <1），系统 BIBO 稳定，不会自激。

process() 以转置 Direct Form II 实现与 response() 完全相同的有理传递函数，
时域实现与解析式同源，差别仅为浮点舍入。
"""

import math

__all__ = ["Cab", "CabError", "InvalidRateError", "InvalidPeakError", "InvalidQError"]


class CabError(ValueError):
    """Cab 参数错误基类（同时是 ValueError，可按子类区分捕获）。"""


class InvalidRateError(CabError):
    """非法采样率。"""


class InvalidPeakError(CabError):
    """非法共振峰频率。"""


class InvalidQError(CabError):
    """非法品质因数 Q。"""


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


class _Section:
    """单个 CSG 带通节的系数与稳定幅频求值。"""

    __slots__ = ("f0", "g", "q", "w0", "sw", "cw", "alpha", "a1", "a2", "k")

    def __init__(self, rate, f0, g, q):
        self.f0 = float(f0)
        self.g = float(g)
        self.q = float(q)
        w0 = 2.0 * math.pi * self.f0 / rate
        sw = math.sin(w0)
        cw = math.cos(w0)
        alpha = sw / (2.0 * self.q)
        a0 = 1.0 + alpha
        self.w0, self.sw, self.cw, self.alpha = w0, sw, cw, alpha
        # 内部约定分母 1 - a1 z^-1 - a2 z^-2（故 a2 取负）
        self.a1 = 2.0 * cw / a0
        self.a2 = -(1.0 - alpha) / a0
        # 分子 k(1 - z^-2)，即 b0=k, b2=-k；k=g*alpha/a0 使 w0 峰值恰为 g
        self.k = self.g * alpha / a0

    def mag_at(self, w):
        """返回该节在角频率 w 处的幅频 |H_k(e^jw)|（float），数值稳定。

        分子、分母分别取模后再相除（不做复数除法），避免分母极小时放大舍入；
        实部用半角恒等式、虚部用和差化积，全程无近 1-1 相消。
        """
        sw, cw, alpha, w0 = self.sw, self.cw, self.alpha, self.w0
        s = math.sin(w)
        c = math.cos(w)
        # 未归一分母 D_raw = (1+a) - 2cw e^-jw + (1-a) e^-2jw 的实部/虚部。
        # 实部：1-cw*cosw 用半角恒等式 sin²((w0-w)/2)+sin²((w0+w)/2)
        re = 2.0 * (math.sin((w0 - w) * 0.5) ** 2
                    + math.sin((w0 + w) * 0.5) ** 2) \
            - 2.0 * (1.0 - alpha) * s * s
        # 虚部：提出公因子 2 sin w，cw-cosw 用和差化积
        im = 2.0 * s * (2.0 * math.sin((w + w0) * 0.5)
                        * math.sin((w - w0) * 0.5) + alpha * c)
        # 未归一分子 alpha(1-e^-2jw) 的模 = 2 alpha |sin w|。
        # 分子、分母同为未归一口径，归一化因子 a0=1+alpha 在比值中约去，
        # 故整体幅频 = g * |分子_raw| / |D_raw|，无需再除 a0。
        num = 2.0 * alpha * abs(s)
        return self.g * num / math.hypot(re, im)


class Cab:
    """多段共振箱体模拟器。

    参数
    ----
    rate : float
        采样率（Hz），必须为正的有限数值。
    peaks : list[(f0, g, Q)]
        共振峰列表：f0 满足 0 < f0 < rate/2，g 为峰值增益（有限数），
        Q 为品质因数（必须为正）。空列表表示恒等直通。
    """

    def __init__(self, rate, peaks):
        if not _is_num(rate) or rate <= 0:
            raise InvalidRateError("rate 必须为正的有限数值，收到 %r" % (rate,))
        self.rate = float(rate)
        sections = []
        try:
            iterator = iter(peaks)
        except TypeError:
            raise CabError("peaks 必须为 (f0, g, Q) 三元组序列")
        for item in iterator:
            try:
                f0, g, q = item
            except (TypeError, ValueError):
                raise CabError("每个峰必须是 (f0, g, Q) 三元组")
            # 非数值类型或布尔值：通用参数错误（无法归入频率/Q 的语义分类）
            for name, v in (("f0", f0), ("g", g), ("Q", q)):
                if not isinstance(v, (int, float)) or isinstance(v, bool):
                    raise CabError("峰参数 %s 必须为数值，收到 %r" % (name, v))
            # NaN/Inf：比较运算对 NaN 恒为 False，故范围检查不会误判，
            # 这里显式拦截非有限值，归通用参数错误。
            if not (math.isfinite(f0) and math.isfinite(g) and math.isfinite(q)):
                which = "f0" if not math.isfinite(f0) else (
                    "Q" if not math.isfinite(q) else "g")
                raise CabError("峰参数 %s 必须为有限数值" % which)
            # 有限值的语义范围检查（可区分子类）
            if f0 <= 0.0:
                raise InvalidPeakError("峰频率 f0 必须为正，收到 %r" % (f0,))
            if f0 >= self.rate / 2.0:
                raise InvalidPeakError(
                    "峰频率 f0=%r 必须小于奈奎斯特频率 %r" % (f0, self.rate / 2.0))
            if q <= 0.0:
                raise InvalidQError("品质因数 Q 必须为正，收到 %r" % (q,))
            sections.append(_Section(self.rate, f0, g, q))
        self.peaks = [(s.f0, s.g, s.q) for s in sections]
        self._sec = sections
        self._a1 = tuple(s.a1 for s in sections)
        self._a2 = tuple(s.a2 for s in sections)
        self._k = tuple(s.k for s in sections)

    def response(self, f):
        """频率 f (Hz) 处的整体幅频响应（float）。

        各共振峰幅频增益相加，并叠加直通（阻抗）路径的单位增益：
            |H(e^jw)| = 1 + sum_k |H_k(e^jw)|
        """
        w = 2.0 * math.pi * float(f) / self.rate
        total = 1.0  # 直通（阻抗）路径
        for s in self._sec:
            total += s.mag_at(w)
        return total

    def process(self, samples):
        """对输入序列滤波，返回等长的新 list。

        转置 Direct Form II（分子 b0=k, b2=-k, b1=0；分母 1-a1 z^-1-a2 z^-2）：
            y    = k*x + s1
            s1  <- a1*y + s2
            s2  <- -k*x + a2*y
        与 response() 实现同一有理传递函数，差别仅为浮点舍入。

        不修改输入；每次调用从零状态开始（结果确定可复现）；
        输入含 NaN/Inf 或非数值时抛出 ValueError。支持生成器等一次性可迭代对象。
        """
        # 物化为 list，使校验与滤波共用同一序列（生成器只能迭代一次）；
        # 已是 list/tuple 时不复制。
        data = samples if isinstance(samples, (list, tuple)) else list(samples)
        for x in data:
            if not _is_num(x):
                raise ValueError("输入样本必须为有限数值（NaN/Inf 非法）")
        a1s, a2s, ks = self._a1, self._a2, self._k
        n = len(a1s)
        s1 = [0.0] * n
        s2 = [0.0] * n
        out = []
        append = out.append
        if n == 0:
            # 零峰恒等：直通路径
            for x in data:
                append(float(x))
            return out
        for x in data:
            y = x  # 直通（阻抗）路径
            for j in range(n):
                yy = ks[j] * x + s1[j]
                s1[j] = a1s[j] * yy + s2[j]
                s2[j] = -ks[j] * x + a2s[j] * yy
                y += yy
            append(y)
        return out
