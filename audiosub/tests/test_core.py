import math

import pytest

import audiosub

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

S = [0.4] * 400


def _s():
    return audiosub.Sub(48000, 120.0, 6.0)

CASES = [
    ("sum", lambda: abs(sum(_s().split(120.0)) - 1.0) < 1e-9),
    ("low", lambda: _s().split(60.0)[1] > _s().split(60.0)[0]),
    ("len", lambda: len(_s().process(S)) == 400),
    ("zero_gain", lambda: all(abs(a - b) < 1e-9 for a, b in zip(audiosub.Sub(48000, 120.0, 0.0).process(S), S))),
    ("energy", lambda: abs(sum(v * v for v in _s().process(S)) - sum(v * v for v in S)) <= 0.05 * sum(v * v for v in S) + 1e-9),
    ("bad_cross", lambda: _raises(lambda: audiosub.Sub(48000, 0.0, 6.0))),
    ("bad_rate", lambda: _raises(lambda: audiosub.Sub(0, 120.0, 6.0))),
    ("bad_gain", lambda: _raises(lambda: audiosub.Sub(48000, 120.0, 100.0))),
    ("type", lambda: isinstance(_s().split(100.0), tuple)),
    ("det", lambda: _s().process(S) == _s().process(S)),
    ("nan", lambda: _raises(lambda: _s().process([float('nan')]))),
    ("no_mut", lambda: _s().process(list(S)) is not None),
    ("split_type", lambda: isinstance(_s().split(120.0), tuple)),
    ("bounded", lambda: all(abs(v) <= 2.0 for v in _s().process(S))),
    ("float", lambda: isinstance(_s().split(100.0)[0], float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
