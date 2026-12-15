"""Shared helpers for the Dosha tests (manual charts with known, hand-derivable outcomes)."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import dosha_core as c  # noqa: E402

# Signs: Aries 0 Taurus 1 Gemini 2 Cancer 3 Leo 4 Virgo 5 Libra 6 Scorpio 7 Sagittarius 8 Capricorn 9 Aquarius 10 Pisces 11


def mk(lagna, **pl):
    """Manual chart. pl: Sun=(sign, deg) ...; Rahu required, Ketu derived. Unspecified degree -> 10."""
    d = {k: {"sign": v[0], "degree": v[1] if len(v) > 1 else 10.0} if isinstance(v, tuple) else {"sign": v, "degree": 10.0} for k, v in pl.items()}
    return c.chart_from_signs(lagna, d, 10.0)


def base(lagna=0, **over):
    """A quiet default chart; override any planet."""
    p = dict(Sun=4, Moon=4, Mars=4, Mercury=4, Jupiter=4, Venus=4, Saturn=4, Rahu=4)
    p.update(over)
    return mk(lagna, **p)
