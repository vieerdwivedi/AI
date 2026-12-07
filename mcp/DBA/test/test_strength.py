"""Run: python mcp/DBA/test/test_strength.py   (pure)"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dba_context as c
import dba_strength as st

F = []
def check(n, ok, d=""):
    print("ok   " if ok else "FAIL ", n, "" if ok else d)
    if not ok: F.append(n)

check("deep debilitation points are opposite the BPHS 3.49-50 exaltation points: Sun 190, Moon 213, Mars 118, Mercury 345, Jupiter 275, Venus 177, Saturn 20",
      {p: st.deep_debilitation_longitude(p) for p in c.SEVEN} == {"Sun": 190, "Moon": 213, "Mars": 118, "Mercury": 345, "Jupiter": 275, "Venus": 177, "Saturn": 20})
check("Uccha bala is 60 at the deep exaltation point, 0 at the deep debilitation point, 30 a quarter circle away",
      st.uccha_bala("Sun", 10) == 60.0 and st.uccha_bala("Sun", 190) == 0.0 and st.uccha_bala("Sun", 100) == 30.0 and st.uccha_bala("Sun", 280) == 30.0)
check("Uccha bala wraps around 360 (Saturn: debilitation at 20, so exaltation 200; 350 is 30 deg from 20 -> 10)",
      st.uccha_bala("Saturn", 200) == 60.0 and st.uccha_bala("Saturn", 350) == 10.0)
check("Kendradi bala 60 / 30 / 15 by house class",
      [st.kendradi_bala(h) for h in range(1, 13)] == [60.0, 30.0, 15.0, 60.0, 30.0, 15.0, 60.0, 30.0, 15.0, 60.0, 30.0, 15.0])
check("Naisargika: seven values, strictly decreasing Sun > Moon > Venus > Jupiter > Mercury > Mars > Saturn, 60 x k / 7 rounded",
      [round(60 * k / 7, 2) for k in range(7, 0, -1)] == [st.NAISARGIKA[p] for p in ("Sun", "Moon", "Venus", "Jupiter", "Mercury", "Mars", "Saturn")])
check("Dig bala: Jupiter at the lagna degree 60, at the 7th cusp 0; Saturn at the 7th cusp 60, at the lagna 0; Sun at the 10th cusp 60",
      st.dig_bala("Jupiter", 100, 100) == 60.0 and st.dig_bala("Jupiter", 280, 100) == 0.0
      and st.dig_bala("Saturn", 280, 100) == 60.0 and st.dig_bala("Saturn", 100, 100) == 0.0
      and st.dig_bala("Sun", 100 + 270, 100) == 60.0 and st.dig_bala("Moon", 100 + 90, 100) == 60.0)
check("Dig bala half way: Mars 45 degrees before the 10th cusp is 45 deg from its strong point -> 45", st.dig_bala("Mars", (100 + 270 - 45) % 360, 100) == 45.0)
pos = {"Sun": 10, "Moon": 95, "Mars": 280, "Mercury": 40, "Jupiter": 100, "Venus": 50, "Saturn": 200, "Rahu": 45, "Ketu": 225}
cx = c.Context({p: {"lon": v, "speed": 1.0} for p, v in pos.items()}, 5.0)
ps = st.partial_shadbala(cx, {p: {"lon": v} for p, v in pos.items()}, 5.0)
check("partial table: Sun at its exaltation degree in the 1st house: uccha 60, kendradi 60, naisargika 60, dig = 60 - (|10-275|->95)/3 = 28.33",
      ps["Sun"] == {"uccha": 60.0, "kendradi": 60.0, "naisargika": 60.0, "dig": 28.33, "sum_of_built_parts": 208.33}, ps["Sun"])
check("partial table: Saturn at its exaltation degree (Libra 20) in the 7th house: uccha 60, kendradi 60, dig = 60 - |200-185|/3 = 55",
      ps["Saturn"]["uccha"] == 60.0 and ps["Saturn"]["kendradi"] == 60.0 and ps["Saturn"]["dig"] == 55.0, ps["Saturn"])
check("no total or rupa is produced (Shadbala is not complete)", all("total" not in v and "rupa" not in v for v in ps.values()))
print("\nALL PASSED" if not F else "\nFAILED: %s" % F)
sys.exit(1 if F else 0)
