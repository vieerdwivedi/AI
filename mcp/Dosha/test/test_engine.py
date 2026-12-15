"""Engine tests: every expectation below was derived by hand from the rule, not copied from program output."""

from datetime import date

import pytest

from helpers import mk
import dosha_core as c
import dosha_engine as E


def full(lagna, **pl):
    """Chart with all of Sun..Saturn + Rahu given explicitly (each value sign or (sign, deg))."""
    return mk(lagna, **pl)


# ------------------------------------------------------------ Mangal
def _mangal_chart(mars_sign, lagna=1, jupiter=3, mercury=0, venus=5, moon=11, mars_deg=10.0):
    # Quiet chart: Sun Leo, Saturn Aquarius, Rahu Capricorn (Ketu Cancer)
    return full(lagna, Sun=4, Moon=moon, Mars=(mars_sign, mars_deg), Mercury=mercury, Jupiter=jupiter, Venus=venus, Saturn=10, Rahu=9)


def test_mangal_uncancelled_8th_from_taurus_lagna():
    # Taurus lagna, Mars Sagittarius = 8th; Jupiter Cancer aspects Scorpio/Capricorn/Pisces (not Sag); Mercury Aries aspects Libra
    r = E.mangal_dosha(_mangal_chart(8))
    assert r["present"] and "lagna" in r["triggered_from"] and r["primary_reference_triggered"]
    lagna_row = next(x for x in r["references"] if x["reference"] == "lagna")
    assert lagna_row["mars_house_from_reference"] == 8
    assert not any(x["applies"] for x in lagna_row["cancellations"][:9])  # navamsa row checked separately below
    assert r["status"] == "present_uncancelled"


def test_mangal_navamsa_row_matches_hand_calculation():
    # Lagna Taurus 10deg: fixed sign -> navamsas start from Capricorn; 10deg = 4th navamsa -> Aries (nav lagna = Aries).
    # Mars in Sagittarius (dual sign -> navamsas start from Aries):
    #   10deg = 4th navamsa = Cancer = 4th from nav lagna: a dosha house under BOTH counts, so the rule must not apply in either
    for houses in ("six", "five"):
        row = next(x for x in E.mangal_dosha(_mangal_chart(8), houses)["references"] if x["reference"] == "lagna")
        assert next(x for x in row["cancellations"] if x["id"] == "navamsa_mars_not_in_dosha_house")["applies"] is False
    #   4deg = 2nd navamsa = Taurus = 2nd from nav lagna: a dosha house only in the six-house count
    six = next(x for x in E.mangal_dosha(_mangal_chart(8, mars_deg=4.0), "six")["references"] if x["reference"] == "lagna")
    five = next(x for x in E.mangal_dosha(_mangal_chart(8, mars_deg=4.0), "five")["references"] if x["reference"] == "lagna")
    assert next(x for x in six["cancellations"] if x["id"] == "navamsa_mars_not_in_dosha_house")["applies"] is False
    assert next(x for x in five["cancellations"] if x["id"] == "navamsa_mars_not_in_dosha_house")["applies"] is True


def test_mangal_own_sign_cancels():
    r = E.mangal_dosha(full(0, Sun=4, Moon=4, Mars=7, Mercury=4, Jupiter=3, Venus=5, Saturn=10, Rahu=9))  # Aries lagna, Mars Scorpio = 8th
    assert r["present"] and r["status"] == "present_with_cancellation_conditions"
    lead = next(x for x in r["references"] if x["reference"] == "lagna")
    assert next(x for x in lead["cancellations"] if x["id"] == "own_or_exalted")["applies"]
    assert r["cancellation_conditions_met_by_tier"].get("tradition", 0) >= 1


def test_mangal_absent():
    # Aries lagna, Mars Gemini (3rd); Moon Leo -> Mars 11th from Moon; Venus Virgo -> 10th from Venus
    r = E.mangal_dosha(full(0, Sun=4, Moon=4, Mars=2, Mercury=4, Jupiter=3, Venus=5, Saturn=10, Rahu=9))
    assert not r["present"] and r["status"] == "absent" and r["triggered_from"] == []


def test_mangal_second_house_school_difference():
    ch = full(0, Sun=4, Moon=4, Mars=1, Mercury=4, Jupiter=3, Venus=5, Saturn=10, Rahu=9)  # Mars Taurus = 2nd from Aries lagna
    assert E.mangal_dosha(ch, "six")["present"]
    assert not E.mangal_dosha(ch, "five")["present"]
    row = next(x for x in E.mangal_dosha(ch, "six")["references"] if x["reference"] == "lagna")
    assert row["only_via_second_house"] is True


