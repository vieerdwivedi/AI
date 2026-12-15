"""Server layer: tool registry, every tool across places, options, errors, JSON safety, offline guarantee, speed."""

import json
import socket
import time
import unittest
from datetime import date, timedelta

from common import *  # noqa: F401,F403
import panchang_server as S

L = {"place_name": "Mumbai"}
EXPECTED_TOOLS = {
    "get_panchang", "get_panchang_at", "get_sun_moon_times", "get_limb_timeline", "get_muhurtas", "get_choghadiya", "get_hora",
    "get_lagna_table", "get_special_yogas", "get_chandra_tara_balam", "get_hindu_calendar", "get_month_panchang", "get_new_full_moons",
    "get_sankrantis", "find_hindu_date", "get_tithi_birthday", "find_element", "get_planet_positions", "get_festivals", "get_eclipses",
    "find_muhurta", "list_muhurta_activities", "find_place", "list_ayanamsas", "explain_term", "get_server_info",
    "get_sankalpa", "get_panchang_table",
}


def all_calls(loc):
    return {
        "get_panchang": lambda: S.get_panchang(loc, "2026-12-01"),
        "get_panchang_at": lambda: S.get_panchang_at(loc, "2026-12-01T10:00"),
        "get_sun_moon_times": lambda: S.get_sun_moon_times(loc, "2026-12-01"),
        "get_limb_timeline": lambda: S.get_limb_timeline(loc, "nakshatra", "2026-12-01", 3),
        "get_muhurtas": lambda: S.get_muhurtas(loc, "2026-12-01", include_grid=True),
        "get_choghadiya": lambda: S.get_choghadiya(loc, "2026-12-01"),
        "get_hora": lambda: S.get_hora(loc, "2026-12-01"),
        "get_lagna_table": lambda: S.get_lagna_table(loc, "2026-12-01"),
        "get_special_yogas": lambda: S.get_special_yogas(loc, "2026-12-01"),
        "get_chandra_tara_balam": lambda: S.get_chandra_tara_balam(loc, "2026-12-01", "Mesha", "Rohini"),
        "get_hindu_calendar": lambda: S.get_hindu_calendar(loc, "2026-12-01"),
        "get_month_panchang": lambda: S.get_month_panchang(loc, 2026, 12),
        "get_new_full_moons": lambda: S.get_new_full_moons(loc, "2026-11-01", "2027-01-31"),
        "get_sankrantis": lambda: S.get_sankrantis(loc, "2026-01-01", "2026-12-31"),
        "find_hindu_date": lambda: S.find_hindu_date(loc, "Kartika", "Shukla", "Ekadashi", "2026-01-01", 2),
        "get_tithi_birthday": lambda: S.get_tithi_birthday(loc, "1990-05-15T10:30", 2026, 2),
        "find_element": lambda: S.find_element(loc, "nakshatra", "Pushya", "2026-12-01", "2027-01-31"),
        "get_planet_positions": lambda: S.get_planet_positions(loc, "2026-12-01T10:00"),
        "get_festivals": lambda: S.get_festivals(loc, "2026-11-01", "2026-11-30", ["major", "ekadashi", "pradosh"]),
        "get_eclipses": lambda: S.get_eclipses(loc, "2026-01-01", "2027-12-31"),
        "find_muhurta": lambda: S.find_muhurta(loc, "vehicle_purchase", "2026-12-01", "2026-12-12", top_n=3),
        "get_sankalpa": lambda: S.get_sankalpa(loc, "2026-12-01T10:00"),
        "get_panchang_table": lambda: S.get_panchang_table(loc, "2026-12-01", "2026-12-07", "csv"),
    }


class TestRegistry(unittest.TestCase):
    def test_tools_registered(self):
        names = set(S._tool_names())
        self.assertEqual(names, EXPECTED_TOOLS)

    def test_every_tool_documented(self):
        for t in S.mcp._tool_manager.list_tools():
            self.assertGreater(len(t.description or ""), 40, t.name)

    def test_location_required_where_expected(self):
        tools = {t.name: t for t in S.mcp._tool_manager.list_tools()}
        for n in EXPECTED_TOOLS - {"list_muhurta_activities", "find_place", "list_ayanamsas", "explain_term", "get_server_info"}:
            self.assertIn("location", tools[n].parameters["properties"], n)
            self.assertIn("location", tools[n].parameters["required"], n)

    def test_server_info(self):
        info = S.get_server_info()
        self.assertEqual(set(info["tools"]), EXPECTED_TOOLS)
        self.assertIn(info["ephemeris"], ("swiss", "moshier"))


