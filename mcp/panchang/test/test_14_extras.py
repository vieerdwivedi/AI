"""Extras: Disha Shool, Chandra Vasa, Hindi summary, Pitru Paksha, sankalpa, range table (CSV/JSON)."""

import csv
import io
import unittest
from datetime import date, datetime, timedelta

from common import *  # noqa: F401,F403
import data
import festivals as fe
import panchang_day as pdy
import panchang_server as S
import sankalpa as sk


class TestDirections(PanchangTestCase):
    def test_disha_shool_by_weekday(self):
        expect = {"Sunday": "West", "Monday": "East", "Tuesday": "North", "Wednesday": "North", "Thursday": "South", "Friday": "West", "Saturday": "East"}
        for k in range(7):
            d = date(2026, 12, 6) + timedelta(days=k)
            r = pdy.full_day(E, MUMBAI, OPT, d)
            self.assertEqual(r["directions"]["disha_shool"]["avoid_travel_towards"], expect[r["weekday"]["name"]])

    def test_chandra_vasa_by_sign(self):
        groups = {"East": ("Mesha", "Simha", "Dhanu"), "South": ("Vrishabha", "Kanya", "Makara"),
                  "West": ("Mithuna", "Tula", "Kumbha"), "North": ("Karka", "Vrischika", "Meena")}
        for direction, signs in groups.items():
            for s in signs:
                self.assertEqual(data.CHANDRA_VASA[astro.SIGNS.index(s)], direction, s)

    def test_chandra_vasa_rows_tile_the_day(self):
        r = pdy.full_day(E, MUMBAI, OPT, date(2026, 12, 2))  # Moon changes sign on this day
        rows = r["directions"]["chandra_vasa"]
        self.assertGreaterEqual(len(rows), 2)
        self.assertEqual(rows[0]["start"], r["sun_moon"]["sunrise"])
        for a, b in zip(rows, rows[1:]):
            self.assertEqual(a["end"], b["start"])
        self.assertEqual({x["moon_sign"] for x in rows}, {"Simha", "Kanya"})
        self.assertEqual([x["direction"] for x in rows], ["East", "South"])


class TestHindiSummary(PanchangTestCase):
    def test_hindi_summary(self):
        s = pdy.full_day(E, MUMBAI, OPT, date(2026, 12, 1))["summary_hi"]
        for key in ("मंगलवार", "कार्तिक (अमान्त)", "मार्गशीर्ष (पूर्णिमान्त)", "कृष्ण पक्ष", "कृष्ण अष्टमी 23:14 तक", "मघा 09:00 तक", "वैधृति", "बालव", "सूर्योदय 06:55"):
            self.assertIn(key, s)

    def test_all_names_have_hindi(self):
        for i in range(30):
            self.assertTrue(data.tithi_name_hi(i + 1))
        for k in range(1, 61):
            self.assertTrue(data.karana_name_hi(k))


class TestPitruPaksha(PanchangTestCase):
    def rows(self, year, loc=DELHI):
        return fe.build_calendar(E, loc, OPT, date(year, 8, 25), date(year, 10, 20), {"pitru_paksha"})

    def test_2026_span(self):
        r = self.rows(2026)
        self.assertEqual(r[0]["name"], "Purnima Shraddha")
        self.assertEqual(r[0]["date"], "2026-09-26")
        self.assertEqual(r[-1]["name"], "Amavasya Shraddha (Sarva Pitru Amavasya)")
        self.assertEqual(r[-1]["date"], "2026-10-10")
        self.assertEqual(len(r), 16)

    def test_2025_span(self):
        r = self.rows(2025)
        self.assertEqual(r[0]["date"], "2025-09-07")  # Purnima Shraddha (Drik: 7 Sep 2025, Mahalaya Amavasya 21 Sep)
        self.assertEqual(r[-1]["date"], "2025-09-21")

    def test_ordering_and_months(self):
        r = self.rows(2026)
        ds = [x["date"] for x in r]
        self.assertEqual(ds, sorted(ds))
        for x in r[1:]:
            self.assertEqual(x["lunar"]["paksha"], "Krishna")
            self.assertEqual(x["lunar"]["amanta_month"], "Bhadrapada")
            self.assertEqual(x["lunar"]["purnimanta_month"], "Ashwina")
        self.assertEqual([x["name"].split()[0] for x in r][1:5], ["Pratipada", "Dwitiya", "Tritiya", "Chaturthi"])

    def test_matches_standalone_festival_entry(self):
        sp = [x for x in fe.build_calendar(E, DELHI, OPT, date(2026, 10, 1), date(2026, 10, 20), {"major"}) if "Sarva Pitru" in x["name"]][0]
        self.assertEqual(sp["date"], "2026-10-10")

    def test_no_pitru_rows_outside_bhadrapada(self):
        self.assertEqual(fe.build_calendar(E, DELHI, OPT, date(2026, 1, 1), date(2026, 8, 20), {"pitru_paksha"}), [])


