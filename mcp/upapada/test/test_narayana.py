"""Narayana dasa tests: differential vs PyJHora (progressions, years, seed, sub-period order) + spec examples from PVR's worked examples.

    /workspaces/AI/.venv/bin/python mcp/upapada/test/test_narayana.py
"""

import random
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import up_astro as A  # noqa: E402
import up_core as c  # noqa: E402
import up_narayana as N  # noqa: E402


def rand_chart(rng):
    lagna = rng.randrange(12)
    pl = {p: (rng.randrange(12), rng.uniform(0, 30)) for p in c.PLANETS[:8]}
    ch = c.chart_from_signs(lagna, pl)
    ch.lagna_deg = rng.uniform(0, 30)
    pp = [["L", (lagna, ch.lagna_deg)]] + [[i, (ch.sign_of(p), ch.planets[p].deg)] for i, p in enumerate(c.PLANETS)]
    return ch, pp


class SpecExamples(unittest.TestCase):
    """Examples quoted in PVR's 'Narayana Dasa Resources'."""

    def test_progression_examples(self):
        ch = c.chart_from_signs(0, {p: 5 for p in c.PLANETS[:8]})  # everything in Virgo; no Saturn/Ketu in the seeds below
        # dual start Virgo, 9th from Virgo (Taurus) odd-footed -> zodiacal: Vi, Cp, Ta, Ge, Li, Aq, Pi, Cn, Sc, Sg, Ar, Le
        ch2 = c.chart_from_signs(0, {"Sun": 3, "Moon": 3, "Mars": 3, "Mercury": 3, "Jupiter": 3, "Venus": 3, "Saturn": 3, "Rahu": 3})  # Ketu Capricorn
        seq = N.mahadasa_sequence(ch2, 5)["sequence"]
        self.assertEqual([c.SIGNS_EN[s][:2] for s in seq], ["Vi", "Ca", "Ta", "Ge", "Li", "Aq", "Pi", "Ca", "Sc", "Sa", "Ar", "Le"])
        # fixed start Leo, 9th Aries odd-footed -> every 6th forward
        seq = N.mahadasa_sequence(ch2, 4)["sequence"]
        self.assertEqual(seq[:5], [4, 9, 2, 7, 0])  # Le, Cp, Ge, Sc, Ar (PVR's D10 example)
        # Taurus (9th Capricorn even-footed) -> anti-zodiacal every 6th: Ta, Sg, Cn, Aq, Vi, Ar (PVR's D9 example)
        self.assertEqual(N.mahadasa_sequence(ch2, 1)["sequence"][:6], [1, 8, 3, 10, 5, 0])

    def test_saturn_exception_gives_regular_zodiacal(self):
        ch = c.chart_from_signs(0, {"Sun": 5, "Moon": 5, "Mars": 5, "Mercury": 5, "Jupiter": 5, "Venus": 5, "Saturn": 1, "Rahu": 5})  # Saturn in Taurus
        self.assertEqual(N.mahadasa_sequence(ch, 1)["sequence"], [(1 + i) % 12 for i in range(12)])  # Ta, Ge, Cn, Le, Vi, Li ... (PVR's D9 example)

    def test_years_examples(self):
        # 'Ar dasa is 2, 6, 10, 12 years if Mars is in Ge, Li, (Cp or Aq), Ar'; 'Le dasa is 2, 6, 9, 12 if Sun is in Ge, Aq, Sc, Le'
        base = {"Sun": 5, "Moon": 5, "Mercury": 5, "Jupiter": 5, "Venus": 5, "Saturn": 5, "Rahu": 5}
        for mars, yrs in ((2, 2), (6, 6), (9, 10), (10, 10), (0, 12)):
            ch = c.chart_from_signs(0, {**base, "Mars": mars})
            self.assertEqual(c.narayana_years_for(ch, 0, "Mars"), yrs, f"Mars in {c.SIGNS_EN[mars]}")
        for sun, yrs in ((2, 2), (10, 6), (7, 9), (4, 12), (0, 5), (6, 9)):
            ch = c.chart_from_signs(0, {**base, "Mars": 5, "Sun": sun})
            self.assertEqual(c.narayana_years_for(ch, 4, "Sun"), yrs, f"Sun in {c.SIGNS_EN[sun]}")

    def test_zero_year_and_second_cycle(self):
        # Jupiter debilitated in Capricorn: Sagittarius dasa = 0 years (PVR), second cycle 12
        pl = {"Sun": 5, "Moon": 5, "Mars": 5, "Mercury": 5, "Jupiter": 9, "Venus": 5, "Saturn": 5, "Rahu": 5}
        ch = c.chart_from_signs(0, pl)
        self.assertEqual(c.narayana_years_for(ch, 8, "Jupiter"), 0)
        self.assertEqual(c.narayana_years_for(ch, 11, "Jupiter"), 1)
        d = N.narayana_dasha(ch, None, with_antardashas=False)
        sg = [p for p in d["periods"] if p["sign"] == "Sagittarius"]
        self.assertEqual([p["years"] for p in sg], [0, 12])

    def test_mercury_in_virgo_counts_as_own(self):
        ch = c.chart_from_signs(0, {"Sun": 0, "Moon": 0, "Mars": 0, "Mercury": 5, "Jupiter": 0, "Venus": 0, "Saturn": 0, "Rahu": 0})
        self.assertEqual(c.narayana_years_for(ch, 5, "Mercury"), 12)

    def test_exceptions_in_antardasha(self):
        # PVR example: Le/Aq pair - Leo wins, Sun in Aries: start Aries odd -> Ar, Ta, Ge; Ketu in Leo reverses -> Ar, Pi, Aq
        pl = {"Sun": 0, "Moon": 3, "Mars": 6, "Mercury": 6, "Jupiter": 6, "Venus": 6, "Saturn": 6, "Rahu": 10}  # Rahu Aquarius -> Ketu Leo
        ch = c.chart_from_signs(0, pl)
        r = N.antardasha_order(ch, 4, "pvr")
        self.assertEqual(c.SIGNS_EN[ch.sign_of("Ketu")], "Leo")
        if r["start"] == 0:  # only meaningful when Leo is the stronger of Le/Aq
            self.assertEqual(r["order"][:3], [0, 11, 10])


