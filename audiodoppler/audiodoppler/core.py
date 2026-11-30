"""audiodoppler 核心 API（初始未实现，仅标准库）。"""


class Doppler:
    def __init__(self, sound_speed, max_ratio):
        """构造"""
        raise NotImplementedError

    def ratio(self, vs, vo, cosang):
        """频率比"""
        raise NotImplementedError

    def process(self, samples, ratio):
        """变速"""
        raise NotImplementedError
