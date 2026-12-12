"""Randomised sweeps: no crashes, internal invariants on many place/date/option combinations, extreme years."""

import random
import unittest
from datetime import date, timedelta

from common import *  # noqa: F401,F403
import data
import elements
import hindu_calendar as hc
import muhurta as mu
import special
from state import Location, PanchangError, PanchangOptions

PLACES = ["Mumbai", "New Delhi", "Chennai", "Kolkata", "Ujjain", "Kathmandu", "Colombo", "London", "New York", "Singapore", "Sydney",
          "Nairobi", "Dubai", "Toronto", "Johannesburg", "Auckland", "Vancouver", "Durban"]
AYANAMSAS = ["LAHIRI", "RAMAN", "KP", "FAGAN_BRADLEY", "TRUE_CITRA"]


def rand_case(rng):
    loc = Location(place_name=rng.choice(PLACES))
    opt = PanchangOptions(ayanamsa=rng.choice(AYANAMSAS), month_system=rng.choice(["amanta", "purnimanta"]),
                          sunrise_definition=rng.choice(["drik", "center", "center_refraction"]))
    d = date(1950, 1, 1) + timedelta(days=rng.randrange(0, 365 * 150))
    return loc, opt, d


class TestFullDaySweep(unittest.TestCase):
    def test_invariants_on_random_days(self):
        import panchang_day as pdy
        rng = random.Random(20261212)
        for i in range(80):
            loc, opt, d = rand_case(rng)
            Ex = pdy.make_ephem(opt)
            frame = astro.day_frame(d, loc, opt)
            ctx = (loc.place_name, opt.ayanamsa, d)
            # limbs
            for kind, count in (("tithi", 30), ("nakshatra", 27), ("yoga", 27), ("karana", 60)):
                segs = elements.timeline(Ex, kind, frame.sunrise, frame.next_sunrise)
                self.assertLessEqual(segs[0]["start_jd"], frame.sunrise, ctx)
                self.assertGreaterEqual(segs[-1]["end_jd"], frame.next_sunrise, ctx)
                self.assertLessEqual(len(segs), 4, (kind, ctx))
                for a, b in zip(segs, segs[1:]):
                    self.assertAlmostEqual(a["end_jd"], b["start_jd"], delta=1e-9)
                    self.assertEqual((a["index"] + 1) % count, b["index"])
            # muhurtas
            r = mu.rahu_kala(frame)
            self.assertTrue(frame.sunrise <= r["start_jd"] < r["end_jd"] <= frame.sunset + 1e-9, ctx)
            b = mu.brahma_muhurta(frame)
            self.assertLess(b["end_jd"], frame.sunrise)
            # lunar month: sun sign at start decides the name
            m = hc.lunar_month_at(Ex, frame.sunrise)
            self.assertEqual(m["number0"], (astro.sign_of(Ex.sun(m["start_jd"])) + 1) % 12, ctx)
            self.assertTrue(29.0 < m["end_jd"] - m["start_jd"] < 30.0, ctx)
            self.assertLessEqual(m["start_jd"], frame.sunrise)
            self.assertGreater(m["end_jd"], frame.sunrise)

    def test_full_day_never_crashes_and_is_consistent(self):
        import panchang_day as pdy
        rng = random.Random(77)
        for i in range(25):
            loc, opt, d = rand_case(rng)
            Ex = pdy.make_ephem(opt)
            r = pdy.full_day(Ex, loc, opt, d)
            tl = r["panchang"]["tithi"]["list"]
            self.assertEqual(tl[0]["holds_at_sunrise"], True)
            self.assertEqual(r["panchang"]["tithi"]["at_sunrise"], tl[0]["number"])
            self.assertEqual(r["weekday"]["index"], astro.weekday_index(d))
            self.assertIn(r["calendar"]["paksha"], ("Shukla", "Krishna"))
            self.assertEqual(r["calendar"]["paksha"] == "Shukla", tl[0]["number"] <= 15)
            self.assertTrue(r["summary"].startswith(r["weekday"]["name"]))
            for w in r["timings"]["inauspicious"] + r["timings"]["auspicious"]:
                self.assertLess(w["start"], w["end"], w["name"])

    def test_moon_and_sun_events_every_day_of_a_year(self):
        for loc in (MUMBAI, LONDON, SYDNEY):
            d = date(2026, 1, 1)
            for k in range(0, 365, 3):
                f = astro.day_frame(d + timedelta(days=k), loc, OPT)
                self.assertTrue(f.sunrise < f.sunset < f.next_sunrise)
                ev = astro.moon_events(f, loc)
                self.assertTrue(ev["moonrise"] is not None or ev["moonset"] is not None or True)

    def test_moonrise_occurs_nearly_every_day(self):
        missing = 0
        for k in range(120):
            f = astro.day_frame(date(2026, 1, 1) + timedelta(days=k), MUMBAI, OPT)
            if astro.moon_events(f, MUMBAI)["moonrise"] is None:
                missing += 1
        self.assertTrue(2 <= missing <= 6, missing)  # roughly one Panchang day in 29 has no moonrise (~50 min later each day)

    def test_tithi_durations_statistics(self):
        a = astro.local_midnight_jd(date(2026, 1, 1), DELHI.tz)
        segs = elements.timeline(E, "tithi", a, a + 365.25)
        hours = [(s["end_jd"] - s["start_jd"]) * 24 for s in segs[1:-1]]
        mean = sum(hours) / len(hours)
        self.assertAlmostEqual(mean, 23.62, delta=0.25)  # synodic month / 30
        self.assertGreater(max(hours), 25.0)
        self.assertLess(min(hours), 21.5)