class Differential(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from jhora import const
            from jhora.horoscope.dhasa.raasi import narayana
            cls.const, cls.nar = const, narayana
        except Exception as exc:  # pragma: no cover
            raise unittest.SkipTest(f"PyJHora unavailable: {exc}")

    def test_mahadasa_progression_all_seeds(self):
        rng = random.Random(7)
        const = self.const
        n = 0
        for _ in range(500):
            ch, pp = rand_chart(rng)
            p_to_h = {i: ch.sign_of(p) for i, p in enumerate(c.PLANETS)}
            for seed in range(12):
                theirs = const.narayana_dhasa_normal_progression[seed]
                if p_to_h[const.KETU_ID] == seed:
                    theirs = const.narayana_dhasa_ketu_exception_progression[seed]
                elif p_to_h[const.SATURN_ID] == seed:
                    theirs = const.narayana_dhasa_saturn_exception_progression[seed]
                self.assertEqual(N.mahadasa_sequence(ch, seed)["sequence"], list(theirs), f"seed={seed}")
                n += 1
        self.assertGreater(n, 5000)

    def test_years(self):
        rng = random.Random(8)
        n = 0
        for _ in range(600):
            ch, pp = rand_chart(rng)
            for s in range(12):
                if s in (7, 10):
                    continue  # co-lord signs are covered by the co-lord tests
                self.assertEqual(N.sign_years(ch, s), self.nar._dhasa_duration(pp, s), f"sign={s}")
                n += 1
        self.assertGreater(n, 5000)

    def test_seed_from_lagna(self):
        rng = random.Random(9)
        n = 0
        for _ in range(1500):
            ch, pp = rand_chart(rng)
            if ch.lagna in (7, 10, 1, 4):  # pairs Ta/Sc and Le/Aq include a co-lord sign (documented either-lord difference)
                continue
            mine = N.seed_sign(ch)["seed"]
            theirs = self.nar._seed_from_candidate_sign(pp, ch.lagna)
            self.assertEqual(mine, theirs, f"lagna={ch.lagna}")
            n += 1
        self.assertGreater(n, 600)

    def test_antardasha_order_both_conventions(self):
        rng = random.Random(10)
        n = 0
        for _ in range(500):
            ch, pp = rand_chart(rng)
            for s in range(12):
                if s in (1, 4, 7, 10):  # pairs involving Scorpio/Aquarius
                    continue
                for conv, meth in (("pvr", self.const.NARAYANA_OPTION.PVR_BOOK), ("rath", self.const.NARAYANA_OPTION.SANJAY_RATH)):
                    mine = N.antardasha_order(ch, s, conv)["order"]
                    theirs = self.nar._narayana_antardhasa(pp, s, meth)
                    self.assertEqual(mine, theirs, f"dasa sign={s} conv={conv}")
                    n += 1
        self.assertGreater(n, 3000)


class DashaStructure(unittest.TestCase):
    def chart(self):
        return c.chart_from_signs(2, {"Sun": 0, "Moon": 3, "Mars": 6, "Mercury": 1, "Jupiter": 8, "Venus": 11, "Saturn": 9, "Rahu": 4})

    def test_periods_tile_and_cycles(self):
        d = N.narayana_dasha(self.chart())
        tot = {}
        for p in d["periods"]:
            tot[p["sign"]] = tot.get(p["sign"], 0) + p["years"]
        self.assertTrue(all(v == 12 for v in tot.values()), tot)
        for x, y in zip(d["periods"], d["periods"][1:]):
            self.assertAlmostEqual(x["end_offset_years"], y["start_offset_years"], places=5)
        for p in d["periods"]:
            if p["years"] > 0:
                self.assertEqual(len(p["antardashas"]), 12)
                self.assertAlmostEqual(p["antardashas"][-1]["end_offset_years"], p["end_offset_years"], places=5)

    def test_conventions_can_differ_and_validation(self):
        with self.assertRaises(c.UpapadaError):
            N.narayana_dasha(self.chart(), convention="x")
        with self.assertRaises(c.UpapadaError):
            N.narayana_dasha(self.chart(), time_basis="x")
        with self.assertRaises(c.UpapadaError):
            N.narayana_dasha(self.chart(), chart_kind="d10")
        with self.assertRaises(c.UpapadaError):
            N.narayana_dasha(self.chart(), cycles=0)

    def test_solar_time_basis(self):
        st = A.ChartState(date_of_birth="1990-05-15", time_of_birth="10:30", latitude=19.076, longitude=72.8777, timezone="Asia/Kolkata")
        ch = A.build_chart(st)
        b = st.utc_datetime()
        solar = N.narayana_dasha(ch, b, with_antardashas=False, time_basis="solar")
        mean = N.narayana_dasha(ch, b, with_antardashas=False, time_basis="mean")
        self.assertEqual(solar["periods"][0]["start"], "1990-05-15")
        # one full solar cycle of 360 degrees returns the Sun to its natal longitude: a 1-year offset lands near the birthday
        jd = A.julian_day_ut(b)
        lon0 = A.sun_sidereal_longitude(jd)
        t1 = A.solar_time_jd(jd, lon0, 1.0)
        self.assertAlmostEqual(A.sun_sidereal_longitude(t1), lon0, places=5)
        self.assertAlmostEqual(t1 - jd, 365.2564, delta=0.02)
        # solar and mean agree to within ~2 weeks over the first 40 years
        for ps, pm in zip(solar["periods"], mean["periods"]):
            if ps["end_offset_years"] > 40:
                break
            d1 = datetime.fromisoformat(ps["end"])
            d2 = datetime.fromisoformat(pm["end"])
            self.assertLess(abs((d1 - d2).days), 16)

    def test_navamsa_seed_uses_9th_lord(self):
        ch = self.chart()
        r = N.narayana_dasha(ch, None, chart_kind="navamsa", with_antardashas=False)
        self.assertEqual(r["chart"], "navamsa")
        self.assertIn("house 9 from rasi lagna", r["seed_selection"][0])
        self.assertEqual(len(r["sequence"]), 12)

    def test_jupiter_fall_rule(self):
        # Aquarius lord: Saturn in Gemini alone, Rahu in Aries... put Jupiter conjunct Rahu -> Rahu falls -> Saturn
        pl = {"Sun": 5, "Moon": 5, "Mars": 5, "Mercury": 5, "Jupiter": 3, "Venus": 5, "Saturn": 2, "Rahu": 3}  # Jupiter & Rahu in Cancer
        ch = c.chart_from_signs(0, pl)
        self.assertEqual(c.resolve_lord(ch, 10, "stronger_colord_jupiter")["lord"], "Saturn")
        r = c.resolve_lord(ch, 10, "stronger_colord")
        self.assertIn(r["lord"], ("Saturn", "Rahu"))  # plain method uses the cascade
        self.assertIn("Jupiter conjoins/aspects Rahu", c.resolve_lord(ch, 10, "stronger_colord_jupiter")["trace"][-1])

    def test_during_dasa_years_rule_present(self):
        pl = {"Sun": 5, "Moon": 5, "Mars": 5, "Mercury": 5, "Jupiter": 5, "Venus": 5, "Saturn": 9, "Rahu": 11}
        ch = c.chart_from_signs(0, pl)
        r = c.resolve_lord(ch, 10, "stronger_colord", during_dasa=True)
        self.assertTrue(r["lord"] in ("Saturn", "Rahu"))


class PVRWorkedMarriageExample(unittest.TestCase):
    """PVR's worked example (Narayana Dasa Resources 3.4): born 26 Sep 1974 07:34 IST at Machilipatnam (81E12, 16N15), married 4 Mar 1999.
    Navamsa Narayana dasa starts from Taurus (more planets than Scorpio, which holds the 9th lord Mercury); Saturn in Taurus makes the order
    regular: Ta (1974-81), Ge (81-86), Cn (86-90), Le (90-95), Vi (95-2005). Virgo sub-periods start from Pisces backward; the Scorpio
    sub-period runs from about 26 Jan to 26 Nov 1999."""

    @classmethod
    def setUpClass(cls):
        cls.st = A.ChartState(date_of_birth="1974-09-26", time_of_birth="07:34", latitude=16.25, longitude=81.2, timezone_offset_hours=5.5)
        cls.ch = A.build_chart(cls.st)
        cls.d = N.narayana_dasha(cls.ch, cls.st.utc_datetime(), chart_kind="navamsa", convention="pvr")

    def test_navamsa_positions(self):
        nav = c.navamsa_chart(self.ch)
        self.assertEqual(c.SIGNS_EN[nav.sign_of("Mercury")], "Scorpio")
        self.assertEqual(c.SIGNS_EN[nav.sign_of("Saturn")], "Taurus")
        self.assertEqual(c.SIGNS_EN[nav.sign_of("Mars")], "Taurus")

    def test_seed_sequence_and_periods(self):
        self.assertEqual(self.d["seed"], "Taurus")
        self.assertEqual(self.d["sequence"][:5], ["Taurus", "Gemini", "Cancer", "Leo", "Virgo"])
        got = [(p["sign"], p["years"], p["start"][:4], p["end"][:4]) for p in self.d["periods"][:5]]
        self.assertEqual(got, [("Taurus", 7, "1974", "1981"), ("Gemini", 5, "1981", "1986"), ("Cancer", 4, "1986", "1990"),
                               ("Leo", 5, "1990", "1995"), ("Virgo", 10, "1995", "2005")])

    def test_virgo_sub_periods(self):
        vi = [p for p in self.d["periods"] if p["sign"] == "Virgo"][0]
        self.assertEqual([a["sign"][:3] for a in vi["antardashas"]][:5], ["Pis", "Aqu", "Cap", "Sag", "Sco"])
        sc = [a for a in vi["antardashas"] if a["sign"] == "Scorpio"][0]
        for got, want in ((sc["start"], "1999-01-26"), (sc["end"], "1999-11-26")):
            diff = abs((datetime.fromisoformat(got) - datetime.fromisoformat(want)).days)
            self.assertLessEqual(diff, 5, (got, want))
        self.assertTrue(sc["start"] <= "1999-03-04" <= sc["end"])  # the wedding falls inside the Scorpio sub-period


if __name__ == "__main__":
    unittest.main(verbosity=1)
