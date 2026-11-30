"""audiosub 核心 API（初始未实现，仅标准库）。"""


class Sub:
    def __init__(self, rate, crossover, gain):
        """构造"""
        raise NotImplementedError

    def split(self, f):
        """分频增益"""
        raise NotImplementedError

    def process(self, samples):
        """处理"""
        raise NotImplementedError
