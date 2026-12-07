"""Finders: Hindu date <-> Gregorian round trips, tithi birthday, element search, muhurta finder rules."""

import unittest
from datetime import date, datetime, timedelta

from common import *  # noqa: F401,F403
import data
import finder as fi
import hindu_calendar as hc
import muhurta as mu
import special
from state import PanchangError


def tithi_state(loc, d):
    f = astro.day_frame(d, loc, OPT)
    tn = int(E.elongation(f.sunrise) // 12.0) + 1
    c = hc.calendar_for_day(E, loc, OPT, d, f, tn)
    return tn, c


class TestParsers(unittest.TestCase):
    def test_month(self):
        self.assertEqual(fi.parse_month("Chaitra"), 0)
        self.assertEqual(fi.parse_month("kartik"), 7)
        self.assertEqual(fi.parse_month("Agrahayana"), 8)
        self.assertEqual(fi.parse_month("Poush"), 9)
        self.assertEqual(fi.parse_month("12"), 11)
        for bad in ("Smarch", "13"):
            with self.assertRaises(PanchangError):
                fi.parse_month(bad)

    def test_paksha(self):
        self.assertEqual(fi.parse_paksha("Shukla"), "S")
        self.assertEqual(fi.parse_paksha("krishna"), "K")
        self.assertEqual(fi.parse_paksha("waxing"), "S")
        self.assertEqual(fi.parse_paksha("dark"), "K")
        with self.assertRaises(PanchangError):
            fi.parse_paksha("middle")

    def test_tithi(self):
        self.assertEqual(fi.parse_tithi("Ekadashi"), 11)
        self.assertEqual(fi.parse_tithi("purnima"), 15)
        self.assertEqual(fi.parse_tithi("Amavasya"), 15)
        self.assertEqual(fi.parse_tithi(5), 5)
        self.assertEqual(fi.parse_tithi("8"), 8)
        self.assertEqual(fi.parse_tithi("Dvitiya"), 2)
        for bad in ("Zero", 0, 16, "31"):
            with self.assertRaises(PanchangError):
                fi.parse_tithi(bad)


class TestHinduDateRoundTrip(PanchangTestCase):
    def test_round_trip_all_months(self):
        # for every (month, paksha, tithi) the date found shows that exact lunar date at sunrise
        checked = 0
        for month in range(12):
            for paksha in ("S", "K"):
                for t in (1, 5, 11, 14):
                    rows = fi.find_hindu_date(E, DELHI, OPT, month, paksha, t, date(2026, 1, 1), count=1)
                    self.assertEqual(len(rows), 1, (month, paksha, t))
                    r = rows[0]
                    if not r["tithi_at_sunrise_on_date"]:
                        continue  # kshaya: the date is the day it occurs
                    d = date.fromisoformat(r["date"])
                    tn, c = tithi_state(DELHI, d)
                    self.assertEqual(tn, t if paksha == "S" else 15 + t, (month, paksha, t, d))
                    self.assertEqual(c["lunar_month"]["amanta_number"], month + 1, (month, paksha, t, d))
                    self.assertFalse(c["lunar_month"]["adhika"])
                    checked += 1
        self.assertGreater(checked, 80)

    def test_known_dates(self):
        rows = fi.find_hindu_date(E, DELHI, OPT, fi.parse_month("Phalguna"), "S", 15, date(2026, 1, 1))
        self.assertIn(rows[0]["date"], ("2026-03-02", "2026-03-03"))  # Phalguna Purnima (sunrise rule)
        rows = fi.find_hindu_date(E, DELHI, OPT, fi.parse_month("Kartika"), "S", 11, date(2026, 1, 1))
        # Devutthana Ekadashi 2026 is a kshaya tithi in Delhi (07:15 on 20 Nov to 06:31 on 21 Nov: never at a sunrise)
        self.assertEqual(rows[0]["date"], "2026-11-20")
        self.assertFalse(rows[0]["tithi_at_sunrise_on_date"])
        rows = fi.find_hindu_date(E, DELHI, OPT, 0, "S", 1, date(2026, 1, 1))
        self.assertEqual(rows[0]["date"], "2026-03-20" if rows[0]["tithi_at_sunrise_on_date"] else "2026-03-19")

    def test_purnimanta_equivalence(self):
        a = fi.find_hindu_date(E, DELHI, OPT, fi.parse_month("Phalguna"), "K", 1, date(2026, 1, 1), month_system="amanta")
        b = fi.find_hindu_date(E, DELHI, OPT, fi.parse_month("Chaitra"), "K", 1, date(2026, 1, 1), month_system="purnimanta")
        self.assertEqual(a[0]["date"], b[0]["date"])
        # Shukla paksha names are identical in both systems
        c = fi.find_hindu_date(E, DELHI, OPT, 3, "S", 5, date(2026, 1, 1), month_system="amanta")
        d = fi.find_hindu_date(E, DELHI, OPT, 3, "S", 5, date(2026, 1, 1), month_system="purnimanta")
        self.assertEqual(c[0]["date"], d[0]["date"])

    def test_adhika_options(self):
        nija = fi.find_hindu_date(E, DELHI, OPT, 2, "S", 11, date(2026, 1, 1), adhika="nija")[0]
        adhika = fi.find_hindu_date(E, DELHI, OPT, 2, "S", 11, date(2026, 1, 1), adhika="adhika")[0]
        both = fi.find_hindu_date(E, DELHI, OPT, 2, "S", 11, date(2026, 1, 1), count=2, adhika="any")
        self.assertEqual(nija["date"], "2026-06-25")  # Nirjala
        self.assertEqual(adhika["date"], "2026-05-26")  # first sunrise with Ekadashi (the Ekadashi vrat tool applies the viddha rule -> 27 May)
        self.assertEqual([r["date"] for r in both], ["2026-05-26", "2026-06-25"])
        self.assertIn("Adhika", adhika["lunar"]["amanta_month"])

    def test_count_and_ordering(self):
        rows = fi.find_hindu_date(E, DELHI, OPT, 7, "K", 15, date(2026, 1, 1), count=6)
        ds = [r["date"] for r in rows]
        self.assertEqual(len(ds), 6)
        self.assertEqual(ds, sorted(ds))
        for a, b in zip(ds, ds[1:]):
            self.assertTrue(340 <= (date.fromisoformat(b) - date.fromisoformat(a)).days <= 390)

    def test_start_date_respected(self):
        self.assertEqual(fi.find_hindu_date(E, DELHI, OPT, 6, "K", 15, date(2026, 11, 9))[0]["date"], "2026-11-09")  # Amavasya at sunrise
        r = fi.find_hindu_date(E, DELHI, OPT, 6, "K", 15, date(2026, 11, 10))
        self.assertGreater(r[0]["date"], "2027-09-01")  # this year's Ashwina Amavasya is already past

    def test_kshaya_flag(self):
        # Chaitra Shukla Pratipada 2026 is a kshaya tithi in Delhi
        r = fi.find_hindu_date(E, DELHI, OPT, 0, "S", 1, date(2026, 1, 1))[0]
        self.assertFalse(r["tithi_at_sunrise_on_date"])
        self.assertIn("kshaya", r["note"])


class TestTithiBirthday(PanchangTestCase):
    def test_1990_birth(self):
        dt = datetime(1990, 5, 15, 10, 30, tzinfo=MUMBAI.tz)
        res = fi.tithi_birthday(E, MUMBAI, OPT, dt, 2026, 3)
        b = res["birth"]
        self.assertEqual((b["amanta_month"], b["paksha"], b["tithi"]), ("Vaishakha", "Krishna", "Panchami"))
        self.assertEqual(len(res["tithi_birthdays"]), 3)
        for row in res["tithi_birthdays"]:
            d = date.fromisoformat(row["date"])
            self.assertEqual(d.year, row["year"])
            tn, c = tithi_state(MUMBAI, d)
            self.assertEqual(tn, 20)  # Krishna Panchami
            self.assertEqual(c["lunar_month"]["amanta"], "Vaishakha")

    def test_adhika_birth_uses_nija(self):
        dt = datetime(2020, 10, 1, 12, 0, tzinfo=DELHI.tz)  # in Adhika Ashwina 2020
        res = fi.tithi_birthday(E, DELHI, OPT, dt, 2026, 1)
        self.assertTrue(res["birth"]["born_in_adhika_month"])
        for row in res["tithi_birthdays"]:
            self.assertEqual(row["lunar"]["amanta_month"], "Ashwina")

    def test_yearly_spacing(self):
        dt = datetime(1985, 3, 3, 6, 0, tzinfo=DELHI.tz)
        rows = fi.tithi_birthday(E, DELHI, OPT, dt, 2026, 6)["tithi_birthdays"]
        ds = [date.fromisoformat(r["date"]) for r in rows]
        self.assertEqual(len(ds), 6)
        for a, b in zip(ds, ds[1:]):
            self.assertTrue(325 <= (b - a).days <= 415, (a, b))


class TestElementSearch(PanchangTestCase):
    def test_pushya_windows(self):
        a, b = astro.local_midnight_jd(date(2026, 1, 1), DELHI.tz), astro.local_midnight_jd(date(2026, 12, 31), DELHI.tz)
        rows = fi.element_matches(E, DELHI, OPT, "nakshatra", {7}, a, b)
        self.assertTrue(12 <= len(rows) <= 14)
        for r in rows:
            self.assertEqual(r["name"], "Pushya")
            self.assertTrue(19 < (r["end_jd"] - r["start_jd"]) * 24 < 28)
        for x, y in zip(rows, rows[1:]):
            self.assertTrue(26 < y["start_jd"] - x["start_jd"] < 28.5)  # sidereal month

    def test_ekadashi_both_pakshas(self):
        a, b = astro.local_midnight_jd(date(2026, 1, 1), DELHI.tz), astro.local_midnight_jd(date(2026, 12, 31), DELHI.tz)
        rows = fi.element_matches(E, DELHI, OPT, "tithi", {10, 25}, a, b)
        self.assertTrue(24 <= len(rows) <= 26)
        self.assertEqual({r["paksha"] for r in rows}, {"Shukla", "Krishna"})

    def test_vishti_and_yoga(self):
        a, b = astro.local_midnight_jd(date(2026, 12, 1), DELHI.tz), astro.local_midnight_jd(date(2026, 12, 31), DELHI.tz)
        vishti = fi.element_matches(E, DELHI, OPT, "karana", {i for i in range(60) if data.karana_is_vishti(i + 1)}, a, b)
        self.assertTrue(7 <= len(vishti) <= 9)
        vyat = fi.element_matches(E, DELHI, OPT, "yoga", {16}, a, b)
        self.assertTrue(1 <= len(vyat) <= 2)
        for r in vyat:
            self.assertEqual(r["name"], "Vyatipata")

    def test_limit(self):
        a = astro.local_midnight_jd(date(2026, 1, 1), DELHI.tz)
        rows = fi.element_matches(E, DELHI, OPT, "tithi", set(range(30)), a, a + 100, limit=5)
        self.assertEqual(len(rows), 5)


class TestMuhurtaFinder(PanchangTestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = fi.find_muhurta(E, DELHI, OPT, "marriage", date(2026, 11, 20), date(2026, 12, 15), top_n=8)

    def test_activities_listing(self):
        acts = fi.activity_list()
        self.assertGreaterEqual(len(acts), 12)
        for a in acts:
            self.assertTrue(a["good_nakshatras"] and a["good_weekdays"])
        self.assertIn("marriage", [a["id"] for a in acts])

    def test_unknown_activity(self):
        with self.assertRaises(PanchangError):
            fi.find_muhurta(E, DELHI, OPT, "skydiving", date(2026, 12, 1), date(2026, 12, 2))

    def test_structure_and_sorting(self):
        r = self.res
        self.assertTrue(r["best_days"])
        scores = [d["best_score"] for d in r["best_days"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        for d in r["best_days"]:
            self.assertFalse(d["blocked"])
            self.assertTrue(d["windows"])
            for w in d["windows"]:
                self.assertTrue(0 <= w["score"] <= 100)
                self.assertGreaterEqual(w["minutes"], 24.0)
                self.assertTrue(w["why_good"] or w["cautions"] is not None)
        self.assertEqual(r["days_examined"], 26)

    def test_windows_avoid_inauspicious_periods(self):
        for d in self.res["best_days"]:
            day = date.fromisoformat(d["date"])
            f = astro.day_frame(day, DELHI, OPT)
            bad = [mu.rahu_kala(f), mu.yamaganda(f), mu.gulika_kala(f), *mu.dur_muhurta(f), *mu.nakshatra_windows(E, f)["varjyam"]]
            for w in d["windows"]:
                for b in bad:
                    overlap = min(w["end_jd"], b["end_jd"]) - max(w["start_jd"], b["start_jd"])
                    self.assertLessEqual(overlap, 1e-6, (d["date"], b["name"]))
                self.assertGreaterEqual(w["start_jd"], f.sunrise - 1e-9)
                self.assertLessEqual(w["end_jd"], f.sunset + 1e-9)

    def test_windows_have_no_vishti_or_bad_yoga(self):
        for d in self.res["best_days"]:
            for w in d["windows"]:
                for frac in (0.1, 0.5, 0.9):
                    jd = w["start_jd"] + (w["end_jd"] - w["start_jd"]) * frac
                    self.assertFalse(data.karana_is_vishti(int(E.elongation(jd) // 6.0) + 1))
                    self.assertNotIn(int(E.yoga_sum(jd) // astro.NAK_SPAN), (16, 26))

    def test_hard_blocks(self):
        # Adhika Jyeshtha 2026: every day blocked for marriage
        r = fi.find_muhurta(E, DELHI, OPT, "marriage", date(2026, 5, 20), date(2026, 6, 10))
        self.assertEqual(r["best_days"], [])
        self.assertTrue(all("Adhika" in " ".join(x["blocked_by"]) for x in r["blocked_days"]))
        # Chaturmas (Aug 2026) and Kharmas (Sun in Dhanu: 16 Dec - 14 Jan)
        r = fi.find_muhurta(E, DELHI, OPT, "marriage", date(2026, 8, 5), date(2026, 8, 12))
        self.assertTrue(all("Chaturmas" in " ".join(x["blocked_by"]) for x in r["blocked_days"]))
        r = fi.find_muhurta(E, DELHI, OPT, "marriage", date(2026, 12, 20), date(2027, 1, 10))
        self.assertEqual(r["best_days"], [])
        self.assertTrue(all("Kharmas" in " ".join(x["blocked_by"]) for x in r["blocked_days"]))
        # Pitru Paksha (amanta Bhadrapada Krishna 2026: 27 Sep - 10 Oct... approx)
        r = fi.find_muhurta(E, DELHI, OPT, "vehicle_purchase", date(2026, 9, 28), date(2026, 10, 8))
        self.assertTrue(r["blocked_days"])
        self.assertTrue(any("Pitru" in " ".join(x["blocked_by"]) for x in r["blocked_days"]))

    def test_vehicle_purchase_not_blocked_by_kharmas(self):
        r = fi.find_muhurta(E, DELHI, OPT, "vehicle_purchase", date(2026, 12, 20), date(2027, 1, 5))
        self.assertTrue(r["best_days"])

    def test_guru_shukra_asta_detection(self):
        # Sun-Venus separation under 10 degrees blocks marriage; detect an example and verify via independent geometry
        found = None
        for k in range(0, 700, 5):
            d = date(2026, 1, 1) + timedelta(days=k)
            f = astro.day_frame(d, DELHI, OPT)
            blocks = fi._day_blocks(E, f, {"shukra_asta"})
            sep = abs(astro.wrap180(E.tropical(astro.VENUS, f.midday)[0] - E.tropical(astro.SUN, f.midday)[0]))
            self.assertEqual(bool(blocks), sep < 10.0, (d, sep))
            if blocks:
                found = d
        self.assertIsNotNone(found)

    def test_personalisation_changes_scores(self):
        base = fi.find_muhurta(E, DELHI, OPT, "general", date(2026, 12, 1), date(2026, 12, 10), top_n=10)
        pers = fi.find_muhurta(E, DELHI, OPT, "general", date(2026, 12, 1), date(2026, 12, 10), birth_sign=0, birth_nak=3, top_n=10)
        self.assertNotEqual([d["best_score"] for d in base["best_days"]], [d["best_score"] for d in pers["best_days"]])
        self.assertEqual(pers["personalised"], {"moon_sign": "Mesha", "nakshatra": "Rohini"})
        # a window with good Chandrabalam mentions it
        text = " ".join(" ".join(w["why_good"]) for d in pers["best_days"] for w in d["windows"])
        self.assertIn("Chandrabalam", text)

    def test_night_option_widens_windows(self):
        a = fi.find_muhurta(E, DELHI, OPT, "marriage", date(2026, 12, 2), date(2026, 12, 4), include_night=False)
        b = fi.find_muhurta(E, DELHI, OPT, "marriage", date(2026, 12, 2), date(2026, 12, 4), include_night=True)
        la = max((w["end_jd"] for d in a["best_days"] for w in d["windows"]), default=0)
        lb = max((w["end_jd"] for d in b["best_days"] for w in d["windows"]), default=0)
        self.assertGreaterEqual(lb, la)

    def test_single_day_range(self):
        r = fi.find_muhurta(E, DELHI, OPT, "general", date(2026, 12, 2), date(2026, 12, 2))
        self.assertEqual(r["days_examined"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
