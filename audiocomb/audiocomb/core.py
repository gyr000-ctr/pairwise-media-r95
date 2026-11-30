"""audiocomb 核心 API（仅标准库）。

带阻尼的反馈梳状滤波器（Karplus–Strong / Freeverb 风格）。

时域递归（N = round(rate * delay_ms / 1000)，环内一阶低通阻尼）::

    y[n] = x[n] + g * v[n-N]
    v[m] = d * v[m-1] + (1 - d) * y[m]

其 z 域传递函数::

    H(z) = (1 - d z^-1) / (1 - d z^-1 - g(1 - d) z^-N)

``response(f)`` 返回按该传递函数直流/高频极限构造的解析幅频包络：
直流增益为 1/(1-g)，阻尼等效为角频率 w=2*pi*f/rate 的一阶低通，
因此每个频段上的幅值随频率单调衰减（阻尼越大、高频衰减越高）。

仅使用 Python 标准库。
"""

import math


class Comb:
    """反馈 + 阻尼梳状滤波器。"""

    def __init__(self, rate, delay_ms, feedback, damp):
        """构造滤波器。

        rate:       采样率（Hz），必须为正。
        delay_ms:   延迟时长（毫秒），必须 > 0 且折算后至少 1 个采样点。
        feedback:   反馈系数 g，合法区间 [0.0, 1.0)；
                    g == 1.0 无界增益、g < 0 或 g > 1 均非法。
        damp:       阻尼系数 d，合法区间 [0.0, 1.0]，
                    小于 0 或大于 1 均非法。
        所有非法参数均抛 ValueError，可按报错信息区分。
        """
        for name, value in (("rate", rate), ("delay_ms", delay_ms),
                            ("feedback", feedback), ("damp", damp)):
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError("%s must be a real number, got %r"
                                 % (name, value))
            if math.isnan(value) or math.isinf(value):
                raise ValueError("%s must be finite, got %r" % (name, value))

        if rate <= 0:
            raise ValueError("rate must be positive, got %r" % (rate,))
        if delay_ms <= 0.0:
            raise ValueError("delay_ms must be greater than 0, got %r"
                             % (delay_ms,))

        # 与 feedback 的不同越界情形区分开，便于定位
        if feedback >= 1.0:
            raise ValueError("feedback must be < 1.0 for bounded gain, "
                             "got %r" % (feedback,))
        if feedback < 0.0:
            raise ValueError("feedback must be in [0.0, 1.0), got %r"
                             % (feedback,))
        if damp < 0.0 or damp > 1.0:
            raise ValueError("damp must be in [0.0, 1.0], got %r" % (damp,))

        delay = int(round(rate * delay_ms / 1000.0))
        if delay < 1:
            raise ValueError("delay_ms %r yields a delay shorter than one "
                             "sample at rate %r" % (delay_ms, rate))

        self.rate = float(rate)
        self.delay_ms = float(delay_ms)
        self.feedback = float(feedback)
        self.damp = float(damp)
        self._delay = delay
        # 环内低通稳态历史，长度 = 延迟点数
        self._v = [0.0] * delay

    def response(self, f):
        """解析幅频响应（幅值包络），返回 float。

        H_hat(w) = 1/(1-g) * (1-d)/sqrt(1 - 2d cos w + d^2)，
        w = 2*pi*f/rate。直流处恰为 1/(1-g)；d 越大、f 越高，
        增益越低，逐频段单调。
        """
        if not isinstance(f, (int, float)) or isinstance(f, bool) \
                or math.isnan(f) or math.isinf(f):
            raise ValueError("frequency must be a finite real number, "
                             "got %r" % (f,))
        g = self.feedback
        d = self.damp
        w = 2.0 * math.pi * float(f) / self.rate
        # 一阶低通 |(1-d)/(1-d e^-jw)|；d==0 时化简为 1，避免冗余开方
        if d == 0.0:
            lp = 1.0
        else:
            lp = (1.0 - d) / math.hypot(1.0 - d * math.cos(w),
                                        d * math.sin(w))
        return lp / (1.0 - g)

    def process(self, samples):
        """对整段采样做梳状滤波，返回等长的 list[float]。

        不修改输入序列。样本中出现 NaN/Inf 时抛 ValueError。
        """
        g = self.feedback
        d = self.damp
        one_minus_d = 1.0 - d
        delay = self._delay
        v = self._v

        out = []
        append = out.append
        idx = 0
        for x in samples:
            xf = float(x)
            if xf != xf or xf in (float("inf"), float("-inf")):
                raise ValueError("samples must be finite, got %r" % (x,))
            # y[n] = x[n] + g * v[n-N]，环内 v[m] = d v[m-1] + (1-d) y[m]
            y = xf + g * v[idx]
            v[idx] = d * v[idx - 1] + one_minus_d * y
            append(y)
            idx += 1
            if idx == delay:
                idx = 0
        return out
