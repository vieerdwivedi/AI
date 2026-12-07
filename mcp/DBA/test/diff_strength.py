"""Differential test: dba_strength (Uccha, Kendradi, Naisargika) vs PyJHora's strength module, random charts.
Run from mcp/DBA with the interpreter that has PyJHora. PyJHora's Uccha bala has two formulas; the Saravali one (distance / 3) is
selected here. Dig bala is not compared: PyJHora's house cusps follow its own house-system setting (DBA uses equal houses)."""
import os
import random
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "dasha"))
import dasha_engine as e
e._backend()
from jhora import const
from jhora.horoscope.chart import strength as pj
import dba_context as c
import dba_strength as st

N = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
const.use_saravali_formula_for_uccha_bala = True
rng = random.Random(13)
names = c.SEVEN + c.NODES
bad = {"uccha": 0, "kendradi": 0, "naisargika": 0}
worst = 0.0
for _ in range(N):
    lag = rng.uniform(0, 360)
    lons = [rng.uniform(0, 360) for _ in range(9)]
    pp = [["L", (int(lag // 30), lag % 30)]] + [[i, (int(l // 30), l % 30)] for i, l in enumerate(lons)]
    cx = c.Context({n: {"lon": lons[i], "speed": 1.0} for i, n in enumerate(names)}, lag)
    ours = st.partial_shadbala(cx, {n: {"lon": lons[i]} for i, n in enumerate(names)}, lag)
    u, k, nb = pj._uchcha_bala(pp), pj._kendra_bala(pp), pj._naisargika_bala()
    for i, p in enumerate(c.SEVEN):
        d = abs(ours[p]["uccha"] - u[i])
        worst = max(worst, d)
        if d > 0.011: bad["uccha"] += 1
        if ours[p]["kendradi"] != k[i]: bad["kendradi"] += 1
        if abs(ours[p]["naisargika"] - nb[i]) > 0.011: bad["naisargika"] += 1
print("charts: %d; disagreements: %s; worst Uccha difference %.3f virupa" % (N, bad, worst))
print("PASS" if not any(bad.values()) else "CHECK")
sys.exit(1 if any(bad.values()) else 0)