def test_mangal_reference_subset_and_bad_args():
    ch = full(0, Sun=4, Moon=4, Mars=1, Mercury=4, Jupiter=3, Venus=5, Saturn=10, Rahu=9)
    assert [x["reference"] for x in E.mangal_dosha(ch, "six", ("lagna",))["references"]] == ["lagna"]
    with pytest.raises(c.DoshaError):
        E.mangal_dosha(ch, "seven")
    with pytest.raises(c.DoshaError):
        E.mangal_dosha(ch, "six", ("sun",))


def test_mangal_jupiter_aspect_cancels():
    # Aries lagna, Mars Libra (7th). Jupiter Aquarius aspects 9th = Libra.
    r = E.mangal_dosha(full(0, Sun=4, Moon=4, Mars=6, Mercury=4, Jupiter=10, Venus=5, Saturn=10, Rahu=9))
    lead = next(x for x in r["references"] if x["reference"] == "lagna")
    assert next(x for x in lead["cancellations"] if x["id"] == "jupiter_conjunct_or_aspect")["applies"]


def test_compare_mangal():
    a = full(0, Sun=4, Moon=4, Mars=1, Mercury=4, Jupiter=3, Venus=5, Saturn=10, Rahu=9)
    b = full(0, Sun=4, Moon=4, Mars=2, Mercury=4, Jupiter=3, Venus=5, Saturn=10, Rahu=9)
    r = E.compare_mangal(a, b)
    assert r["only_one_has_dosha"] and not r["both_have_dosha"]
    assert E.compare_mangal(a, a)["both_have_dosha"]


# ------------------------------------------------------------ Kala Sarpa
def _ks(**over):
    p = dict(Sun=1, Moon=2, Mars=3, Mercury=4, Jupiter=5, Venus=1, Saturn=2, Rahu=(0, 10.0))
    p.update(over)
    return full(0, **p)


def test_kala_sarpa_complete_and_type():
    r = E.kala_sarpa(_ks())  # Rahu Aries, Ketu Libra; all planets in Taurus..Virgo
    assert r["status"] == "complete" and r["side"] == "rahu_to_ketu" and r["type_by_rahu_house"] == "Anant"
    assert r["present"] and r["planet_outside_if_partial"] == []


def test_kala_sarpa_type_follows_rahu_house():
    r = E.kala_sarpa(full(3, Sun=4, Moon=5, Mars=4, Mercury=5, Jupiter=4, Venus=5, Saturn=4, Rahu=(3, 10.0)))  # Cancer lagna, Rahu in lagna
    # Ketu Capricorn; planets Leo/Virgo are between Rahu(Cancer) and Ketu(Capricorn)
    assert r["status"] == "complete" and r["rahu_house"] == 1
    r7 = E.kala_sarpa(full(0, Sun=7, Moon=8, Mars=7, Mercury=8, Jupiter=7, Venus=8, Saturn=7, Rahu=(6, 10.0)))  # Rahu Libra = 7th
    assert r7["type_by_rahu_house"] == "Takshak"


def test_kala_sarpa_partial_and_absent():
    r = E.kala_sarpa(_ks(Saturn=7))
    assert r["status"] == "partial" and r["planet_outside_if_partial"] == ["Saturn"]
    r2 = E.kala_sarpa(_ks(Saturn=7, Venus=8))
    assert r2["status"] == "absent" and r2["type_by_rahu_house"] is None


def test_kala_sarpa_degree_vs_sign_method():
    # Mars Aries 5deg, before Rahu at Aries 10deg -> degree method: outside the arc (partial); sign method: shares Rahu's sign -> ambiguous (complete)
    ch = _ks(Mars=(0, 5.0))
    assert E.kala_sarpa(ch, "degree")["status"] == "partial"
    assert E.kala_sarpa(ch, "sign")["status"] == "complete"
    with pytest.raises(c.DoshaError):
        E.kala_sarpa(ch, "other")


def test_kala_sarpa_manual_without_degrees_falls_back_to_sign():
    ch = c.chart_from_signs(0, {"Sun": 1, "Moon": 2, "Mars": 3, "Mercury": 4, "Jupiter": 5, "Venus": 1, "Saturn": 2, "Rahu": 0})
    r = E.kala_sarpa(ch, "degree")
    assert r["method"] == "sign" and r["warnings"]


