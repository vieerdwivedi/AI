"""Engine-level tests: orchestration, Vimshottari, partner search, error handling."""

from datetime import datetime, timedelta, timezone

import pytest

import mt_astro as A
import mt_core as C
import mt_data as D
import mt_engine as E

BRIDE = dict(name="Bride", moon_nakshatra="Shravana", moon_pada=3)
GROOM = dict(name="Groom", moon_nakshatra="Chitra", moon_pada=1)
B_BIRTH = dict(name="Asha", date_of_birth="1994-02-11", time_of_birth="06:45", latitude=19.076, longitude=72.8777, timezone="Asia/Kolkata")
G_BIRTH = dict(name="Ravi", date_of_birth="1991-09-03", time_of_birth="21:10", latitude=28.6139, longitude=77.209, timezone="Asia/Kolkata")


def P(**kw):
    return A.PersonInput(**kw)


def test_ashtakoota_engine_matches_worked_example():
    r = E.ashtakoota(P(**BRIDE), P(**GROOM))
    assert r["total"] == 17.5 and r["bride"]["nakshatra"] == "Shravana" and r["groom"]["moon_sign"] == "Virgo"
    assert "disclaimer" in r and r["tables_used"] == {"vashya": "common", "gana": "classical"}


def test_both_orientations():
    r = E.ashtakoota(P(**BRIDE), P(**GROOM), both_orientations=True)
    sw = r["swapped_roles"]
    assert sw["total"] == C.ashtakoota(C.moon_from_nak_pada(14, 1), C.moon_from_nak_pada(22, 3))["total"]
    for k, v in sw["kootas_that_change"].items():
        assert v["as_given"] != v["swapped"]


def test_table_options_flow_through():
    base = E.ashtakoota(P(**BRIDE), P(**GROOM))["total"]
    sym = E.ashtakoota(P(**BRIDE), P(**GROOM), gana_table="symmetric")["total"]
    assert sym == base + 1  # Deva bride / Rakshasa groom: 0 -> 1
    with pytest.raises(C.MatchingError):
        E.ashtakoota(P(**BRIDE), P(**GROOM), vashya_table="x")


def test_ambiguous_vashya_note_present_for_straddling_pada():
    r = E.ashtakoota(P(moon_nakshatra="Shravana", moon_pada=2, name="B"), P(**GROOM))
    assert r["kootas"][1].get("ambiguous") is True


def test_birth_data_removes_ambiguity():
    r = E.ashtakoota(P(**B_BIRTH), P(**G_BIRTH))
    assert 0 <= r["total"] <= 36 and r["bride"]["source"] == "birth data"
    assert not r["kootas"][1].get("ambiguous")


def test_compare_variants():
    r = E.compare_variants(P(**BRIDE), P(**GROOM))
    assert len(r["variants"]) == 4 and r["spread"] == r["highest_total"] - r["lowest_total"] >= 0
    assert r["variants"][0]["total_as_given"] == 17.5


def test_full_report_without_and_with_charts():
    r = E.full_report(P(**BRIDE), P(**GROOM))
    assert r["mangal_dosha"]["available"] is False and "ashtakoota" in r and "dashakoota" in r
    r = E.full_report(P(**B_BIRTH), P(**G_BIRTH))
    assert "pair" in r["mangal_dosha"] and "seventh_house" in r and r["mangal_dosha"]["pair"]["statement_of_the_rule"]


def test_mangal_pair_engine_with_manual_charts():
    a = P(moon_nakshatra="Ashwini", moon_pada=1, manual_lagna="Aries", manual_planets={"Mars": "Aries", "Venus": "Cancer", "Jupiter": "Taurus"})
    b = P(moon_nakshatra="Ashwini", moon_pada=1, manual_lagna="Aries", manual_planets={"Mars": "Virgo", "Venus": "Taurus", "Jupiter": "Taurus"})
    r = E.mangal_dosha_pair(a, b)
    assert r["pair"]["only_one_manglik"] is True
    with pytest.raises(C.MatchingError):
        E.mangal_dosha(P(**BRIDE))


def test_find_compatible_stars():
    r = E.find_compatible_stars(P(**BRIDE), role="bride", top_n=10)
    assert r["candidates_considered"] == 108 and len(r["top"]) == 10
    totals = [x["total"] for x in r["top"]]
    assert totals == sorted(totals, reverse=True)
    # the ranking agrees with a direct computation
    top = r["top"][0]
    nak = D.NAKSHATRAS.index(top["nakshatra"]) + 1
    direct = C.ashtakoota(C.moon_from_nak_pada(22, 3), C.moon_from_nak_pada(nak, top["pada"]))["total"]
    assert direct == top["total"]
    flt = E.find_compatible_stars(P(**BRIDE), top_n=200, exclude_nadi_dosha=True, exclude_bhakoot_dosha=True, exclude_gana_dosha=True)
    assert 0 < flt["candidates_kept"] < 108 and not any(x["nadi_dosha"] or x["bhakoot_dosha"] or x["gana_dosha"] for x in flt["top"])
    assert E.find_compatible_stars(P(**BRIDE), min_total=100)["candidates_kept"] == 0
    groom_role = E.find_compatible_stars(P(**GROOM), role="groom", top_n=3)
    assert groom_role["person_role"] == "groom"
    with pytest.raises(C.MatchingError):
        E.find_compatible_stars(P(**BRIDE), role="other")


