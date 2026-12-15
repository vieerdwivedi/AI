"""Core helpers, input validation, ephemeris layer and knowledge-base tests."""

import pytest
from pydantic import ValidationError

from helpers import mk
import dosha_astro as A
import dosha_core as c
import dosha_engine as E
import dosha_knowledge as K

BIRTH = dict(date_of_birth="1990-05-15", time_of_birth="10:30", latitude=19.076, longitude=72.8777, timezone="Asia/Kolkata")


# ------------------------------------------------------------ core
def test_sign_index_accepts_names_indices_and_rejects_junk():
    assert c.sign_index("Aries") == 0 and c.sign_index("mesha") == 0 and c.sign_index("PISCES") == 11 and c.sign_index(7) == 7 and c.sign_index("11") == 11
    for bad in ("Ophiuchus", 12, -1, True, None):
        with pytest.raises(c.DoshaError):
            c.sign_index(bad)


def test_house_from_and_aspects():
    assert c.house_from(0, 0) == 1 and c.house_from(11, 0) == 12 and c.house_from(0, 11) == 2
    assert c.aspects_sign("Mars", 0, 3) and c.aspects_sign("Mars", 0, 6) and c.aspects_sign("Mars", 0, 7)
    assert c.aspects_sign("Jupiter", 0, 4) and c.aspects_sign("Jupiter", 0, 8) and not c.aspects_sign("Jupiter", 0, 3)
    assert c.aspects_sign("Saturn", 0, 2) and c.aspects_sign("Saturn", 0, 9) and not c.aspects_sign("Saturn", 0, 4)
    assert not c.aspects_sign("Rahu", 0, 6)


@pytest.mark.parametrize("lon,idx,pada", [(0.0, 0, 1), (3.4, 0, 2), (13.4, 1, 1), (359.99, 26, 4), (120.0 + 0.01, 9, 1),
                                          (40.0, 3, 1), (200.0, 15, 1), (120.0, 9, 1), (10.0, 0, 4), (240.0, 18, 1)])  # exact boundaries must not drift down
def test_nak_info(lon, idx, pada):
    r = c.nak_info(lon)
    assert (r["index"], r["pada"]) == (idx, pada)


def test_nakshatra_lords_follow_vimshottari_cycle():
    assert c.NAK_LORD[0] == "Ketu" and c.NAK_LORD[8] == "Mercury" and c.NAK_LORD[9] == "Ketu" and c.NAK_LORD[26] == "Mercury"
    assert {c.NAKSHATRAS[i] for i in c.GANDMOOL_NAKS} == {"Ashwini", "Ashlesha", "Magha", "Jyeshtha", "Moola", "Revati"}
    assert all(c.NAK_LORD[i] in ("Ketu", "Mercury") for i in c.GANDMOOL_NAKS)  # the classical rationale: Mercury/Ketu junction stars


def test_navamsa_sign_hand_cases():
    assert c.navamsa_sign(0, 0.0) == 0          # Aries 0deg -> Aries
    assert c.navamsa_sign(0, 29.9) == 8         # Aries last navamsa -> Sagittarius
    assert c.navamsa_sign(1, 0.0) == 9          # Taurus first -> Capricorn
    assert c.navamsa_sign(2, 0.0) == 6          # Gemini first -> Libra
    assert c.navamsa_sign(3, 0.0) == 3          # Cancer first -> Cancer


def test_manual_chart_requirements():
    with pytest.raises(c.DoshaError):
        c.chart_from_signs(0, {"Sun": 1})
    ch = c.chart_from_signs(0, {"Sun": 1, "Moon": 2, "Mars": 3, "Mercury": 4, "Jupiter": 5, "Venus": 1, "Saturn": 2, "Rahu": 0})
    assert ch.degrees_given is False and c.SIGNS_EN[ch.planets["Ketu"].sign] == "Libra"
    with pytest.raises(c.DoshaError):
        c.chart_from_signs(0, {"Sun": {"sign": 1, "degree": 30.0}, "Moon": 2, "Mars": 3, "Mercury": 4, "Jupiter": 5, "Venus": 1, "Saturn": 2, "Rahu": 0})


