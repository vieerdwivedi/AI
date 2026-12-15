"""Run: python mcp/DBA/test/test_ashtakavarga.py   (pure)"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dba_context as c
import dba_ashtakavarga as av

F = []
def check(n, ok, d=""):
    print("ok   " if ok else "FAIL ", n, "" if ok else d)
    if not ok: F.append(n)

for v in av.VARIANTS:
    t = av.places(v)
    check("[%s] per-planet totals are Sun 48, Moon 49, Mars 39, Mercury 54, Jupiter 56, Venus 52, Saturn 39 (sum 337)" % v,
          {p: sum(len(h) for h in t[p].values()) for p in t} == av.BAV_TOTALS and sum(av.BAV_TOTALS.values()) == av.SAV_TOTAL)
    check("[%s] houses are 1..12, sorted, no repeats, eight contributors per planet" % v,
          all(list(h) == sorted(set(h)) and all(1 <= x <= 12 for x in h) and set(d) == set(av.CONTRIBUTORS) for d in t.values() for h in d.values()))
std, pvr = av.places("alternate"), av.places("bphs")
diff = [(p, w) for p in std for w in std[p] if std[p][w] != pvr[p][w]]
check("`alternate` and `bphs` differ in exactly the four known entries",
      sorted(diff) == [("Moon", "Jupiter"), ("Moon", "Mars"), ("Moon", "Moon"), ("Venus", "Mars")], diff)
try:
    av.places("raman"); check("rejects an unknown variant", False)
except ValueError:
    check("rejects an unknown variant", True)

# hand-worked chart: every contributor in Aries (sign 0) -> a bindu lands in sign (h-1) for each benefic house h
pos = {p: {"lon": 10.0, "speed": 1.0} for p in c.SEVEN + c.NODES}
cx = c.Context(pos, 5.0)
r = av.ashtakavarga(cx)
sun = r["bav"]["Sun"]
expected_sun = [0] * 12
for who in av.CONTRIBUTORS:
    for h in av.ALTERNATE_PLACES["Sun"][who]:
        expected_sun[h - 1] += 1
check("all contributors in Aries: the Sun's BAV in sign h-1 counts the contributors that list house h",
      sun == expected_sun and sun[0] == 3 and sun[10] == 7 and sum(sun) == 48, sun)
check("same chart, Sun's BAV by hand: house 1 = Sun, Mars, Saturn (3); house 11 = Sun, Moon, Mars, Mercury, Jupiter, Saturn, Lagna (7)",
      sun[0] == 3 and sun[10] == 7)
check("Sarvashtakavarga is the sum of the seven BAVs and totals 337", r["sav"] == [sum(r["bav"][p][s] for p in c.SEVEN) for s in range(12)] and sum(r["sav"]) == 337)
# a second layout: totals hold wherever the planets are (the table is only shifted by each contributor's sign)
import random
rng = random.Random(11)
ok = True
for _ in range(500):
    spec = {p: {"lon": rng.randrange(12) * 30 + 10.0, "speed": 1.0} for p in c.SEVEN + c.NODES}
    for v in av.VARIANTS:
        a = av.ashtakavarga(c.Context(spec, rng.randrange(12) * 30 + 5.0), v)
        ok = ok and {p: sum(a["bav"][p]) for p in c.SEVEN} == av.BAV_TOTALS and sum(a["sav"]) == 337 and all(0 <= x <= 8 for p in c.SEVEN for x in a["bav"][p])
check("500 random layouts x 2 variants: BAV totals constant, SAV 337, no sign above 8 bindus", ok)
# ---- per-house bindu counts read from BPHS ch.66 (v.16 Sun, v.20-21 Moon, v.23-24 Mars, v.28 Mercury, v.31-32 Jupiter, v.35-36 Venus, v.38-39 Saturn)
# bindus in house h = 8 - (contributors that list house h)
VERSE = {"Sun": [5, 5, 5, 4, 6, 3, 4, 5, 3, 2, 1, 5], "Moon": [5, 6, 1, 5, 4, 3, 3, 5, 6, 1, 0, 8],
         "Mars": [5, 7, 4, 6, 6, 2, 6, 5, 7, 3, 0, 6], "Mercury": [3, 3, 6, 3, 5, 3, 6, 2, 3, 3, 0, 5],
         "Jupiter": [3, 1, 5, 3, 3, 4, 3, 5, 3, 2, 1, 7],
         "Venus": [5, 5, 2, 3, 2, 6, 8, 2, 1, 5, 0, 5],    # the 4th-house value (3) is derived from the total of 44, not read
         "Saturn": [6, 7, 4, 6, 5, 1, 7, 6, 7, 4, 0, 4]}
def counts(variant, planet):
    t = av.places(variant)[planet]
    return [8 - sum(1 for who in av.CONTRIBUTORS if h in t[who]) for h in range(1, 13)]
for p, want in VERSE.items():
    check("BPHS ch.66 per-house bindu counts of %s agree with the `bphs` table (sum %d = 96 - %d)" % (p, sum(want), av.BAV_TOTALS[p]),
          counts("bphs", p) == want and sum(want) == 96 - av.BAV_TOTALS[p], (counts("bphs", p), want))
check("the `alternate` table disagrees with the verses exactly where the four entries differ: the Moon (2nd and 12th) and Venus (4th and 5th)",
      [p for p in VERSE if counts("alternate", p) != VERSE[p]] == ["Moon", "Venus"]
      and [h + 1 for h in range(12) if counts("alternate", "Moon")[h] != VERSE["Moon"][h]] == [2, 12]
      and [h + 1 for h in range(12) if counts("alternate", "Venus")[h] != VERSE["Venus"][h]] == [4, 5])
# rekha lists of the Moon, BPHS 66.46-48 (hand-parsed): contributors that give the Moon a rekha in house h counted from themselves
def who(variant, planet, h):
    t = av.places(variant)[planet]
    return sorted(w for w in av.CONTRIBUTORS if h in t[w])
check("Moon, 1st house: Mercury, Moon, Jupiter (`jnendujivah`); 2nd: Mars, Jupiter (`kujaryau`); 9th: Venus, Moon (`shukrendu`); 12th: nobody (`shunyam`)",
      who("bphs", "Moon", 1) == ["Jupiter", "Mercury", "Moon"] and who("bphs", "Moon", 2) == ["Jupiter", "Mars"]
      and who("bphs", "Moon", 9) == ["Moon", "Venus"] and who("bphs", "Moon", 12) == [])
check("Moon, 4th-8th houses (v.47-48 groups): 4th Jupiter, Venus, Mercury; 5th Mars, Mercury, Venus, Saturn; 6th Sun, Moon, Mars, Saturn, Lagna; "
      "7th Sun, Moon, Jupiter, Mercury, Venus; 8th Sun, Mercury, Jupiter; 10th all but Saturn; 11th all eight",
      who("bphs", "Moon", 4) == sorted(["Jupiter", "Venus", "Mercury"]) and who("bphs", "Moon", 5) == sorted(["Mars", "Mercury", "Venus", "Saturn"])
      and who("bphs", "Moon", 6) == sorted(["Sun", "Moon", "Mars", "Saturn", "Lagna"]) and who("bphs", "Moon", 7) == sorted(["Sun", "Moon", "Jupiter", "Mercury", "Venus"])
      and who("bphs", "Moon", 8) == sorted(["Sun", "Mercury", "Jupiter"]) and who("bphs", "Moon", 10) == sorted(set(av.CONTRIBUTORS) - {"Saturn"})
      and who("bphs", "Moon", 11) == sorted(av.CONTRIBUTORS))
check("Venus, 5th house (v.57): Lagna, Mercury, Moon, Jupiter, Saturn, Venus and not Mars",
      who("bphs", "Venus", 5) == sorted(["Lagna", "Mercury", "Moon", "Jupiter", "Saturn", "Venus"]))

# ---- sodhana (hand-worked) and Kakshya
t = av.trikona_sodhana([4, 3, 5, 9, 2, 3, 5, 6, 6, 7, 8, 9])
check("Trikona: (Aries, Leo, Sagittarius) = (4, 2, 6) minus the minimum 2 -> (2, 0, 4); (Taurus, Virgo, Capricorn) = (3, 3, 7... not equal) -> minus 3",
      [t[0], t[4], t[8]] == [2, 0, 4] and [t[1], t[5], t[9]] == [0, 0, 4], t)
check("Trikona: three equal values become 0", av.trikona_sodhana([3, 0, 0, 0, 3, 0, 0, 0, 3, 0, 0, 0])[::4] == [0, 0, 0])
check("Trikona: a group with a zero is unchanged", av.trikona_sodhana([0, 5, 4, 3, 2, 1, 6, 7, 3, 3, 3, 3])[::4] == [0, 2, 3])
def ek(vals, occ):
    return av.ekadhipatya_sodhana(vals, occ)
base = [0] * 12
a = list(base); a[0], a[7] = 5, 3
check("Ekadhipatya (Mars: Aries, Scorpio) both empty, different: both take the lower value", ek(a, set())[0] == 3 and ek(a, set())[7] == 3)
a[0], a[7] = 4, 4
check("both empty, equal: both become 0", ek(a, set())[0] == 0 and ek(a, set())[7] == 0)
a[0], a[7] = 4, 5
check("Aries occupied, Scorpio empty with a higher value: Scorpio takes Aries's value", ek(a, {0})[7] == 4 and ek(a, {0})[0] == 4)
a[0], a[7] = 4, 3
check("Aries occupied, Scorpio empty with a lower value: Scorpio becomes 0", ek(a, {0})[7] == 0)
a[0], a[7] = 4, 4
check("occupied / empty with equal values: the empty sign becomes 0 (the convention shared with PyJHora)", ek(a, {0})[7] == 0)
check("both occupied: no reduction; a zero in the pair: no reduction", ek(a, {0, 7})[0] == 4 and ek(a, {0, 7})[7] == 4
      and ek([0] + [0] * 6 + [4] + [0] * 4, set())[7] == 4)
check("Kakshya: 3 deg 45 min each, lords Saturn, Jupiter, Mars, Sun, Venus, Mercury, Moon, Lagna from the start of the sign",
      [av.kakshya(3.7)[1], av.kakshya(3.76)[1], av.kakshya(7.6)[1], av.kakshya(11.3)[1], av.kakshya(15.1)[1], av.kakshya(18.9)[1], av.kakshya(22.6)[1], av.kakshya(26.3)[1]]
      == list(av.KAKSHYA_LORDS) and av.kakshya(33.0)[0] == 0 and av.kakshya(359.99)[1] == "Lagna")

print("\nALL PASSED" if not F else "\nFAILED: %s" % F)
sys.exit(1 if F else 0)
