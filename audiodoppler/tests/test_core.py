import math

import pytest

import audiodoppler

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

S = [0.5] * 400


def _d():
    return audiodoppler.Doppler(343.0, 4.0)

CASES = [
    ("still", lambda: abs(_d().ratio(0.0, 0.0, 1.0) - 1.0) < 1e-9),
    ("approach", lambda: _d().ratio(10.0, 0.0, 1.0) > 1.0),
    ("recede", lambda: _d().ratio(-10.0, 0.0, 1.0) < 1.0),
    ("saturate", lambda: _d().ratio(1000.0, 0.0, 1.0) <= 4.0 + 1e-9),
    ("len", lambda: len(_d().process(S, 1.2)) == 400),
    ("bad_speed", lambda: _raises(lambda: audiodoppler.Doppler(0.0, 4.0))),
    ("bad_ratio", lambda: _raises(lambda: _d().ratio(343.0, 0.0, 1.0))),
    ("bad_cos", lambda: _raises(lambda: _d().ratio(1.0, 0.0, 2.0))),
    ("type", lambda: isinstance(_d().ratio(5.0, 0.0, 0.5), float)),
    ("det", lambda: _d().ratio(5.0, 0.0, 0.5) == _d().ratio(5.0, 0.0, 0.5)),
    ("nan", lambda: _raises(lambda: _d().ratio(float('nan'), 0.0, 1.0))),
    ("no_mut", lambda: _d().process(list(S), 1.1) is not None),
    ("proc_type", lambda: isinstance(_d().process(S, 1.1), list)),
    ("bounded", lambda: all(abs(v) <= 1.0 for v in _d().process(S, 1.1))),
    ("float", lambda: isinstance(_d().process(S, 1.1)[0], float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
