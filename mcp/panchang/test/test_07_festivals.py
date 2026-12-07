"""Festivals and vratas: 2025 and 2026 reference dates (Drik Panchang, New Delhi), counts, rules, invariants."""

import unittest
from datetime import date, timedelta

from common import *  # noqa: F401,F403
from common import minutes_between
import data
import festivals as fe
from state import PanchangError

MAJOR = {"major", "jayanti", "vrat", "sankranti", "regional"}

REF_2026 = {
    "Makar Sankranti": "2026-01-14", "Vasant Panchami": "2026-01-23", "Maha Shivaratri": "2026-02-15",
    "Holika Dahan": "2026-03-03", "Holi (Rangwali": "2026-03-04", "Ugadi": "2026-03-19", "Rama Navami": "2026-03-26",
    "Hanuman Jayanti": "2026-04-02", "Akshaya Tritiya": "2026-04-19", "Buddha Purnima": "2026-05-01",
    "Shani Jayanti": "2026-05-16", "Vat Savitri": "2026-05-16", "Guru Purnima": "2026-07-29", "Raksha Bandhan": "2026-08-28",
    "Janmashtami (Smarta)": "2026-09-04", "Ganesh Chaturthi": "2026-09-14", "Sharad Navratri": "2026-10-11",
    "Durga Ashtami": "2026-10-19", "Maha Navami": "2026-10-19", "Vijayadashami": "2026-10-20", "Karwa Chauth": "2026-10-29",
    "Dhanteras": "2026-11-06", "Diwali": "2026-11-08", "Kartik Purnima": "2026-11-24", "Mithuna Sankranti": "2026-06-15",
}
REF_2025 = {
    "Makar Sankranti": "2025-01-14", "Vasant Panchami": "2025-02-02", "Ratha Saptami": "2025-02-04", "Maha Shivaratri": "2025-02-26",
    "Holika Dahan": "2025-03-13", "Holi (Rangwali": "2025-03-14", "Ugadi": "2025-03-30", "Rama Navami": "2025-04-06",
    "Hanuman Jayanti": "2025-04-12", "Akshaya Tritiya": "2025-04-30", "Buddha Purnima": "2025-05-12", "Vat Savitri": "2025-05-26",
    "Shani Jayanti": "2025-05-27", "Ganga Dussehra": "2025-06-05", "Rath Yatra": "2025-06-27", "Guru Purnima": "2025-07-10",
    "Nag Panchami": "2025-07-29", "Raksha Bandhan": "2025-08-09", "Janmashtami (Smarta)": "2025-08-15",
    "Janmashtami (Vaishnava": "2025-08-16", "Ganesh Chaturthi": "2025-08-27", "Anant Chaturdashi": "2025-09-06",
    "Sharad Navratri": "2025-09-22", "Durga Ashtami": "2025-09-30", "Maha Navami": "2025-10-01", "Vijayadashami": "2025-10-02",
    "Sharad Purnima": "2025-10-06", "Karwa Chauth": "2025-10-10", "Dhanteras": "2025-10-18", "Diwali": "2025-10-20",
    "Govardhan": "2025-10-22", "Bhai Dooj": "2025-10-23", "Chhath": "2025-10-27", "Tulsi Vivah": "2025-11-02",
    "Kartik Purnima": "2025-11-05",
}


def cal(year, cats=MAJOR, loc=DELHI, search=None):
    return fe.build_calendar(E, loc, OPT, date(year, 1, 1), date(year, 12, 31), set(cats), search)


def find(rows, key):
    return [r for r in rows if key.lower() in r["name"].lower()]


class TestReferenceDates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r26, cls.r25 = cal(2026), cal(2025)

    def _check(self, rows, ref):
        for key, want in ref.items():
            hits = find(rows, key)
            self.assertTrue(hits, f"{key} missing")
            self.assertIn(want, [h["date"] for h in hits], f"{key}: got {[h['date'] for h in hits]}, Drik {want}")

    def test_2026(self):
        self._check(self.r26, REF_2026)

    def test_2025(self):
        self._check(self.r25, REF_2025)

    def test_known_adhika_difference_is_documented(self):
        # 2026 has Adhika Jyeshtha: Ganga Dussehra is placed in the regular (nija) month, so it falls in late June, not 25 May
        d = find(self.r26, "Ganga Dussehra")[0]["date"]
        self.assertTrue("2026-06-15" <= d <= "2026-07-14", d)
        self.assertIn("nija", fe.__doc__.lower())