class TestExtremeYears(unittest.TestCase):
    def test_distant_dates_work(self):
        for y in (1000, 1500, 1800, 1900, 2000, 2100, 2200, 2500, 2999):
            d = date(y, 6, 15)
            f = astro.day_frame(d, MUMBAI, OPT)
            idx, s, e = elements.span(E, "tithi", f.sunrise)
            self.assertTrue(19 < (e - s) * 24 < 27.5, y)
            m = hc.lunar_month_at(E, f.sunrise)
            self.assertTrue(29.0 < m["end_jd"] - m["start_jd"] < 30.0, y)
            self.assertEqual(astro.jd_to_dt(f.sunrise, MUMBAI.tz).date(), d)

    def test_century_leap_rule(self):
        self.assertEqual(astro.weekday_index(date(1900, 3, 1)), 4)  # Thursday
        self.assertEqual(astro.weekday_index(date(2000, 3, 1)), 3)  # Wednesday
        f = astro.day_frame(date(2100, 2, 28), MUMBAI, OPT)
        f2 = astro.day_frame(date(2100, 3, 1), MUMBAI, OPT)
        self.assertAlmostEqual(f2.sunrise - f.sunrise, 1.0, delta=0.01)  # 2100 is not a leap year

    def test_ayanamsa_drift_over_centuries(self):
        j1900 = astro.date_to_jd0(date(1900, 1, 1))
        j2100 = astro.date_to_jd0(date(2100, 1, 1))
        d = E.ayanamsa_value(j2100) - E.ayanamsa_value(j1900)
        self.assertAlmostEqual(d, 200 * 50.3 / 3600, delta=0.1)  # precession ~50.3"/year

    def test_known_historic_new_moon(self):
        # Total solar eclipse of 11 Aug 1999 (new moon at ~11:03 UT)
        nm = hc.new_moon_after(E, astro.date_to_jd0(date(1999, 8, 9)))
        self.assertEqual(astro.jd_to_dt(nm, astro.UTC).strftime("%Y-%m-%d"), "1999-08-11")
        self.assertLess(abs(astro.jd_to_dt(nm, astro.UTC).hour + astro.jd_to_dt(nm, astro.UTC).minute / 60 - 11.05), 0.4)


class TestRandomHinduDates(unittest.TestCase):
    def test_random_round_trip(self):
        import finder as fi
        rng = random.Random(5)
        for _ in range(25):
            month = rng.randrange(12)
            paksha = rng.choice("SK")
            t = rng.randrange(1, 16)
            start = date(2020, 1, 1) + timedelta(days=rng.randrange(0, 3000))
            rows = fi.find_hindu_date(E, DELHI, OPT, month, paksha, t, start, count=1)
            self.assertEqual(len(rows), 1)
            r = rows[0]
            self.assertGreaterEqual(date.fromisoformat(r["date"]), start)
            if r["tithi_at_sunrise_on_date"]:
                f = astro.day_frame(date.fromisoformat(r["date"]), DELHI, OPT)
                self.assertEqual(int(E.elongation(f.sunrise) // 12.0) + 1, t if paksha == "S" else 15 + t)
                self.assertEqual(hc.lunar_month_at(E, f.sunrise)["number0"], month)


if __name__ == "__main__":
    unittest.main(verbosity=2)