# ------------------------------------------------------------ ChartState validation
def test_state_rejects_incomplete_or_conflicting_input():
    with pytest.raises(ValidationError):
        A.ChartState(date_of_birth="1990-05-15")
    with pytest.raises(ValidationError):
        A.ChartState(**{**BIRTH, "timezone": "Mars/Olympus"})
    with pytest.raises(ValidationError):
        A.ChartState(**{k: v for k, v in BIRTH.items() if k != "timezone"})
    with pytest.raises(ValidationError):
        A.ChartState(**BIRTH, manual_lagna="Aries", manual_planets={"Sun": "Aries"})
    with pytest.raises(ValidationError):
        A.ChartState(manual_lagna="Aries")
    with pytest.raises(ValidationError):
        A.ChartState(**BIRTH, ayanamsa="NOPE")
    with pytest.raises(ValidationError):
        A.ChartState(**BIRTH, node="odd")
    with pytest.raises(ValidationError):
        A.ChartState(**BIRTH, surprise=1)


def test_state_accepts_offset_instead_of_timezone():
    s = A.ChartState(**{k: v for k, v in BIRTH.items() if k != "timezone"}, timezone_offset_hours=5.5)
    assert s.utc_datetime().hour == 5 and s.utc_datetime().minute == 0


# ------------------------------------------------------------ ephemeris
def test_birth_chart_matches_independent_expectations():
    ch = A.build_chart(A.ChartState(**BIRTH))
    sun = ch.planets["Sun"]
    assert c.SIGNS_EN[sun.sign] == "Taurus" and 0.0 <= sun.deg < 2.0      # 15 May: tropical ~24deg Taurus minus ~23.7deg Lahiri
    assert (ch.planets["Ketu"].lon - ch.planets["Rahu"].lon) % 360 == pytest.approx(180.0)
    assert ch.planets["Rahu"].retro and ch.planets["Ketu"].retro
    moon = ch.planets["Moon"]
    assert c.SIGNS_EN[moon.sign] == "Sagittarius" and moon.deg > 29.0


def test_ayanamsa_and_node_options_change_positions_sensibly():
    lah = A.build_chart(A.ChartState(**BIRTH)).planets["Sun"].lon
    ray = A.build_chart(A.ChartState(**BIRTH, ayanamsa="RAMAN")).planets["Sun"].lon
    assert 1.0 < c.angular_sep(lah, ray) < 2.0  # Raman ayanamsa differs from Lahiri by roughly 1.3-1.4 degrees in 1990
    t = A.build_chart(A.ChartState(**BIRTH, node="true")).planets["Rahu"].lon
    m = A.build_chart(A.ChartState(**BIRTH)).planets["Rahu"].lon
    assert abs(t - m) < 2.0


def test_manual_describe_warns_without_degrees():
    st = A.ChartState(manual_lagna="Aries", manual_planets={"Sun": "Taurus", "Moon": "Gemini", "Mars": "Cancer", "Mercury": "Leo", "Jupiter": "Virgo", "Venus": "Taurus", "Saturn": "Gemini", "Rahu": "Aries"})
    d = A.describe_chart(A.build_chart(st))
    assert "warning" in d and d["degrees_given"] is False


def test_scan_runs_and_has_expected_ids():
    r = E.scan_doshas(A.build_chart(A.ChartState(**BIRTH)))
    ids = {s["id"] for s in r["summary"]}
    assert ids == {"mangal", "kala_sarpa", "guru_chandal", "shrapit", "angarak", "surya_grahan", "chandra_grahan", "vish", "pitra_indicators", "kemadruma", "gandmool", "gandanta"}
    assert all(s["tier"] in K.TIERS for s in r["summary"])


def test_sensitivity_flags_a_moon_sign_boundary_and_validates():
    r = E.sensitivity(A.ChartState(**BIRTH), 30, 5)  # Moon at 29.84deg Sagittarius leaves the sign ~17 min later
    assert "chandra_grahan" in r["changes"] or "vish" in r["changes"]
    assert set(r["stable_ids"]).isdisjoint(r["changes"])
    with pytest.raises(c.DoshaError):
        E.sensitivity(A.ChartState(manual_lagna="Aries", manual_planets={"Sun": "Taurus", "Moon": "Gemini", "Mars": "Cancer", "Mercury": "Leo", "Jupiter": "Virgo",
                                                                          "Venus": "Taurus", "Saturn": "Gemini", "Rahu": "Aries"}))
    with pytest.raises(c.DoshaError):
        E.sensitivity(A.ChartState(**BIRTH), 10, 20)


def test_saturn_series_is_daily_and_signs_are_valid():
    from datetime import date
    s = A.saturn_sign_series(date(2020, 1, 1), date(2020, 1, 10))
    assert len(s) == 10 and all(0 <= x[1] <= 11 for x in s)


