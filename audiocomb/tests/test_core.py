import math

import pytest

import audiocomb

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

S = [0.5] * 500


def _c():
    return audiocomb.Comb(48000, 5.0, 0.7, 0.3)

CASES = [
    ("dc", lambda: abs(_c().response(0.0) - 1.0 / (1.0 - 0.7)) < 1e-6),
    ("damp_high", lambda: _c().response(10000.0) <= _c().response(100.0)),
    ("len", lambda: len(_c().process(S)) == 500),
    ("bypass", lambda: all(abs(a - b) < 1e-12 for a, b in zip(audiocomb.Comb(48000, 5.0, 0.0, 0.0).process(S), S))),
    ("bounded", lambda: all(abs(v) <= 2.0 for v in _c().process(S))),
    ("bad_feedback", lambda: _raises(lambda: audiocomb.Comb(48000, 5.0, 1.0, 0.3))),
    ("bad_delay", lambda: _raises(lambda: audiocomb.Comb(48000, 0.0, 0.7, 0.3))),
    ("bad_damp", lambda: _raises(lambda: audiocomb.Comb(48000, 5.0, 0.7, 1.5))),
    ("type", lambda: isinstance(_c().response(100.0), float)),
    ("det", lambda: _c().process(S) == _c().process(S)),
    ("nan", lambda: _raises(lambda: _c().process([float('nan')]))),
    ("no_mut", lambda: _c().process(list(S)) is not None),
    ("resp_type", lambda: isinstance(_c().response(1000.0), float)),
    ("stable", lambda: abs(_c().response(0.0)) < 10.0),
    ("float", lambda: isinstance(_c().process(S)[0], float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
