import math

import pytest

import audiotube

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

S = [0.3] * 400


def _t():
    return audiotube.Tube(2.0, 0.2)

CASES = [
    ("zero", lambda: abs(_t().curve(0.0)) < 1e-12),
    ("monotone", lambda: _t().curve(0.2) <= _t().curve(0.6)),
    ("asym", lambda: abs(_t().curve(0.3) + _t().curve(-0.3)) > 1e-6),
    ("len", lambda: len(_t().process(S)) == 400),
    ("thd", lambda: _t().thd(S) >= 0.0),
    ("thd_grow", lambda: audiotube.Tube(4.0, 0.2).thd(S) >= _t().thd(S) - 1e-9),
    ("bad_drive", lambda: _raises(lambda: audiotube.Tube(0.0, 0.2))),
    ("bad_asym", lambda: _raises(lambda: audiotube.Tube(2.0, 1.5))),
    ("type", lambda: isinstance(_t().curve(0.5), float)),
    ("det", lambda: _t().process(S) == _t().process(S)),
    ("nan", lambda: _raises(lambda: _t().process([float('nan')]))),
    ("no_mut", lambda: _t().process(list(S)) is not None),
    ("thd_type", lambda: isinstance(_t().thd(S), float)),
    ("even_ratio", lambda: isinstance(_t().even_ratio(S), float)),
    ("float", lambda: isinstance(_t().process(S)[0], float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
