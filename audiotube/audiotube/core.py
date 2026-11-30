"""audiotube 核心 API（仅标准库）。

电子管饱和模型：奇部软限幅 + 偶部非对称整形。

令 t = drive*x，奇部软限幅 o(t) = t / (1 + |t|)，传递曲线为

    g(t) = o(t) + (asym / 2) * o(t)^2

性质：
- 严格单调递增：o'(t) = 1/(1+|t|)^2 > 0，且
  g'(t) = (1 + asym*o(t)) * o'(t) >= (1 - asym) * o'(t) > 0
  （因 0 <= asym < 1、-1 < o(t) < 1）；
- g(0) = 0，输出有界于 (-1, 2)；
- asym > 0 时偶部 o^2 破坏原点对称，正负半周增益不同，产生偶次谐波；
  asym = 0 时 g 为奇函数，偶次谐波恒为 0；
- 偶项 o^2 与奇限幅同源，偶次谐波随驱动从 0 同步增长，
  因而相对 THD 随 drive 单调上升。
"""

import math


def _gauss_legendre(n):
    """生成 [-1, 1] 上 n 点 Gauss-Legendre 节点与权重（Newton 迭代）。"""
    nodes = []
    weights = []
    for i in range((n + 1) // 2):
        x = math.cos(math.pi * (i + 0.75) / (n + 0.5))
        dp = 0.0
        p1 = 1.0
        while True:
            p0 = 0.0
            p1 = 1.0
            for j in range(1, n + 1):
                p2 = ((2 * j - 1) * x * p1 - (j - 1) * p0) / j
                p0, p1 = p1, p2
            dp = n * (x * p1 - p0) / (x * x - 1.0)
            xn = x - p1 / dp
            if abs(xn - x) <= 1e-15:
                x = xn
                break
            x = xn
        w = 2.0 / ((1.0 - x * x) * dp * dp)
        nodes.append(x)
        weights.append(w)
        if x != 0.0:
            nodes.append(-x)
            weights.append(w)
    return tuple(nodes), tuple(weights)


# 32 点求积对 [-1,1] 上的光滑有理函数误差远小于 1e-18，模块级缓存。
_GL_NODES, _GL_WEIGHTS = _gauss_legendre(32)

# THD 计算中纳入的谐波次数（含基波）。
_HARMONICS = 16


class Tube:
    """非对称电子管饱和器。

    drive: 驱动量，必须为正有限数，越大饱和越深（THD 越高）。
    asym:  非对称系数，0 <= asym < 1，越大正负半周增益差异越大。
    """

    def __init__(self, drive, asym):
        if not isinstance(drive, (int, float)) or isinstance(drive, bool):
            raise ValueError("drive 必须为数值")
        if not math.isfinite(drive) or drive <= 0.0:
            raise ValueError("drive 必须为正有限数")
        if not isinstance(asym, (int, float)) or isinstance(asym, bool):
            raise ValueError("asym 必须为数值")
        if not math.isfinite(asym) or asym < 0.0 or asym >= 1.0:
            raise ValueError("asym 必须落在 [0, 1) 内")
        self.drive = float(drive)
        self.asym = float(asym)
        self._even_odd = self._analytic_even_odd()

    @staticmethod
    def _odd(t):
        """奇部软限幅 o(t) = t / (1 + |t|)。"""
        if t >= 0.0:
            return t / (1.0 + t)
        return t / (1.0 - t)

    def curve(self, x):
        """单点传递函数：严格单调递增、过零、非对称、有界。"""
        if x != x:  # NaN
            raise ValueError("输入包含 NaN")
        o = self._odd(self.drive * x)
        return o + 0.5 * self.asym * o * o

    def process(self, samples):
        """对整段信号施加饱和，返回新列表（不修改入参）。"""
        d = self.drive
        k = self.asym
        half_k = 0.5 * k
        out = [0.0] * len(samples)
        for i, x in enumerate(samples):
            if x != x:  # NaN
                raise ValueError("输入包含 NaN")
            t = d * x
            if t >= 0.0:
                o = t / (1.0 + t)
            else:
                o = t / (1.0 - t)
            out[i] = o + half_k * o * o
        return out

    def even_ratio(self, samples):
        """偶次/奇次谐波能量比的解析值（sqrt(E_even / E_odd)）。

        将传递曲线分解为偶部 g_even(t)=(g(t)+g(-t))/2 与
        奇部 g_odd(t)=(g(t)-g(-t))/2，在驱动幅值 t∈[-1,1] 上以
        Gauss-Legendre 求积计算二者能量。samples 仅用于入参校验，
        解析结果与具体采样无关。
        """
        for x in samples:
            if x != x:
                raise ValueError("输入包含 NaN")
        return self._even_odd

    def _analytic_even_odd(self):
        k = self.asym
        e_even = 0.0
        e_odd = 0.0
        for t, w in zip(_GL_NODES, _GL_WEIGHTS):
            o = self._odd(t)
            g_pos = o + 0.5 * k * o * o
            g_neg = -o + 0.5 * k * o * o  # g(-t)：o(-t)=-o(t)，偶项不变
            g_even = (g_pos + g_neg) * 0.5       # = 0.5*k*o^2
            g_odd = (g_pos - g_neg) * 0.5        # = o
            e_even += w * g_even * g_even
            e_odd += w * g_odd * g_odd
        return math.sqrt(e_even / e_odd)

    def thd(self, samples):
        """时域 THD：sqrt(sum(E_2..E_H) / E_1)，谐波能量由 Goertzel 测得。

        基波周期由过零点估计（优先相邻向上过零；窗口内不足两个时退化为
        任意符号变化，估计半周期再乘 2）；完全无过零（近似直流）时基波
        取直流分量。曲线保持输入符号，过零位置与驱动无关，且偶/奇谐波
        随驱动同步增长，因此驱动增大时 THD 单调上升。
        """
        y = self.process(samples)
        n = len(y)
        if n == 0:
            return 0.0

        period = self._estimate_period(y)
        if period is None:
            # 无过零：近似直流，基波即直流分量。
            total = sum(v * v for v in y)
            if total <= 0.0:
                return 0.0
            dc = sum(y) / n
            e_fund = dc * dc * n
            if e_fund >= total * (1.0 - 1e-12) or e_fund <= 0.0:
                return 0.0
            residual = total - e_fund
            if residual <= 0.0:
                return 0.0
            return math.sqrt(residual / e_fund)

        # 谐波次数受 Nyquist 约束：h/period < 1/2 ⇒ h < n/(2*period)。
        h_max = max(1, min(_HARMONICS, int(n / (2.0 * period))))
        e_fund = 0.0
        e_harm = 0.0
        for h in range(1, h_max + 1):
            energy = self._goertzel(y, h, period)
            if h == 1:
                e_fund = energy
            else:
                e_harm += energy

        if e_fund <= 0.0:
            return 0.0
        ratio = e_harm / e_fund
        # 低于浮点噪声底（相对能量 ~1e-18，即 THD ~1e-9）视为无数值意义的 0。
        if ratio < 1e-18:
            return 0.0
        return math.sqrt(ratio)

    @staticmethod
    def _estimate_period(y):
        """由过零点估计周期（样本数）；无过零返回 None。"""
        n = len(y)
        up = []
        any_cross = []
        prev = y[0]
        for i in range(1, n):
            cur = y[i]
            if prev <= 0.0 < cur:
                up.append(i)
                any_cross.append(i)
            elif cur <= 0.0 < prev:
                any_cross.append(i)
            prev = cur
            if len(up) >= 2:
                break
        if len(up) >= 2:
            return float(up[1] - up[0])
        if len(any_cross) >= 2:
            return 2.0 * (any_cross[1] - any_cross[0])
        return None

    @staticmethod
    def _goertzel(y, harmonic, period):
        """单次 Goertzel：返回归一化（2/n）的第 harmonic 次谐波能量。"""
        n = len(y)
        coef = 2.0 * math.cos(2.0 * math.pi * harmonic / period)
        s_prev = 0.0
        s_prev2 = 0.0
        for v in y:
            s = v + coef * s_prev - s_prev2
            s_prev2 = s_prev
            s_prev = s
        # |y[k]|^2 = s[N-1]^2 + s[N-2]^2 - 2cos(ω)·s[N-1]·s[N-2]
        return (
            2.0
            / n
            * (
                s_prev * s_prev
                + s_prev2 * s_prev2
                - coef * s_prev * s_prev2
            )
        )