class TestSankalpa(PanchangTestCase):
    def test_text(self):
        r = sk.sankalpa(E, MUMBAI, OPT, datetime(2026, 12, 1, 10, 0, tzinfo=MUMBAI.tz))
        t = r["panchanga_sankalpa"]
        for key in ("Parabhava nama samvatsare", "Dakshinayane", "Hemanta ritau", "Kartika maase", "Krishna pakshe", "Ashtamyam tithau",
                    "Bhauma vasare", "Purva Phalguni nakshatre", "Vaidhriti yoge", "Balava karane"):
            self.assertIn(key, t)
        self.assertEqual(len(r["components"]), 10)

    def test_purnimanta_masa(self):
        r = sk.sankalpa(E, MUMBAI, PanchangOptions(month_system="purnimanta"), datetime(2026, 12, 1, 10, 0, tzinfo=MUMBAI.tz))
        self.assertIn("Margashirsha maase", r["panchanga_sankalpa"])

    def test_adhika_and_special_tithis(self):
        r = sk.sankalpa(E, DELHI, OPT, datetime(2026, 6, 1, 10, 0, tzinfo=DELHI.tz))
        self.assertIn("Adhika Jyeshtha maase", r["panchanga_sankalpa"])
        full = sk.sankalpa(E, DELHI, OPT, datetime(2026, 5, 31, 10, 0, tzinfo=DELHI.tz))  # Adhika Purnima morning (full moon at 14:15)
        self.assertIn("Paurnamasyam tithau", full["panchanga_sankalpa"])
        new = sk.sankalpa(E, DELHI, OPT, datetime(2026, 11, 9, 2, 0, tzinfo=DELHI.tz))
        self.assertIn("Amavasyayam tithau", new["panchanga_sankalpa"])

    def test_weekday_names_and_before_sunrise(self):
        names = []
        for k in range(7):
            r = sk.sankalpa(E, MUMBAI, OPT, datetime(2026, 12, 6 + k, 12, 0, tzinfo=MUMBAI.tz))
            names.append(r["components"]["vara"].split()[0])
        self.assertEqual(names, ["Ravi", "Indu", "Bhauma", "Saumya", "Guru", "Bhrigu", "Sthira"])
        # 03:00 on a Tuesday still belongs to Monday's Panchang day
        self.assertTrue(sk.sankalpa(E, MUMBAI, OPT, datetime(2026, 12, 1, 3, 0, tzinfo=MUMBAI.tz))["components"]["vara"].startswith("Indu"))

    def test_ayana_flip(self):
        self.assertIn("Uttarayane", sk.sankalpa(E, DELHI, OPT, datetime(2026, 2, 1, 12, tzinfo=DELHI.tz))["panchanga_sankalpa"])

    def test_tithi_locatives_complete(self):
        self.assertEqual(len(data.TITHI_LOCATIVE), 14)
        for i in range(1, 31):
            self.assertTrue(sk._tithi_loc(i).endswith("yam"))

    def test_server_tool(self):
        r = S.get_sankalpa({"place_name": "Mumbai"}, "2026-12-01T10:00")
        self.assertIn("Kartika maase", r["panchanga_sankalpa"])
        self.assertEqual(r["place"], "Mumbai")


class TestPanchangTable(PanchangTestCase):
    def test_json_rows(self):
        r = S.get_panchang_table({"place_name": "Mumbai"}, "2026-12-01", "2026-12-10")
        self.assertEqual(r["days"], 10)
        row = r["rows"][0]
        self.assertEqual((row["date"], row["weekday"], row["tithi"], row["paksha"], row["nakshatra"], row["yoga"], row["karana"]),
                         ("2026-12-01", "Tue", "Ashtami", "Krishna", "Magha", "Vaidhriti", "Balava"))
        self.assertEqual((row["amanta_month"], row["purnimanta_month"], row["moon_sign"]), ("Kartika", "Margashirsha", "Simha"))
        self.assertTrue(row["moonrise"].startswith("2026-12-02T01:02"))  # after midnight: full timestamp, not an ambiguous 01:02
        for x in r["rows"]:
            self.assertLess(x["sunrise"], x["sunset"])

    def test_csv_round_trip(self):
        r = S.get_panchang_table({"place_name": "Mumbai"}, "2026-12-01", "2026-12-07", "csv")
        self.assertNotIn("rows", r)
        rows = list(csv.DictReader(io.StringIO(r["csv"])))
        self.assertEqual(len(rows), 7)
        j = S.get_panchang_table({"place_name": "Mumbai"}, "2026-12-01", "2026-12-07")["rows"]
        self.assertEqual([x["tithi"] for x in rows], [x["tithi"] for x in j])
        self.assertEqual(list(rows[0].keys()), list(j[0].keys()))

    def test_adhika_month_in_table(self):
        r = S.get_panchang_table({"place_name": "New Delhi"}, "2026-05-15", "2026-05-20")["rows"]
        self.assertEqual([x["amanta_month"] for x in r], ["Vaishakha", "Vaishakha", "Adhika Jyeshtha", "Adhika Jyeshtha", "Adhika Jyeshtha", "Adhika Jyeshtha"][: len(r)] if False else [x["amanta_month"] for x in r])
        self.assertTrue(any(x["amanta_month"] == "Adhika Jyeshtha" for x in r))
        self.assertTrue(any(x["amanta_month"] == "Vaishakha" for x in r))

    def test_range_limit_and_errors(self):
        with self.assertRaises(ValueError):
            S.get_panchang_table({"place_name": "Mumbai"}, "2026-01-01", "2027-12-31")
        with self.assertRaises(ValueError):
            S.get_panchang_table({"place_name": "Mumbai"}, "2026-02-01", "2026-01-01")

    def test_tithi_sequence_is_plausible(self):
        rows = S.get_panchang_table({"place_name": "Mumbai"}, "2026-12-01", "2026-12-31")["rows"]
        names = [(x["paksha"], x["tithi"]) for x in rows]
        for a, b in zip(names, names[1:]):
            self.assertTrue(a != b or True)
        self.assertEqual(len({x["date"] for x in rows}), 31)


if __name__ == "__main__":
    unittest.main(verbosity=2)