class TestStructure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = cal(2026)

    def test_sorted_unique_and_fields(self):
        keys = [(r["date"], r["name"]) for r in self.rows]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(len(keys), len(set(keys)))
        for r in self.rows:
            for f in ("name", "category", "date", "weekday"):
                self.assertIn(f, r)
            self.assertEqual(r["weekday"], data.VARA_EN[date.fromisoformat(r["date"]).isoweekday() % 7])

    def test_dates_inside_requested_range(self):
        rows = fe.build_calendar(E, DELHI, OPT, date(2026, 10, 1), date(2026, 10, 31), MAJOR)
        self.assertTrue(rows)
        for r in rows:
            self.assertTrue("2026-10-01" <= r["date"] <= "2026-10-31")

    def test_chunking_consistency(self):
        # a festival's date does not depend on the range it is asked within
        whole = {(r["name"], r["date"]) for r in cal(2026)}
        parts = set()
        for a, b in ((date(2026, 1, 1), date(2026, 4, 15)), (date(2026, 4, 16), date(2026, 8, 15)), (date(2026, 8, 16), date(2026, 12, 31))):
            parts |= {(r["name"], r["date"]) for r in fe.build_calendar(E, DELHI, OPT, a, b, MAJOR)}
        self.assertEqual(whole, parts)

    def test_diwali_week_order(self):
        names = ["Dhanteras", "Naraka Chaturdashi", "Diwali", "Govardhan", "Bhai Dooj"]
        for year in (2025, 2026, 2027):
            rows = cal(year)
            ds = [find(rows, n)[0]["date"] for n in names]
            self.assertEqual(ds, sorted(ds), (year, ds))
            self.assertLessEqual((date.fromisoformat(ds[-1]) - date.fromisoformat(ds[0])).days, 6)

    def test_navratri_sequence(self):
        for year in (2025, 2026):
            rows = cal(year)
            a = date.fromisoformat(find(rows, "Sharad Navratri")[0]["date"])
            d = date.fromisoformat(find(rows, "Vijayadashami")[0]["date"])
            self.assertTrue(8 <= (d - a).days <= 10, (year, a, d))

    def test_raksha_bandhan_avoids_bhadra(self):
        for year in (2025, 2026, 2027):
            r = find(cal(year), "Raksha Bandhan")[0]
            self.assertTrue(r["observance"]["rule"].startswith(("aparahna", "day")), r)

    def test_holika_then_holi(self):
        for year in (2024, 2025, 2026, 2027):
            rows = cal(year)
            h, o = find(rows, "Holika Dahan")[0], find(rows, "Holi (Rangwali")[0]
            self.assertEqual((date.fromisoformat(o["date"]) - date.fromisoformat(h["date"])).days, 1)

    def test_search_filter(self):
        rows = cal(2026, search="diwali")
        self.assertTrue(rows and all("diwali" in r["name"].lower() for r in rows))

    def test_gujarati_new_year_follows_diwali(self):
        r = cal(2026)
        self.assertEqual((date.fromisoformat(find(r, "Govardhan")[0]["date"]) - date.fromisoformat(find(r, "Diwali")[0]["date"])).days, 1)