# ---------------------------------------------------------------- Vimshottari
def test_mahadasha_structure():
    birth = datetime(2000, 1, 1, tzinfo=timezone.utc)
    mds = E.mahadashas(0.0, birth, 120)               # Moon at 0 Aries: start of Ashwini, Ketu lord, full balance
    assert mds[0]["lord"] == "Ketu" and mds[0]["start"] == birth
    assert [m["lord"] for m in mds[:9]] == D.DASHA_ORDER
    span = (mds[8]["end"] - mds[0]["start"]).days / E.YEAR_DAYS
    assert abs(span - 120) < 1e-6
    for a, b in zip(mds, mds[1:]):
        assert a["end"] == b["start"]


def test_mahadasha_balance_mid_nakshatra():
    birth = datetime(2000, 1, 1, tzinfo=timezone.utc)
    mds = E.mahadashas(C.NAK_SPAN / 2, birth, 120)    # halfway through Ashwini: 3.5 of Ketu's 7 years elapsed
    assert abs((birth - mds[0]["start"]).total_seconds() / 86400 / E.YEAR_DAYS - 3.5) < 1e-6
    # Bharani start: Venus lord with full balance
    mds = E.mahadashas(C.NAK_SPAN, birth, 120)
    assert mds[0]["lord"] == "Venus" and mds[0]["start"] == birth


def test_antardasha_sums_to_mahadasha():
    md = E.mahadashas(0.0, datetime(2000, 1, 1, tzinfo=timezone.utc))[1]  # Venus, 20y
    ads = E.antardashas(md)
    assert ads[0]["lord"] == "Venus" and ads[0]["start"] == md["start"]
    assert abs((ads[-1]["end"] - md["end"]).total_seconds()) < 1
    assert [a["lord"] for a in ads] == D.DASHA_ORDER[1:] + D.DASHA_ORDER[:1]
    assert abs((ads[0]["end"] - ads[0]["start"]).total_seconds() / 86400 / E.YEAR_DAYS - 20 * 20 / 120) < 1e-6


def test_dasha_compatibility():
    r = E.dasha_compatibility(P(**B_BIRTH), P(**G_BIRTH), on_date="2026-12-15", window_months=12)
    for side in ("first", "second"):
        s = r[side]
        assert s["mahadasha_start"] <= "2026-12-15" < s["mahadasha_end"] and s["antardasha_start"] <= "2026-12-15" < s["antardasha_end"]
    assert set(r["mahadasha_change_within_window"]) == {"first", "second", "both"}
    assert r["mahadasha_lords_relation"]["first_regards_second"] in ("same planet", "friend", "neutral", "enemy", "n/a (node)")
    with pytest.raises(C.MatchingError):
        E.dasha_compatibility(P(**BRIDE), P(**G_BIRTH), on_date="2026-12-15")


def test_dasha_state_window_flags():
    moon_lon = 0.0
    birth = datetime(2000, 1, 1, tzinfo=timezone.utc)
    mds = E.mahadashas(moon_lon, birth)
    on = mds[0]["end"] - timedelta(days=60)
    st = E.dasha_state(moon_lon, birth, on)
    assert st["mahadasha"] == "Ketu" and st["next_mahadasha"] == "Venus" and st["months_to_next_mahadasha"] < 2.1


# ---------------------------------------------------------------- knowledge
def test_explain_and_lookup():
    assert E.explain_koota("graha_maitri")["max"] == 5 and E.explain_koota("Nadi")["max"] == 8
    assert "Rajju" in E.explain_koota("rajju porutham")["porutham"]
    with pytest.raises(ValueError):
        E.explain_koota("nonsense")
    row = E.nakshatra_lookup("Ashwini")
    assert row["gana"] == "Deva" and row["nadi"] == "Aadi" and row["yoni"] == "Horse" and row["vedha_with"] == ["Jyeshtha"] and row["vimshottari_lord"] == "Ketu"
    assert E.nakshatra_lookup("Mrigashira")["vedha_with"] == ["Chitra", "Dhanishta"]
    assert len(E.nakshatra_lookup()["nakshatras"]) == 27
    assert len(E.list_sources()["sources"]) >= 8
    assert E.moon_position(P(**B_BIRTH))["chart_available"] is True
