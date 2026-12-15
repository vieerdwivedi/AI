"""Differential test: DBA Ashtakavarga sodhana and pindas vs PyJHora, random sign layouts (PyJHora interpreter).
Run from mcp/DBA:  /workspaces/AI/.venv/bin/python test/diff_sodhana.py [N]"""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "dasha"))
import dasha_engine as e
e._backend()
from jhora import const
from jhora.horoscope.chart import ashtakavarga as pj
import dba_context as c
import dba_ashtakavarga as av

N = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
rng = random.Random(17)
bad = {"trikona": 0, "ekadhipatya": 0, "pinda_pvr": 0, "pinda_alt": 0}
opts = {"pvr": const.RASIMANA_MULTIPLIER_OPTION.RASIMANA_PVR, "alternate": const.RASIMANA_MULTIPLIER_OPTION.RASIMANA_ALTERNATE}
for _ in range(N):
    lag = rng.randrange(12)
    signs = [rng.randrange(12) for _ in range(9)]
    cells = [[] for _ in range(12)]
    for i, s in enumerate(signs):
        cells[s].append(str(i))
    cells[lag].append(const._ascendant_symbol)
    chart = ["/".join(x) for x in cells]
    cx = c.Context({n: {"lon": signs[i] * 30 + 10.0, "speed": 1.0} for i, n in enumerate(c.SEVEN + c.NODES)}, lag * 30 + 5.0)
    b, sav, _ = pj.get_ashtaka_varga(chart)
    ours = av.sodhana(cx, "bphs", "pvr")
    t = pj._trikona_sodhana([list(map(int, row)) for row in b])
    ek = pj._ekadhipatya_sodhana(t, chart)
    if [ours[p]["trikona"] for p in c.SEVEN] != [list(map(int, t[i])) for i in range(7)]:
        bad["trikona"] += 1
    if [ours[p]["ekadhipatya"] for p in c.SEVEN] != [list(map(int, ek[i])) for i in range(7)]:
        bad["ekadhipatya"] += 1
    for name, key in (("pvr", "pinda_pvr"), ("alternate", "pinda_alt")):
        o = av.sodhana(cx, "bphs", name)
        r, g, s = pj.sodhaya_pindas(b, chart, opts[name])
        if [o[p]["rasi_pinda"] for p in c.SEVEN] != list(r) or [o[p]["graha_pinda"] for p in c.SEVEN] != list(g):
            bad[key] += 1
print("layouts: %d; disagreements with PyJHora: %s" % (N, bad))
print("PASS" if not any(bad.values()) else "CHECK")
sys.exit(1 if any(bad.values()) else 0)