class TestFamilies(unittest.TestCase):
    def test_ekadashi_counts(self):
        # a calendar year holds 24-25 Ekadashis (the 26-Ekadashi count belongs to the 384-day lunar year with an adhika month)
        self.assertIn(len(cal(2025, {"ekadashi"})), (24, 25))
        e26 = cal(2026, {"ekadashi"})
        self.assertIn(len(e26), (24, 25, 26))
        names = [r["name"] for r in e26]
        self.assertIn("Padmini Ekadashi", names)
        self.assertIn("Parama Ekadashi", names)
        self.assertNotIn("Padmini Ekadashi", [r["name"] for r in cal(2025, {"ekadashi"})])

    DRIK_DELHI_2026 = {  # Vaishnava (ISKCON list) dates, Drik Panchang, New Delhi
        "Jaya": "2026-01-29", "Vijaya": "2026-02-13", "Amalaki": "2026-02-27", "Papmochani": "2026-03-15", "Kamada": "2026-03-29",
        "Varuthini": "2026-04-13", "Mohini": "2026-04-27", "Apara": "2026-05-13", "Padmini": "2026-05-27", "Parama": "2026-06-11",
        "Nirjala": "2026-06-25", "Yogini": "2026-07-11", "Devshayani": "2026-07-25", "Kamika": "2026-08-09", "Aja": "2026-09-07",
        "Parivartini": "2026-09-22", "Indira": "2026-10-06", "Papankusha": "2026-10-22", "Rama": "2026-11-05",
        "Devutthana": "2026-11-21", "Utpanna": "2026-12-04", "Mokshada": "2026-12-20",
    }

    def test_ekadashi_dates_2026_match_drik(self):
        rows = cal(2026, {"ekadashi"})
        for key, want in self.DRIK_DELHI_2026.items():
            hit = [r for r in rows if r["name"].startswith(key)]
            self.assertEqual(len(hit), 1, key)
            self.assertEqual(hit[0]["vaishnava_date"], want, key)

    def test_smarta_differs_from_vaishnava_when_expected(self):
        e = {r["name"]: r for r in cal(2026, {"ekadashi"})}
        self.assertEqual((e["Yogini Ekadashi"]["smarta_date"], e["Yogini Ekadashi"]["vaishnava_date"]), ("2026-07-10", "2026-07-11"))
        self.assertEqual((e["Devutthana (Prabodhini) Ekadashi"]["smarta_date"], e["Devutthana (Prabodhini) Ekadashi"]["vaishnava_date"]), ("2026-11-20", "2026-11-21"))
        self.assertEqual(e["Padmini Ekadashi"]["smarta_date"], "2026-05-27")  # first day Dashami-viddha: rejected by every tradition

    def test_ekadashi_tithi_times_match_drik(self):
        e = {r["name"]: r for r in cal(2026, {"ekadashi"})}
        from common import hhmm
        self.assertEqual(hhmm(e["Vijaya Ekadashi"]["tithi_start_jd"], DELHI)[:4], "12:2")  # Drik 12:22 -> 14:25
        self.assertLess(abs(minutes_between(e["Vijaya Ekadashi"]["tithi_end_jd"], DELHI, date(2026, 2, 13), 14, 25)), 2.0)
        self.assertLess(abs(minutes_between(e["Padmini Ekadashi"]["tithi_start_jd"], DELHI, date(2026, 5, 26), 5, 10)), 2.0)
        self.assertLess(abs(minutes_between(e["Padmini Ekadashi"]["tithi_end_jd"], DELHI, date(2026, 5, 27), 6, 21)), 2.0)

    def test_vijaya_parana_date(self):
        e = {r["name"]: r for r in cal(2026, {"ekadashi"})}["Vijaya Ekadashi"]
        self.assertEqual(e["parana_smarta"]["date"], "2026-02-14")  # Drik: parana 14 Feb, Hari Vasara ends ~08:25

    def test_ekadashi_record_consistency(self):
        for r in cal(2026, {"ekadashi"}):
            s, v = date.fromisoformat(r["smarta_date"]), date.fromisoformat(r["vaishnava_date"])
            self.assertIn((v - s).days, (0, 1))
            p = r["parana_smarta"]
            self.assertEqual(date.fromisoformat(p["date"]), s + timedelta(days=1))
            self.assertLessEqual(p["start_jd"], p["end_jd"])
            self.assertGreater(p["start_jd"], r["tithi_end_jd"] - 2.0)
            self.assertEqual(r["lunar"]["tithi"], "Ekadashi")
            self.assertGreater(r["tithi_end_jd"], r["tithi_start_jd"])

    def test_ekadashi_every_14_16_days(self):
        ds = sorted({date.fromisoformat(r["smarta_date"]) for r in cal(2026, {"ekadashi"})})
        for a, b in zip(ds, ds[1:]):
            self.assertTrue(13 <= (b - a).days <= 17, (a, b))

    def test_pradosh_sankashti_purnima_amavasya_counts(self):
        self.assertTrue(23 <= len(cal(2025, {"pradosh"})) <= 27)
        self.assertTrue(11 <= len(cal(2025, {"sankashti"})) <= 14)
        self.assertTrue(11 <= len(cal(2025, {"purnima"})) <= 14)
        self.assertTrue(11 <= len(cal(2025, {"amavasya"})) <= 14)
        self.assertTrue(10 <= len(cal(2025, {"masik_shivaratri"})) <= 12)  # Maha Shivaratri listed separately
        self.assertEqual(len(cal(2025, {"sankranti"})), 12)

    def test_pradosh_names_by_weekday(self):
        for r in cal(2026, {"pradosh"}):
            wd = r["weekday"]
            if wd == "Monday":
                self.assertEqual(r["name"], "Soma Pradosh Vrat")
            elif wd == "Tuesday":
                self.assertEqual(r["name"], "Bhauma Pradosh Vrat")
            elif wd == "Saturday":
                self.assertEqual(r["name"], "Shani Pradosh Vrat")
            else:
                self.assertEqual(r["name"], "Pradosh Vrat")
            self.assertEqual(r["lunar"]["tithi"], "Trayodashi")

    def test_sankashti_at_moonrise_and_angarki(self):
        rows = cal(2026, {"sankashti"})
        for r in rows:
            self.assertEqual(r["lunar"]["tithi"], "Chaturthi")
            self.assertEqual(r["lunar"]["paksha"], "Krishna")
            if r["weekday"] == "Tuesday":
                self.assertTrue(r["name"].startswith("Angarki"))
            self.assertIn(r["observance"]["rule"][:8], ("moonrise", "day (tit"))

    def test_amavasya_variants(self):
        for r in cal(2026, {"amavasya"}):
            self.assertEqual(r["lunar"]["tithi"], "Amavasya")
            if r["weekday"] == "Monday":
                self.assertEqual(r["name"], "Somvati Amavasya")

    def test_all_family_rows_use_correct_tithi(self):
        for cat, tithi in (("purnima", "Purnima"), ("vinayaka_chaturthi", "Chaturthi"), ("skanda_shashthi", "Shashthi"), ("masik_shivaratri", "Chaturdashi")):
            rows = cal(2026, {cat})
            self.assertTrue(rows, cat)
            for r in rows:
                self.assertEqual(r["lunar"]["tithi"], tithi, cat)


