"""audiodoppler 核心 API（仅标准库）。

约定（一维沿视线方向）：
- 径向速度取"远离为正、靠近为负"。
- 经典多普勒频率比（同时含观察者与声源速度）：

      f'/f = (c + vo·cosθ) / (c - vs·cosθ)

  其中 vs 为声源径向速度、vo 为观察者径向速度、cosθ 为速度与视线夹角
  的余弦。vo = 0 时退化为题面约束 c/(c + v·cosθ) 的符号约定形式
  c/(c - vs·cosθ)：靠近（vs<0）频率升高，远离（vs>0）频率降低。
- 当分母不大于 0（速度达到/超过声速的声障点）时：
  分母恰为 0 抛出 DopplerError；分母为负属物理不可观测区间，
  结果钳制到 max_ratio 并置 saturated = True。
- 正常区间结果超过 max_ratio 时同样钳制并置 saturated = True，
  钳制保证频率比在连续变速下保持连续。
"""

import math

__all__ = ["Doppler", "DopplerError"]


class DopplerError(ValueError):
    """多普勒计算的非法参数错误（ValueError 的子类，可单独捕获区分）。"""


def _is_real_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


class Doppler:
    def __init__(self, sound_speed, max_ratio):
        """构造多普勒计算器。

        sound_speed: 声速 c，必须为有限正数，否则抛 DopplerError。
        max_ratio:   频率比钳制上限，必须为 > 1 的有限值。
        """
        if not _is_real_number(sound_speed) or not math.isfinite(sound_speed):
            raise DopplerError("sound_speed 必须是有限正数")
        if sound_speed <= 0:
            raise DopplerError("sound_speed 必须 > 0，收到 %r" % (sound_speed,))
        if not _is_real_number(max_ratio) or not math.isfinite(max_ratio):
            raise DopplerError("max_ratio 必须是有限值")
        if max_ratio <= 1.0:
            raise DopplerError("max_ratio 必须 > 1，收到 %r" % (max_ratio,))

        self.sound_speed = float(sound_speed)
        self.max_ratio = float(max_ratio)
        # 最近一次 ratio() 调用是否发生了钳制（饱和标记，可外部读取）
        self.saturated = False

    def ratio(self, vs, vo, cosang):
        """返回频率比 f'/f（恒为 float）。

        vs:     声源径向速度（远离为正）。
        vo:     观察者径向速度（远离为正）。
        cosang: 速度与视线夹角的余弦，必须落在 [-1, 1]。
        非法参数（NaN/无穷、越界余弦、声障点零分母）抛 DopplerError。
        """
        if not _is_real_number(vs) or not math.isfinite(vs):
            raise DopplerError("vs 必须是有限实数")
        if not _is_real_number(vo) or not math.isfinite(vo):
            raise DopplerError("vo 必须是有限实数")
        if not _is_real_number(cosang) or not math.isfinite(cosang):
            raise DopplerError("cosang 必须是有限实数")
        if not (-1.0 <= cosang <= 1.0):
            raise DopplerError("cosang 必须落在 [-1, 1]，收到 %r" % (cosang,))

        c = self.sound_speed
        # 分母 c - (vs - vo)·cosθ；vo=0 时即题面 c - v·cosθ 形式
        denom = c - (vs - vo) * cosang
        if denom == 0.0:
            # 声障点：波前无法到达观察者，频率比在物理上不存在
            raise DopplerError(
                "分母为 0：径向相对速度达到声速（v·cosθ = c），频率比不存在"
            )

        r = (c + vo * cosang) / denom
        saturated = False
        if denom < 0.0:
            # 超音速区间物理不可观测：钳制到有限上限
            r = self.max_ratio
            saturated = True
        elif r > self.max_ratio:
            # 临近声速时钳制，保证输出有界且随速度连续
            r = self.max_ratio
            saturated = True

        self.saturated = saturated
        return float(r)

    def process(self, samples, ratio):
        """按频率比对样本做变速重采样（线性插值）。

        - 输出长度与输入相同，返回全新 list，不修改入参。
        - 输出元素恒为 float；插值为输入的凸组合，幅值不会超出输入范围。
        ratio 必须为有限正数，否则抛 DopplerError。
        """
        if not _is_real_number(ratio) or not math.isfinite(ratio) or ratio <= 0:
            raise DopplerError("ratio 必须是有限正数，收到 %r" % (ratio,))

        n = len(samples)
        if n == 0:
            return []

        if ratio == 1.0:
            return [float(x) for x in samples]

        step = 1.0 / float(ratio)
        last = n - 1
        out = [0.0] * n
        s = samples
        for i in range(n):
            pos = i * step
            j = int(pos)
            if j >= last:
                out[i] = float(s[last])
            else:
                frac = pos - j
                out[i] = s[j] * (1.0 - frac) + s[j + 1] * frac
        return out