# ------------------------------------------------------------ edge cases found by probing
@pytest.mark.parametrize("lat,lon,tz", [(69.65, 18.96, "Europe/Oslo"), (89.9, 0.0, "UTC"), (-89.0, 0.0, "UTC"), (68.97, 33.09, "Europe/Moscow")])
def test_polar_latitudes_work_and_warn(lat, lon, tz):
    # Regression: Placidus houses raised swisseph.Error inside the polar circles; only the ascendant is needed.
    st = A.ChartState(**{**BIRTH, "latitude": lat, "longitude": lon, "timezone": tz})
    ch = A.build_chart(st)
    assert 0 <= ch.lagna <= 11
    r = E.scan_doshas(ch)
    assert any("polar circle" in w for w in r["warnings"]) and "warning" in A.describe_chart(ch)


def test_no_polar_warning_at_mid_latitudes():
    assert not any("polar" in w for w in E.scan_doshas(A.build_chart(A.ChartState(**BIRTH)))["warnings"])


def test_ascendant_does_not_depend_on_house_system():
    import swisseph as swe
    jd = A.julian_day_ut(A.ChartState(**BIRTH).utc_datetime())
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    placidus = swe.houses_ex(jd, 19.076, 72.8777, b"P", swe.FLG_SIDEREAL)[1][0]
    assert A.sidereal_ascendant(jd, 19.076, 72.8777) == pytest.approx(placidus % 360.0, abs=1e-6)


def test_years_outside_supported_range_are_rejected_with_clear_errors():
    from datetime import date
    for y in ("0999-01-01", "3000-01-01", "9000-06-01"):
        with pytest.raises(ValidationError, match="between 1000 and 2999"):
            A.ChartState(**{**BIRTH, "date_of_birth": y})
    with pytest.raises(c.DoshaError, match="years 1000-2999"):
        A.saturn_sign_series(date(2020, 1, 1), date(9000, 1, 1))
    with pytest.raises(c.DoshaError):
        E.sade_sati_timeline(8, date(500, 1, 1), date(600, 1, 1))


def test_sade_sati_status_lookahead_clamps_at_the_end_of_range():
    from datetime import date
    # The 8-year lookahead would run past year 2999; it must clamp instead of raising, and report no change it could not see.
    r = E.sade_sati_status(8, date(2999, 12, 1))
    assert r["date"] == "2999-12-01" and r["saturn_sign"] in c.SIGNS_EN
    last = E.sade_sati_status(8, date(2999, 12, 31))
    assert last["date"] == "2999-12-31" and last["next_phase_change_within_8y"] is None


def test_dst_gap_and_fold_times_build_without_error():
    for d, t in (("2021-03-14", "02:30"), ("2021-11-07", "01:30")):
        ch = A.build_chart(A.ChartState(**{**BIRTH, "latitude": 40.7, "longitude": -74.0, "timezone": "America/New_York", "date_of_birth": d, "time_of_birth": t}))
        assert 0 <= ch.lagna <= 11


# ------------------------------------------------------------ knowledge
def test_every_topic_is_well_formed_and_explainable():
    ids = {t["id"] for t in K.TOPICS}
    assert len(ids) == len(K.TOPICS)
    for t in K.TOPICS:
        assert t["tier"] in K.TIERS and len(t["text"]) > 150
    for name, topic_ids in K.EXPLAIN.items():
        assert set(topic_ids) <= ids, name
        assert K.explain_dosha(name)["topics"]


def test_explain_accepts_spaced_names_and_rejects_unknown():
    assert K.explain_dosha("Kala Sarpa")["dosha"] == "kala_sarpa"
    assert K.explain_dosha("guru-chandal")["dosha"] == "guru_chandal"
    with pytest.raises(c.DoshaError):
        K.explain_dosha("nonsense")


def test_search_and_listing():
    assert K.search_knowledge("Kala Sarpa classics")["results"][0]["id"].startswith("kala_sarpa")
    assert K.search_knowledge("ghatika")["results"]
    assert K.search_knowledge("zzzzqq")["results"] == []
    with pytest.raises(c.DoshaError):
        K.search_knowledge("   ")
    with pytest.raises(c.DoshaError):
        K.list_topics("nope")
    assert {t["category"] for t in K.list_topics("mangal")["topics"]} == {"mangal"}
    with pytest.raises(c.DoshaError):
        K.get_topic("nope")


def test_kala_sarpa_is_tagged_popular_and_defers_to_neighbours():
    assert K.get_topic("kala_sarpa_origin")["tier"] == "popular"
    assert "Matching" in K.get_topic("scope_neighbours")["text"] and "remedies" in K.get_topic("scope_neighbours")["text"]
    assert K.glossary("gandanta")["matches"] and K.glossary()["glossary"]
    assert K.list_sources()["sources"] and K.list_conventions()["mangal_houses"]
