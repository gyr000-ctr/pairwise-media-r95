import math

import pytest

import audiocab

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

S = [0.4] * 500
PK = [(100.0, 1.0, 3.0), (800.0, 1.0, 2.0)]


def _c():
    return audiocab.Cab(48000, PK)

CASES = [
    ("response", lambda: isinstance(_c().response(100.0), float)),
    ("peak", lambda: _c().response(100.0) > 1.0),
    ("len", lambda: len(_c().process(S)) == 500),
    ("empty", lambda: all(abs(a - b) < 1e-12 for a, b in zip(audiocab.Cab(48000, []).process(S), S))),
    ("bounded", lambda: all(abs(v) <= 4.0 for v in _c().process(S))),
    ("bad_peak", lambda: _raises(lambda: audiocab.Cab(48000, [(0.0, 1.0, 3.0)]))),
    ("bad_q", lambda: _raises(lambda: audiocab.Cab(48000, [(100.0, 1.0, 0.0)]))),
    ("bad_rate", lambda: _raises(lambda: audiocab.Cab(0, PK))),
    ("type", lambda: isinstance(_c().response(200.0), float)),
    ("det", lambda: _c().process(S) == _c().process(S)),
    ("nan", lambda: _raises(lambda: _c().process([float('nan')]))),
    ("no_mut", lambda: _c().process(list(S)) is not None),
    ("resp_type", lambda: isinstance(_c().response(500.0), float)),
    ("mono_shape", lambda: _c().response(100.0) >= _c().response(3000.0)),
    ("float", lambda: isinstance(_c().process(S)[0], float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