# ------------------------------------------------------------ pair doshas
def test_guru_chandal_sign_vs_orb():
    # Jupiter 29deg Aries, Rahu 1deg Taurus: different signs, 2deg apart
    ch = full(0, Sun=4, Moon=3, Mars=5, Mercury=4, Jupiter=(0, 29.0), Venus=5, Saturn=10, Rahu=(1, 1.0))
    assert "guru_chandal" not in E.conjunction_doshas(ch, "sign")["present_ids"]
    r = E.conjunction_doshas(ch, "orb", 5.0)
    assert "guru_chandal" in r["present_ids"]
    assert r["items"][0]["pairs"][0]["separation_deg"] == 2.0
    assert "guru_chandal" not in E.conjunction_doshas(ch, "orb", 1.0)["present_ids"]


def test_nodal_conjunctions_and_grahan():
    ch = full(0, Sun=(2, 10.0), Moon=(8, 10.0), Mars=(2, 20.0), Mercury=5, Jupiter=3, Venus=5, Saturn=(2, 5.0), Rahu=(2, 15.0))  # Ketu Sagittarius
    ids = E.conjunction_doshas(ch)["present_ids"]
    assert {"shrapit", "angarak", "surya_grahan", "chandra_grahan"} <= set(ids)  # Moon with Ketu counts as grahan
    assert "guru_chandal" not in ids


def test_vish_conjunction_and_mutual_seventh():
    a = full(0, Sun=4, Moon=(5, 10.0), Mars=4, Mercury=4, Jupiter=3, Venus=4, Saturn=(5, 20.0), Rahu=9)
    assert "vish" in E.conjunction_doshas(a)["present_ids"]
    b = full(0, Sun=4, Moon=(11, 10.0), Mars=4, Mercury=4, Jupiter=3, Venus=4, Saturn=(5, 20.0), Rahu=9)  # Moon 7th from Saturn
    r = next(i for i in E.conjunction_doshas(b)["items"] if i["id"] == "vish")
    assert r["present"] and r["mutual_7th"] and not r["conjunction"]["present"]
    c_ = full(0, Sun=4, Moon=(8, 10.0), Mars=4, Mercury=4, Jupiter=3, Venus=4, Saturn=(5, 20.0), Rahu=9)  # Saturn 3rd aspect hits Moon? Virgo+3rd = Scorpio, no; Sag is 4th
    assert next(i for i in E.conjunction_doshas(c_)["items"] if i["id"] == "vish")["present"] is False


# ------------------------------------------------------------ Kemadruma
def _kd(**over):
    p = dict(Sun=6, Moon=(2, 10.0), Mars=4, Mercury=4, Jupiter=7, Venus=7, Saturn=10, Rahu=10)
    p.update(over)
    return full(0, **p)


def test_kemadruma_formed_uncancelled():
    r = E.kemadruma(_kd())
    assert r["formed_by_definition"] and r["status"] == "present_uncancelled"


def test_kemadruma_cancelled_by_kendra_from_moon():
    r = E.kemadruma(_kd(Mars=5))  # Virgo is the 4th from Gemini Moon
    assert r["status"] == "present_with_cancellation_conditions"
    assert next(x for x in r["cancellations"] if x["id"] == "planet_in_kendra_from_moon")["planets"] == ["Mars"]


def test_kemadruma_not_formed_with_flank_planet():
    r = E.kemadruma(_kd(Mars=3))  # Cancer is the 2nd from Gemini
    assert not r["formed_by_definition"] and r["status"] == "absent"
    assert r["flanks_checked"]["second_from_moon"] == ["Mars"]


def test_kemadruma_sun_and_node_options():
    assert E.kemadruma(_kd(Sun=2))["formed_by_definition"]  # Sun with Moon does not prevent it (BPHS), default
    assert not E.kemadruma(_kd(Sun=2), sun_counts=True)["formed_by_definition"]
    ch = _kd(Rahu=1)  # Rahu in 12th from Moon? Gemini-1 = Taurus: yes
    assert E.kemadruma(ch)["formed_by_definition"] and not E.kemadruma(ch, count_nodes=True)["formed_by_definition"]


