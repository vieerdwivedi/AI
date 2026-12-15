"""Optional cross-validation of lk_engine.cast_teva against PyJHora (independent port of Jagannatha Hora). Not part of pytest.
   /workspaces/AI/.venv/bin/python test/crosscheck_pyjhora.py
Compares Ascendant sign and every planet's sign (Lahiri; true node, which is what PyJHora charts use) for random births; house numbers follow from signs."""
import os
import random
import sys
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lk_data as D
import lk_engine as E
from jhora import const, utils
from jhora.horoscope.chart import charts
from jhora.panchanga import drik

drik.set_ayanamsa_mode("LAHIRI")
const.set_node_mode(False)  # PyJHora charts use the true node here (verified: matches swisseph TRUE_NODE to <0.01 deg)
rnd = random.Random(11)
bad = 0
N = 300
for _ in range(N):
    dt = datetime(rnd.randint(1900, 2030), rnd.randint(1, 12), rnd.randint(1, 28), rnd.randint(0, 23), rnd.randint(0, 59))
    lat, lon = rnd.uniform(-50, 62), rnd.uniform(-170, 170)
    tz = round(lon / 15.0 * 2) / 2.0
    mine = E.cast_teva(dt.strftime("%Y-%m-%dT%H:%M"), lat, lon, utc_offset_hours=tz, node="true")
    place = drik.Place("t", lat, lon, tz)
    jd = utils.julian_day_number((dt.year, dt.month, dt.day), (dt.hour, dt.minute, dt.second))
    pp = charts.divisional_chart(jd, place, divisional_chart_factor=1)[:10]
    asc = int(pp[0][1][0])
    ok = D.SIGNS.index(mine["ascendant"]["sign"]) == asc
    for i, name in enumerate(D.PLANETS):
        ok &= D.SIGNS.index(mine["planets"][name]["sign"]) == int(pp[i + 1][1][0])
    if not ok:
        bad += 1
        print("MISMATCH", dt, lat, lon, tz)
print("births %d, mismatching %d" % (N, bad))
