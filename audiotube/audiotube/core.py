"""audiotube 核心 API（初始未实现，仅标准库）。"""


class Tube:
    def __init__(self, drive, asym):
        """构造"""
        raise NotImplementedError

    def curve(self, x):
        """传递"""
        raise NotImplementedError

    def thd(self, samples):
        """THD"""
        raise NotImplementedError