# ------------------------------------------------------------ Gandmool / Gandanta
def _moon_at(lon):
    s, d = int(lon // 30), lon % 30
    return full(0, Sun=6, Moon=(s, d), Mars=4, Mercury=4, Jupiter=7, Venus=7, Saturn=10, Rahu=10)


@pytest.mark.parametrize("lon,name,pada,flag", [(5.0, "Ashwini", 2, True), (125.0, "Magha", 2, True), (359.0, "Revati", 4, True), (41.0, "Rohini", 1, False),
                                                (201.0, "Vishakha", 1, False), (245.0, "Moola", 2, True)])
def test_gandmool_nakshatra_and_pada(lon, name, pada, flag):
    r = E.gandmool(_moon_at(lon))
    assert r["moon"]["name"] == name and r["moon"]["pada"] == pada and r["present"] is flag


def test_gandmool_pada_text_and_variants():
    r = E.gandmool(_moon_at(5.0))  # Ashwini pada 2
    assert r["pada_results"]["variant_a"] == "happiness" and r["pada_results"]["variant_b"] is None
    r2 = E.gandmool(_moon_at(125.0))  # Magha pada 2
    assert r2["pada_results"]["variant_a"] == "danger to father" and r2["pada_results"]["variant_b"] == "harm to mother"
    assert "pada_results" not in E.gandmool(_moon_at(41.0))


@pytest.mark.parametrize("lon,wide,narrow,nak", [(359.0, True, True, False), (359.7, True, True, True), (0.5, True, True, False), (0.3, True, True, True),
                                                 (0.7, True, False, False), (357.0, True, False, False), (10.0, False, False, False), (119.9, True, True, True),
                                                 (242.0, True, False, False), (238.0, True, False, False), (236.0, False, False, False), (100.0, False, False, False)])
def test_gandanta_levels(lon, wide, narrow, nak):
    g = E.gandanta_of_longitude(lon)
    assert (g["levels"]["wide"], g["levels"]["narrow"], g["levels"]["nakshatra"]) == (wide, narrow, nak)
    assert g["in_gandanta"] is wide


def test_gandanta_junction_names_and_scan():
    assert "Ashlesha/Magha" in E.gandanta_of_longitude(119.0)["junction"]
    assert "Jyeshtha/Moola" in E.gandanta_of_longitude(241.0)["junction"]
    ch = full(0, Sun=(11, 29.0), Moon=(3, 29.5), Mars=4, Mercury=4, Jupiter=7, Venus=7, Saturn=10, Rahu=10)  # lagna 10deg Aries is not Gandanta
    bodies = [r["body"] for r in E.gandanta_scan(ch)["bodies_in_gandanta"]]
    assert "Sun" in bodies and "Moon" in bodies and "Lagna" not in bodies


# ------------------------------------------------------------ Pitra
def test_pitra_indicators():
    ch = full(0, Sun=(8, 10.0), Moon=3, Mars=4, Mercury=5, Jupiter=7, Venus=7, Saturn=8, Rahu=(8, 20.0))  # 9th = Sagittarius (Jupiter)
    r = E.pitra_dosha(ch)
    ids = {i["id"] for i in r["indicators"] if i["applies"]}
    assert {"sun_with_node", "node_in_9th", "sun_in_9th_with_malefic", "saturn_aspects_sun"} <= ids
    assert r["ninth_lord"] == "Jupiter"
    quiet = E.pitra_dosha(full(0, Sun=4, Moon=3, Mars=4, Mercury=5, Jupiter=0, Venus=7, Saturn=1, Rahu=2))
    assert quiet["status"] == "absent" or quiet["indicators_found"] < r["indicators_found"]


# ------------------------------------------------------------ Sade Sati (real ephemeris)
SAG = 8


def test_sade_sati_status_known_dates():
    assert E.sade_sati_status(SAG, date(2018, 6, 1))["phase"] == "sade_sati_peak"
    assert E.sade_sati_status(SAG, date(2021, 6, 1))["phase"] == "sade_sati_setting"
    r = E.sade_sati_status(SAG, date(2026, 12, 12))
    assert r["phase"] == "dhaiya_4th_kantaka" and r["saturn_sign"] == "Pisces" and not r["in_sade_sati"]
    assert r["next_phase_change_within_8y"] is not None


def test_sade_sati_timeline_cycle_for_sagittarius_moon():
    t = E.sade_sati_timeline(SAG, date(2010, 1, 1), date(2030, 1, 1))
    assert len(t["cycles"]) == 1
    cy = t["cycles"][0]
    assert "2014-10-15" <= cy["start"] <= "2014-11-30" and "2022-12-15" <= cy["end"] <= "2023-02-15"
    assert 7.5 <= cy["years"] <= 8.5
    assert {p["phase"] for p in cy["periods"]} == {"sade_sati_rising", "sade_sati_peak", "sade_sati_setting"}


def test_sade_sati_timeline_validation():
    with pytest.raises(c.DoshaError):
        E.sade_sati_timeline(SAG, date(2030, 1, 1), date(2020, 1, 1))
    with pytest.raises(c.DoshaError):
        E.sade_sati_timeline(SAG, date(1900, 1, 1), date(2100, 1, 1))