class TestAllToolsEverywhere(unittest.TestCase):
    def test_each_tool_each_city_json_safe(self):
        for city in ("Mumbai", "New Delhi", "London", "New York", "Sydney", "Singapore"):
            for name, call in all_calls({"place_name": city}).items():
                try:
                    res = call()
                except Exception as exc:  # noqa: BLE001
                    self.fail(f"{name} @ {city}: {type(exc).__name__}: {exc}")
                s = json.dumps(res, ensure_ascii=False)  # must be JSON serialisable
                self.assertGreater(len(s), 20, (name, city))
                self.assertNotIn("NaN", s)
                self.assertNotIn("Infinity", s)

    def test_explicit_coordinates(self):
        loc = {"latitude": 25.3176, "longitude": 82.9739}
        r = S.get_panchang(loc, "2026-12-01", sections=["panchang"])
        self.assertEqual(r["location"]["timezone"], "Asia/Kolkata")
        self.assertEqual(r["panchang"]["tithi"]["at_sunrise"], 23)

    def test_loc_as_string_or_model(self):
        a = S.get_panchang("Mumbai", "2026-12-01", sections=["panchang"])
        b = S.get_panchang(Location(place_name="Mumbai"), "2026-12-01", sections=["panchang"])
        self.assertEqual(a["panchang"]["tithi"]["at_sunrise"], b["panchang"]["tithi"]["at_sunrise"])


class TestOutputsConsistent(unittest.TestCase):
    def test_get_panchang_vs_limb_timeline(self):
        p = S.get_panchang(L, "2026-12-01")
        t = S.get_limb_timeline(L, "tithi", "2026-12-01", 1)
        self.assertEqual(p["panchang"]["tithi"]["list"][0]["end"], t["segments"][0]["end"])

    def test_moment_matches_day(self):
        p = S.get_panchang(L, "2026-12-01", sections=["panchang"])
        m = S.get_panchang_at(L, "2026-12-01T07:00")  # just after sunrise
        self.assertEqual(m["panchang"]["tithi"]["number"], p["panchang"]["tithi"]["list"][0]["number"])
        self.assertEqual(m["panchang"]["nakshatra"]["name"], p["panchang"]["nakshatra"]["list"][0]["name"])
        self.assertEqual(m["panchang"]["yoga"]["name"], p["panchang"]["yoga"]["list"][0]["name"])

    def test_before_sunrise_belongs_to_previous_day(self):
        m = S.get_panchang_at(L, "2026-12-01T03:00")
        self.assertEqual(m["panchang_day"], "2026-11-30")
        self.assertEqual(m["weekday"]["name"], "Monday")
        self.assertIsNotNone(m["before_sunrise_note"])
        m2 = S.get_panchang_at(L, "2026-12-01T09:00")
        self.assertEqual(m2["panchang_day"], "2026-12-01")
        self.assertIsNone(m2["before_sunrise_note"])

    def test_month_table_matches_daily(self):
        mt = S.get_month_panchang(L, 2026, 12)
        self.assertEqual(len(mt["days"]), 31)
        d = mt["days"][0]
        p = S.get_panchang(L, "2026-12-01", sections=["panchang"])
        self.assertEqual(d["tithi"]["name"], p["panchang"]["tithi"]["list"][0]["name"])
        self.assertEqual(d["nakshatra"]["end"], p["panchang"]["nakshatra"]["list"][0]["end"])
        self.assertEqual(S.get_month_panchang(L, 2024, 2)["days"][-1]["date"], "2024-02-29")  # leap year

    def test_festivals_vs_calendar(self):
        f = S.get_festivals({"place_name": "New Delhi"}, "2026-11-08", "2026-11-08", ["major"], "diwali")
        lakshmi = [e for e in f["events"] if e["name"].startswith("Diwali (Lakshmi")]
        self.assertEqual([e["date"] for e in lakshmi], ["2026-11-08"])
        self.assertTrue(all(e["date"] == "2026-11-08" for e in f["events"]))  # Choti Diwali coincides in 2026 (as on Drik)

    def test_sankrantis_tool(self):
        r = S.get_sankrantis({"place_name": "New Delhi"}, "2026-04-01", "2026-04-30")
        row = r["sankrantis"][0]
        self.assertEqual(row["sun_enters"], "Mesha")
        self.assertEqual(row["observed_date_sunset_rule"], "2026-04-14")
        self.assertEqual(row["month_first_day"]["bengali"], "2026-04-15")
        self.assertEqual(row["month_first_day"]["tamil"], "2026-04-14")

    def test_new_full_moons_tool(self):
        r = S.get_new_full_moons({"place_name": "New Delhi"}, "2026-05-01", "2026-06-30")
        kinds = [e["kind"] for e in r["events"]]
        self.assertEqual(kinds, ["Purnima (full moon)", "Amavasya (new moon)", "Purnima (full moon)", "Amavasya (new moon)", "Purnima (full moon)"])
        labels = {(e["kind"][:4], e["amanta_month"]) for e in r["events"]}
        self.assertTrue(any("Adhika" in m for _, m in labels))

    def test_limb_timeline_sunrise_markers(self):
        r = S.get_limb_timeline(L, "nakshatra", "2026-12-01", 3)
        for seg in r["segments"]:
            self.assertEqual([p["pada"] for p in seg["padas"]], [1, 2, 3, 4])
            self.assertIn("end_ghati_pala", seg)

    def test_sun_moon_times_twilight_order(self):
        r = S.get_sun_moon_times(L, "2026-12-01")["sun_moon"]
        tw = r["twilight"]
        self.assertLess(tw["astronomical"]["dawn"], tw["nautical"]["dawn"])
        self.assertLess(tw["nautical"]["dawn"], tw["civil"]["dawn"])
        self.assertLess(tw["civil"]["dawn"], r["sunrise"])
        self.assertLess(r["sunset"], tw["civil"]["dusk"])
        self.assertLess(tw["civil"]["dusk"], tw["nautical"]["dusk"])
        self.assertLess(tw["nautical"]["dusk"], tw["astronomical"]["dusk"])

    def test_muhurta_grid(self):
        g = S.get_muhurtas(L, "2026-12-01", include_grid=True)["muhurta_grid"]
        self.assertEqual((len(g["day"]), len(g["night"])), (15, 15))
        self.assertEqual(g["day"][7]["name"], "Vidhi (Abhijit)")
        self.assertEqual(g["night"][13]["name"], "Brahma")

    def test_ghati_pala_format(self):
        p = S.get_panchang(L, "2026-12-01", sections=["panchang"])
        self.assertRegex(p["panchang"]["tithi"]["list"][0]["end_ghati_pala"], r"^\d+ ghati \d+ pala$")