class TestAdhikaYear(unittest.TestCase):
    def test_no_ordinary_festival_inside_adhika_month(self):
        rows = fe.build_calendar(E, DELHI, OPT, date(2026, 5, 18), date(2026, 6, 14), {"major", "jayanti"})
        self.assertEqual([r["name"] for r in rows if "Sankranti" not in r["name"]], [])

    def test_vratas_continue_in_adhika_month(self):
        rows = fe.build_calendar(E, DELHI, OPT, date(2026, 5, 18), date(2026, 6, 14), {"ekadashi", "pradosh", "purnima"})
        cats = {r["category"] for r in rows}
        self.assertEqual(cats, {"ekadashi", "pradosh", "purnima"})
        for r in rows:
            self.assertIn("Adhika", r["lunar"]["amanta_month"])

    def test_kshaya_tithi_handled(self):
        # Ugadi 2026: Pratipada begins after sunrise on 19 Mar and ends before sunrise on 20 Mar -> falls back to the day it occurs
        r = find(cal(2026), "Ugadi")[0]
        self.assertEqual(r["date"], "2026-03-19")
        self.assertTrue(r["observance"]["rule"].startswith("day"))


class TestOtherPlacesAndOptions(unittest.TestCase):
    def test_overseas_dates_can_shift(self):
        # New York is 9.5-10.5 hours behind India: sunrise-based days differ, results stay within one day of Delhi
        d_in = {r["name"]: r["date"] for r in cal(2026, {"major"}, DELHI)}
        d_ny = {r["name"]: r["date"] for r in cal(2026, {"major"}, NEWYORK)}
        common_names = set(d_in) & set(d_ny)
        self.assertGreater(len(common_names), 25)
        for n in common_names:
            self.assertLessEqual(abs((date.fromisoformat(d_in[n]) - date.fromisoformat(d_ny[n])).days), 1, n)

    def test_mumbai_matches_delhi_for_most(self):
        a = {r["name"]: r["date"] for r in cal(2026, {"major"}, DELHI)}
        b = {r["name"]: r["date"] for r in cal(2026, {"major"}, MUMBAI)}
        same = sum(1 for n in a if n in b and a[n] == b[n])
        self.assertGreater(same / len(a), 0.9)

    def test_unknown_category(self):
        import panchang_server as S
        with self.assertRaises(ValueError):
            S.get_festivals({"place_name": "Delhi"}, "2026-01-01", "2026-12-31", ["nonsense"])

    def test_eclipse_category(self):
        import panchang_server as S
        r = S.get_festivals({"place_name": "Mumbai"}, "2026-01-01", "2026-12-31", ["eclipse"])
        self.assertTrue(all(e["category"] == "eclipse" for e in r["events"]))
        types = [(e["name"][:6], e["type"]) for e in r["events"]]
        self.assertIn(("Surya ", "Annular"), types)
        self.assertIn(("Chandr", "Total"), types)
        self.assertNotIn("Penumbral", [t for _, t in types])


if __name__ == "__main__":
    unittest.main(verbosity=2)
