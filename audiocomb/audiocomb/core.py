"""audiocomb 核心 API（初始未实现，仅标准库）。"""


class Comb:
    def __init__(self, rate, delay_ms, feedback, damp):
        """构造"""
        raise NotImplementedError

    def response(self, f):
        """幅频"""
        raise NotImplementedError

    def process(self, samples):
        """处理"""
        raise NotImplementedError