class TestOptions(unittest.TestCase):
    def test_purnimanta_primary(self):
        a = S.get_panchang(L, "2026-12-01", {"month_system": "purnimanta"}, sections=["calendar"])
        self.assertEqual(a["calendar"]["lunar_month"]["primary"], "Margashirsha")
        b = S.get_panchang(L, "2026-12-01", sections=["calendar"])
        self.assertEqual(b["calendar"]["lunar_month"]["primary"], "Kartika")

    def test_ayanamsa_changes_nakshatra_not_tithi(self):
        a = S.get_panchang(L, "2026-12-01", {"ayanamsa": "LAHIRI"}, sections=["panchang"])
        b = S.get_panchang(L, "2026-12-01", {"ayanamsa": "FAGAN_BRADLEY"}, sections=["panchang"])
        self.assertEqual(a["panchang"]["tithi"]["list"][0]["end"], b["panchang"]["tithi"]["list"][0]["end"])
        self.assertNotEqual(a["panchang"]["nakshatra"]["list"][0]["end"], b["panchang"]["nakshatra"]["list"][0]["end"])

    def test_sunrise_definition(self):
        a = S.get_sun_moon_times(L, "2026-12-01", {"sunrise_definition": "drik"})["sun_moon"]["sunrise"]
        b = S.get_sun_moon_times(L, "2026-12-01", {"sunrise_definition": "center"})["sun_moon"]["sunrise"]
        self.assertLess(a, b)

    def test_all_ayanamsas_run(self):
        from state import AYANAMSA_NAMES
        for n in AYANAMSA_NAMES:
            r = S.get_panchang(L, "2026-12-01", {"ayanamsa": n}, sections=["panchang"])
            self.assertTrue(1 <= r["panchang"]["tithi"]["list"][0]["number"] <= 30)

    def test_sections_filter(self):
        r = S.get_panchang(L, "2026-12-01", sections=["panchang", "calendar"])
        self.assertEqual(set(r), {"date", "weekday", "location", "ayanamsa", "summary", "panchang", "calendar"})


