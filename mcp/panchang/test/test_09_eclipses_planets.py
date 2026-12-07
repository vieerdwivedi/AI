"""Eclipses (global list, local visibility, Sutak) and planet positions."""

import unittest
from datetime import date, datetime, timezone

import swisseph as swe

from common import *  # noqa: F401,F403
import data
import eclipses as ecl
import planets as pl


def ecl_list(loc, a, b):
    return ecl.eclipses(E, loc, astro.local_midnight_jd(a, loc.tz), astro.local_midnight_jd(b, loc.tz))


class TestEclipseList(PanchangTestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = ecl_list(MUMBAI, date(2026, 1, 1), date(2027, 12, 31))

    def test_expected_events_2026_2027(self):
        got = [(r["body"][:5], r["type"], astro.jd_to_dt(r["maximum_jd"], astro.UTC).strftime("%Y-%m-%d")) for r in self.rows]
        expected = [
            ("Surya", "Annular", "2026-02-17"), ("Chand", "Total", "2026-03-03"), ("Surya", "Total", "2026-08-12"),
            ("Chand", "Partial", "2026-08-28"), ("Surya", "Annular", "2027-02-06"), ("Chand", "Penumbral", "2027-02-20"),
            ("Chand", "Penumbral", "2027-07-18"), ("Surya", "Total", "2027-08-02"), ("Chand", "Penumbral", "2027-08-17"),
        ]
        self.assertEqual(len(got), len(expected), got)
        for g, e in zip(got, expected):
            self.assertEqual(g[:2], e[:2])
            self.assertLessEqual(abs((date.fromisoformat(g[2]) - date.fromisoformat(e[2])).days), 1, (g, e))

    def test_sorted(self):
        ts = [r["maximum_jd"] for r in self.rows]
        self.assertEqual(ts, sorted(ts))

    def test_solar_eclipses_at_new_moon_lunar_at_full(self):
        for r in self.rows:
            e = E.elongation(r["maximum_jd"])
            if r["body"].startswith("Surya"):
                self.assertLess(min(e, 360 - e), 3.0, r["type"])
            else:
                self.assertLess(abs(e - 180.0), 3.0, r["type"])

    def test_context_fields(self):
        for r in self.rows:
            self.assertIn(r["moon_nakshatra"], data.NAKSHATRA)
            self.assertIn(r["moon_sign"], astro.SIGNS)
            self.assertIn(r["pada"], (1, 2, 3, 4))


class TestVisibilityAndSutak(PanchangTestCase):
    def test_mumbai_march_2026_lunar(self):
        r = [x for x in ecl_list(MUMBAI, date(2026, 3, 1), date(2026, 3, 5)) if x["body"].startswith("Chand")][0]
        self.assertTrue(r["visible_here"])  # the Moon rises during the eclipse
        self.assertFalse(r["maximum_visible_here"])
        sutak = r["sutak_begins_jd"]
        self.assertClock(sutak, MUMBAI, date(2026, 3, 3), 6, 20, tol=2.0, msg="Sutak (Drik 06:20)")
        self.assertAlmostEqual(r["partial_begin_jd"] - sutak, 9 / 24, places=9)

    def test_not_visible_cases(self):
        rows = ecl_list(MUMBAI, date(2026, 1, 1), date(2026, 12, 31))
        feb = [x for x in rows if x["type"] == "Annular"][0]
        aug_solar = [x for x in rows if x["body"].startswith("Surya") and x["type"] == "Total"][0]
        aug_lunar = [x for x in rows if x["type"] == "Partial"][0]
        for r in (feb, aug_solar, aug_lunar):
            self.assertFalse(r["visible_here"])
            self.assertNotIn("sutak_begins_jd", r)

    def test_solar_2027_visible_partial_in_mumbai(self):
        r = [x for x in ecl_list(MUMBAI, date(2027, 7, 25), date(2027, 8, 10)) if x["body"].startswith("Surya")][0]
        self.assertTrue(r["visible_here"])
        loc = r["local"]
        self.assertTrue(0.0 < loc["obscuration_pct"] < 100.0)
        self.assertGreater(loc["sun_altitude_at_max_deg"], 0)
        self.assertLess(loc["begin_jd"], loc["maximum_jd"] < loc["end_jd"] and loc["maximum_jd"])
        self.assertAlmostEqual(r["sutak_begins_jd"], loc["begin_jd"] - 0.5, places=9)

    def test_penumbral_not_religious(self):
        for r in ecl_list(MUMBAI, date(2027, 2, 1), date(2027, 3, 1)):
            if r["type"] == "Penumbral":
                self.assertFalse(r["religiously_observed"])
                self.assertNotIn("sutak_begins_jd", r)

    def test_location_changes_visibility(self):
        # the total solar eclipse of 12 Aug 2026 crosses Spain/Iceland: visible (partially) from London, not from Mumbai
        london = [x for x in ecl_list(LONDON, date(2026, 8, 10), date(2026, 8, 14)) if x["body"].startswith("Surya")][0]
        mumbai = [x for x in ecl_list(MUMBAI, date(2026, 8, 10), date(2026, 8, 14)) if x["body"].startswith("Surya")][0]
        self.assertTrue(london["visible_here"])
        self.assertFalse(mumbai["visible_here"])
        self.assertGreater(london["local"]["obscuration_pct"], 50)

    def test_range_filter(self):
        self.assertEqual(ecl_list(MUMBAI, date(2026, 4, 1), date(2026, 7, 31)), [])


class TestPlanets(PanchangTestCase):
    def positions(self, dt):
        return {p["name"]: p for p in pl.positions(E, astro.dt_to_jd(dt))}

    def test_sun_at_makar_sankranti(self):
        s = hc_sankranti = None
        import hindu_calendar as hc
        s = hc.sankrantis(E, astro.local_midnight_jd(date(2026, 1, 1), DELHI.tz), astro.local_midnight_jd(date(2026, 2, 1), DELHI.tz))[0]
        p = {x["name"]: x for x in pl.positions(E, s["jd"] + 1e-5)}
        self.assertEqual(p["Sun"]["sign"], "Makara")
        self.assertLess(p["Sun"]["degrees_in_sign"], 0.001)

    def test_dec_2026_snapshot(self):
        p = self.positions(datetime(2026, 12, 1, 10, 0, tzinfo=MUMBAI.tz))
        self.assertEqual(p["Sun"]["sign"], "Vrischika")
        self.assertEqual(p["Moon"]["sign"], "Simha")
        self.assertEqual(p["Moon"]["nakshatra"], "Purva Phalguni")  # Magha ended at 09:00
        self.assertEqual(p["Jupiter"]["sign"], "Simha")  # Jupiter entered Leo in late October 2026
        self.assertEqual(p["Saturn"]["sign"], "Meena")
        self.assertTrue(p["Saturn"]["retrograde"])
        for n in ("Sun", "Moon"):
            self.assertFalse(p[n]["retrograde"])

    def test_rahu_ketu(self):
        for dt in (datetime(2026, 12, 1, 10, tzinfo=MUMBAI.tz), datetime(2030, 3, 3, 3, tzinfo=MUMBAI.tz)):
            p = self.positions(dt)
            self.assertAlmostEqual(astro.wrap180(p["Rahu"]["longitude"] - p["Ketu"]["longitude"]), 180.0 if False else astro.wrap180(180.0), delta=1e-4) if False else None
            self.assertAlmostEqual(abs(astro.wrap180(p["Rahu"]["longitude"] - p["Ketu"]["longitude"])), 180.0, places=4)
            self.assertTrue(p["Rahu"]["retrograde"] and p["Ketu"]["retrograde"])

    def test_true_vs_mean_node_close(self):
        jd = astro.dt_to_jd(datetime(2026, 12, 1, 10, tzinfo=MUMBAI.tz))
        t = {x["name"]: x for x in pl.positions(E, jd, True)}["Rahu"]["longitude"]
        m = {x["name"]: x for x in pl.positions(E, jd, False)}["Rahu"]["longitude"]
        self.assertLess(abs(astro.wrap180(t - m)), 2.0)

    def test_longitude_consistency(self):
        jd = astro.dt_to_jd(datetime(2026, 12, 1, 10, tzinfo=MUMBAI.tz))
        for p in pl.positions(E, jd):
            sign = astro.SIGNS.index(p["sign"])
            self.assertAlmostEqual(sign * 30.0 + p["degrees_in_sign"], p["longitude"], places=4)
            n, pada = astro.nakshatra_of(p["longitude"])
            self.assertEqual((p["nakshatra"], p["pada"]), (data.NAKSHATRA[n], pada))
            self.assertEqual(p["nakshatra_lord"], data.NAKSHATRA_LORD[n])

    def test_motion_signs(self):
        p = self.positions(datetime(2026, 12, 1, 10, tzinfo=MUMBAI.tz))
        self.assertTrue(12.0 < p["Moon"]["speed_deg_per_day"] < 15.5)
        self.assertTrue(0.95 < p["Sun"]["speed_deg_per_day"] < 1.03)

    def test_combustion_geometry(self):
        found_true = found_false = False
        for k in range(0, 365, 6):
            dt = datetime(2026, 1, 1, 12, tzinfo=timezone.utc) + __import__("datetime").timedelta(days=k)
            jd = astro.dt_to_jd(dt)
            sun = E.sun(jd)
            for p in pl.positions(E, jd):
                if p["name"] in ("Mercury", "Venus", "Mars", "Jupiter", "Saturn"):
                    sep = abs(astro.wrap180(p["longitude"] - sun))
                    if p["combust"]:
                        found_true = True
                        self.assertLess(sep, 17.5)
                    else:
                        found_false = True
                        self.assertGreater(sep, 7.9)
        self.assertTrue(found_true and found_false)

    def test_mercury_retrogrades_in_2026(self):
        count = 0
        prev = None
        for k in range(0, 365, 2):
            jd = astro.dt_to_jd(datetime(2026, 1, 1, 12, tzinfo=timezone.utc)) + k
            r = {p["name"]: p for p in pl.positions(E, jd)}["Mercury"]["retrograde"]
            if prev is False and r:
                count += 1
            prev = r
        self.assertIn(count, (3, 4))

    def test_sun_nakshatra_helper(self):
        import special
        jd = astro.dt_to_jd(datetime(2026, 12, 1, 10, tzinfo=MUMBAI.tz))
        s = special.sun_nakshatra(E, jd)
        self.assertEqual(s["name"], "Anuradha")  # Sun at ~14.8 deg Vrischika


if __name__ == "__main__":
    unittest.main(verbosity=2)
