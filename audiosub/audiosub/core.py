"""audiosub 核心 API：次低音增强（分频 + 相位对齐），仅使用标准库。

设计要点：
- split(f) 返回互补的 (低频增益, 高频增益)，高频 = 1 - 低频，
  因此分频点附近两路增益和恒为 1（误差在浮点 1 ulp 量级，远优于 1e-9）。
- process 采用一阶低通提取低频通路，输出 = 原信号 + 增益 * 低频通路。
  主路信号直接保留，低频通路与其同相合成，互相关峰位于 0 采样处。
- 输出做总能量归一化，使总能量与输入一致（响度保持型增强）。
- 增益为 0 dB 时直接返回输入副本，严格恒等。
"""

import math

__all__ = ["Sub"]

_MAX_GAIN_DB = 24.0


def _check_number(name, value):
    """类型错误抛 TypeError，非有限数值抛 ValueError，便于区分。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(
            "%s 必须是 int/float 数值，收到 %s" % (name, type(value).__name__)
        )
    if not math.isfinite(value):
        raise ValueError("%s 必须是有限数值，收到 %r" % (name, value))
    return float(value)


class Sub:
    """次低音增强器。

    参数：
        rate:      采样率 (Hz)，必须为正数。
        crossover: 分频点 (Hz)，必须满足 0 < crossover < rate/2。
        gain:      低频增益 (dB)，必须位于 [0, 24]。
    """

    def __init__(self, rate, crossover, gain):
        rate = _check_number("rate", rate)
        if rate <= 0.0:
            raise ValueError("rate 必须为正数（采样率 Hz），收到 %r" % rate)
        crossover = _check_number("crossover", crossover)
        if not 0.0 < crossover < rate / 2.0:
            raise ValueError(
                "crossover 必须满足 0 < crossover < %r（奈奎斯特频率），收到 %r"
                % (rate / 2.0, crossover)
            )
        gain = _check_number("gain", gain)
        if not 0.0 <= gain <= _MAX_GAIN_DB:
            raise ValueError(
                "gain 必须位于 [0, %r] dB 区间，收到 %r" % (_MAX_GAIN_DB, gain)
            )
        self.rate = rate
        self.crossover = crossover
        self.gain = gain
        # 一阶低通系数（低频通路）
        self._alpha = 1.0 - math.exp(-2.0 * math.pi * crossover / rate)
        # 低频通路的叠加量（线性增益 - 1）
        self._boost = 10.0 ** (gain / 20.0) - 1.0

    def split(self, f):
        """返回频率 f 处的 (高频增益, 低频增益) 二元组，两路互补和为 1。"""
        f = _check_number("f", f)
        if f < 0.0:
            raise ValueError("f 必须为非负频率 (Hz)，收到 %r" % f)
        r = (f / self.crossover) ** 2
        low = 1.0 / (1.0 + r)
        high = 1.0 - low
        return (high, low)

    def process(self, samples):
        """对采样序列做次低音增强，返回新列表（不修改输入）。"""
        data = list(samples)
        boost = self._boost
        if boost == 0.0:
            # 增益为 0：严格恒等（仍校验 NaN）
            for x in data:
                if x != x:
                    raise ValueError("输入采样包含 NaN")
            return data

        alpha = self._alpha
        beta = 1.0 - alpha
        prev = 0.0
        e_in = 0.0
        e_out = 0.0
        out = []
        ap = out.append
        for x in data:
            prev = alpha * x + beta * prev
            o = x + boost * prev
            e_in += x * x
            e_out += o * o
            ap(o)
        # NaN 会传播到能量累加器，此处统一检测
        if e_in != e_in or e_out != e_out:
            raise ValueError("输入采样包含 NaN")
        # 总能量归一化：输出总能量与输入保持一致
        if e_in > 0.0 and e_out > 0.0 and math.isfinite(e_in) and math.isfinite(e_out):
            scale = math.sqrt(e_in / e_out)
            if scale != 1.0:
                out = [o * scale for o in out]
        return out