class TestErrors(unittest.TestCase):
    def check(self, fn, *args, contains=None, **kw):
        with self.assertRaises(ValueError) as cm:
            fn(*args, **kw)
        if contains:
            self.assertIn(contains.lower(), str(cm.exception).lower())

    def test_bad_inputs(self):
        self.check(S.get_panchang, {"place_name": "Atlantis"}, "2026-12-01", contains="gazetteer")
        self.check(S.get_panchang, L, "not-a-date", contains="date")
        self.check(S.get_panchang, L, "2026-12-01", {"ayanamsa": "xyz"}, contains="ayanamsa")
        self.check(S.get_panchang, L, "2026-12-01", sections=["bogus"], contains="sections")
        self.check(S.get_panchang_at, L, "tomorrow-ish", contains="date-time")
        self.check(S.get_limb_timeline, L, "tithi", "2026-12-01", 0, contains="days")
        self.check(S.get_limb_timeline, L, "tithi", "2026-12-01", 60, contains="days")
        self.check(S.get_month_panchang, L, 2026, 13, contains="month")
        self.check(S.get_new_full_moons, L, "2026-01-01", "2028-01-01", contains="too long")
        self.check(S.get_new_full_moons, L, "2026-02-01", "2026-01-01", contains="before")
        self.check(S.find_hindu_date, L, "Smarch", "Shukla", "5", contains="month")
        self.check(S.find_hindu_date, L, "Chaitra", "Shukla", "5", count=99, contains="count")
        self.check(S.get_chandra_tara_balam, L, "2026-12-01", contains="birth")
        self.check(S.get_chandra_tara_balam, L, "2026-12-01", "Ophiuchus", contains="sign")
        self.check(S.get_festivals, L, "2026-01-01", "2026-12-31", ["zzz"], contains="categories")
        self.check(S.get_festivals, L, "2025-01-01", "2026-12-31", contains="too long")
        self.check(S.find_muhurta, L, "skydiving", "2026-12-01", "2026-12-05", contains="activity")
        self.check(S.find_muhurta, L, "marriage", "2026-01-01", "2026-12-31", contains="too long")
        self.check(S.get_tithi_birthday, L, "1990-05-15T10:30", 2026, 99, contains="years")
        self.check(S.find_element, L, "yoga", "NotAYoga", "2026-12-01", "2026-12-31", contains="yoga")
        self.check(S.find_element, L, "karana", "Zzz", "2026-12-01", "2026-12-31", contains="karana")
        self.check(S.explain_term, "xyzzy", contains="no entry")
        self.check(S.find_place, "Atlantis", contains="gazetteer")

    def test_polar_error_is_clean(self):
        self.check(S.get_panchang, {"latitude": 78.22, "longitude": 15.65, "timezone": "Arctic/Longyearbyen"}, "2026-06-21", contains="polar")


class TestUtilities(unittest.TestCase):
    def test_find_place(self):
        r = S.find_place("Bombay")
        self.assertEqual((r["timezone"], round(r["latitude"], 2)), ("Asia/Kolkata", 19.08))
        self.assertGreater(len(S.find_place("?")["known_places"]), 150)

    def test_ayanamsas(self):
        r = S.list_ayanamsas()
        self.assertEqual(r["default"], "LAHIRI")
        lah = [x for x in r["ayanamsas"] if x["name"] == "LAHIRI"][0]["value_deg_now"]
        self.assertTrue(24.0 < lah < 24.6)

    def test_explain_term(self):
        self.assertIn("leap", S.explain_term("adhika masa")["meaning"].lower())
        self.assertEqual(S.explain_term("Rahu Kala")["term"], "rahu kala")
        self.assertIn("rahu kala", S.explain_term("list")["terms"])
        self.assertIn("meaning", S.explain_term("rahu"))  # partial match

    def test_activities(self):
        self.assertGreaterEqual(len(S.list_muhurta_activities()["activities"]), 12)


class TestOfflineAndSpeed(unittest.TestCase):
    def test_no_network_needed(self):
        real = socket.socket

        def blocked(*a, **k):
            raise AssertionError("network access attempted")

        socket.socket = blocked
        try:
            S.get_panchang({"place_name": "Pune"}, "2026-12-01")
            S.get_festivals({"place_name": "Pune"}, "2026-10-01", "2026-11-30", ["major"])
            S.find_muhurta({"place_name": "Pune"}, "general", "2026-12-01", "2026-12-07")
        finally:
            socket.socket = real

    def test_speed(self):
        t = time.time()
        S.get_panchang({"place_name": "Nashik"}, "2026-12-03")
        self.assertLess(time.time() - t, 3.0)
        t = time.time()
        S.get_month_panchang({"place_name": "Nashik"}, 2026, 12)
        self.assertLess(time.time() - t, 6.0)
        t = time.time()
        S.get_festivals({"place_name": "Nashik"}, "2026-01-01", "2026-12-31", ["major"])
        self.assertLess(time.time() - t, 10.0)

    def test_thread_safety(self):
        import concurrent.futures as cf
        locs = ["Mumbai", "New Delhi", "London", "Sydney"]
        def work(i):
            p = S.get_panchang({"place_name": locs[i % 4]}, "2026-12-01", {"ayanamsa": ["LAHIRI", "RAMAN"][i % 2]}, sections=["panchang"])
            return (locs[i % 4], i % 2, p["panchang"]["nakshatra"]["list"][0]["end"], p["panchang"]["tithi"]["list"][0]["number"])
        with cf.ThreadPoolExecutor(8) as ex:
            res = list(ex.map(work, range(24)))
        by_key = {}
        for city, a, end, tn in res:
            by_key.setdefault((city, a), set()).add((end, tn))
        for k, v in by_key.items():
            self.assertEqual(len(v), 1, f"inconsistent results under concurrency for {k}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
