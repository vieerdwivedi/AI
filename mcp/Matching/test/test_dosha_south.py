"""Mangal dosha, 7th house and Dashakoota tests (manual charts so every expectation is hand-checkable)."""

import pytest

import mt_astro as A
import mt_core as C
import mt_data as D
import mt_dosha as X
import mt_south as S

M = C.moon_from_nak_pada


def chart(lagna, moon_nak="Ashwini", **planets):
    p = A.PersonInput(moon_nakshatra=moon_nak, moon_pada=1, manual_lagna=lagna, manual_planets=planets)
    return A.resolve_person(p).chart


# ---------------------------------------------------------------- helpers
def test_navamsa_sign_known_values():
    assert X.navamsa_sign(0, 1.0) == 0        # Aries 0-3d20 -> Aries
    assert X.navamsa_sign(0, 29.9) == 8       # last navamsa of Aries -> Sagittarius
    assert X.navamsa_sign(1, 1.0) == 9        # Taurus (fixed) starts at Capricorn
    assert X.navamsa_sign(2, 1.0) == 6        # Gemini (dual) starts at Libra
    assert X.navamsa_sign(3, 1.0) == 3        # Cancer (movable) starts at Cancer
    # all 108 navamsas: each sign appears 9 times
    from collections import Counter
    c = Counter(X.navamsa_sign(s, i * (30 / 9) + 0.01) for s in range(12) for i in range(9))
    assert c == {k: 9 for k in range(12)}


def test_dignity():
    assert X.dignity("Mars", 9) == "exalted" and X.dignity("Mars", 3) == "debilitated" and X.dignity("Mars", 0) == "own sign"
    assert X.dignity("Venus", 11) == "exalted" and X.dignity("Sun", 6) == "debilitated" and X.dignity("Jupiter", 3) == "exalted"
    assert X.dignity("Mars", 4) == "friend's sign"  # Leo, Sun's sign: Sun is Mars's friend
    assert X.dignity("Rahu", 0) == "n/a"


def test_aspects():
    assert X.aspects_sign("Jupiter", 10, 6) and X.aspects_sign("Jupiter", 10, 4) and X.aspects_sign("Jupiter", 10, 2)
    assert not X.aspects_sign("Jupiter", 10, 0)
    assert X.aspects_sign("Mars", 3, 6) and X.aspects_sign("Mars", 3, 9) and X.aspects_sign("Mars", 3, 10)
    assert X.aspects_sign("Saturn", 4, 6) and X.aspects_sign("Venus", 0, 6)


# ---------------------------------------------------------------- Mangal dosha
def test_mangal_from_lagna_own_sign():
    ch = chart("Aries", Mars="Aries", Venus="Cancer", Jupiter="Taurus")  # Mars in 1st, own sign
    r = X.mangal_dosha(ch)
    lag = next(x for x in r["references"] if x["reference"] == "Lagna")
    assert lag["dosha"] and lag["mars_house_from_reference"] == 1
    assert "M1" in r["cancellation_rules_applying"] and "M3" in r["cancellation_rules_applying"]
    assert r["manglik_before_cancellation"] and "M1" in r["widely_cited_rules_applying"]


def test_mangal_reference_options():
    # Moon in Aries (Ashwini). Mars in Leo = 5th from Lagna Aries and from Moon; Venus in Taurus -> Mars 4th from Venus
    ch = chart("Aries", Mars="Leo", Venus="Taurus", Jupiter="Pisces")
    assert X.mangal_dosha(ch, references="lagna")["manglik_before_cancellation"] is False
    assert X.mangal_dosha(ch, references="lagna_moon")["manglik_before_cancellation"] is False
    full = X.mangal_dosha(ch, references="lagna_moon_venus")
    assert full["references_with_dosha"] == ["Venus"] and full["manglik_before_cancellation"]
    assert full["status"].startswith("dosha")


def test_mangal_second_house_option():
    ch = chart("Aries", Mars="Taurus", Venus="Cancer", Jupiter="Pisces")  # Mars 2nd from Lagna; from Moon (Aries) also 2nd
    assert X.mangal_dosha(ch, references="lagna")["manglik_before_cancellation"] is True
    assert X.mangal_dosha(ch, houses="without_second", references="lagna")["manglik_before_cancellation"] is False


def test_mangal_jupiter_rules():
    # Lagna Aries, Mars in Libra = 7th. Jupiter conjunct (Libra) -> M4. Jupiter in Aquarius aspects Libra by its 9th -> M5
    conj = X.mangal_dosha(chart("Aries", Mars="Libra", Venus="Gemini", Jupiter="Libra"), references="lagna")
    assert "M4" in conj["cancellation_rules_applying"] and "M5" not in conj["cancellation_rules_applying"]
    asp = X.mangal_dosha(chart("Aries", Mars="Libra", Venus="Gemini", Jupiter="Aquarius"), references="lagna")
    assert "M5" in asp["cancellation_rules_applying"] and "M4" not in asp["cancellation_rules_applying"]
    none = X.mangal_dosha(chart("Aries", Mars="Libra", Venus="Gemini", Jupiter="Taurus"), references="lagna")
    assert "M4" not in none["cancellation_rules_applying"] and "M5" not in none["cancellation_rules_applying"]


def test_mangal_house_sign_exception_and_lagna_rule():
    # 8th house from Lagna Aries is Scorpio; Mars in Scorpio (own) -> M1; exception table for 8th lists Sagittarius, Pisces, Cancer, Capricorn
    r = X.mangal_dosha(chart("Aries", Mars="Capricorn", Venus="Gemini", Jupiter="Taurus"), references="lagna")  # Capricorn is 10th: no dosha
    assert not r["manglik_before_cancellation"]
    r = X.mangal_dosha(chart("Taurus", Mars="Cancer", Venus="Gemini", Jupiter="Aries"), references="lagna")  # Cancer is 3rd from Taurus: no dosha
    assert not r["manglik_before_cancellation"]
    r = X.mangal_dosha(chart("Gemini", Mars="Capricorn", Venus="Aries", Jupiter="Aries"), references="lagna")  # Capricorn is 8th from Gemini
    lag = r["references"][0]
    assert lag["dosha"] and "M2" in lag["rules_applying"]
    r = X.mangal_dosha(chart("Leo", Mars="Aquarius", Venus="Aries", Jupiter="Aries"), references="lagna")  # Aquarius 7th from Leo, lagna Leo -> M7
    assert r["references"][0]["dosha"] and "M7" in r["cancellation_rules_applying"]


def test_mangal_needs_chart():
    r = A.resolve_person(A.PersonInput(moon_nakshatra="Ashwini", moon_pada=1))
    with pytest.raises(C.MatchingError):
        X.mangal_dosha(r.chart)
    ch = chart("Aries", Mars="Leo")  # Venus and Jupiter missing
    with pytest.raises(C.MatchingError):
        X.mangal_dosha(ch)
    with pytest.raises(C.MatchingError):
        X.mangal_dosha(chart("Aries", Mars="Leo", Venus="Taurus", Jupiter="Pisces"), houses="x")
    with pytest.raises(C.MatchingError):
        X.mangal_dosha(chart("Aries", Mars="Leo", Venus="Taurus", Jupiter="Pisces"), references="x")


def test_mangal_pair():
    yes = X.mangal_dosha(chart("Aries", Mars="Aries", Venus="Cancer", Jupiter="Taurus"))
    no = X.mangal_dosha(chart("Aries", Mars="Virgo", Venus="Taurus", Jupiter="Taurus"))
    assert X.mangal_pair(yes, yes)["both_manglik"] and X.mangal_pair(yes, no)["only_one_manglik"] and X.mangal_pair(no, no)["neither"]


# ---------------------------------------------------------------- 7th house
def test_seventh_house_facts():
    ch = chart("Aries", Mars="Cancer", Venus="Libra", Jupiter="Pisces", Saturn="Leo", Mercury="Virgo", Sun="Libra")
    r = X.seventh_house(ch)
    assert r["seventh_sign"] == "Libra" and r["seventh_lord"] == "Venus"
    assert set(r["occupants"]) == {"Venus", "Sun"}
    assert {"Mars", "Saturn"} <= set(r["aspected_by"])  # Mars 4th aspect from Cancer, Saturn 3rd from Leo, both on Libra
    assert r["seventh_lord_placement"]["house_from_lagna"] == 7 and r["seventh_lord_placement"]["dignity"] == "own sign"
    assert r["venus"]["sign"] == "Libra" and r["jupiter"]["dignity"] == "own sign"
    assert r["malefics_in_marriage_houses_from_lagna"]["Sun"] == 7 and r["malefics_in_marriage_houses_from_lagna"]["Mars"] == 4
    assert "navamsa_sign" not in r["venus"]  # manual chart has no degrees


def test_seventh_house_needs_lord():
    ch = A.Chart(lagna=4, planets={"Mars": 4, "Venus": 1, "Jupiter": 11, "Moon": 0})  # Leo lagna: 7th lord Saturn missing
    with pytest.raises(C.MatchingError):
        X.seventh_house(ch)


def test_seventh_house_from_birth_data_has_navamsa():
    r = A.resolve_person(A.PersonInput(date_of_birth="1990-05-15", time_of_birth="10:30", latitude=19.076, longitude=72.8777, timezone="Asia/Kolkata"))
    out = X.seventh_house(r.chart)
    assert "navamsa_sign" in out["venus"] and "lagna_navamsa_sign" in out


# ---------------------------------------------------------------- Dashakoota
def test_dina_mahendra_stree_deergha():
    b = M(1, 1)
    assert S.dina(b, M(3, 1))["status"] == "fails"                  # count 3
    assert S.dina(b, M(2, 1))["status"] == "agrees"                 # count 2
    assert S.dina(b, M(18, 1), extra_counts=False)["status"] == "agrees"   # count 18
    assert S.dina(b, M(17, 1))["status"] == "fails" and S.dina(b, M(17, 1), extra_counts=True)["status"] == "agrees"
    assert S.dina(b, M(21, 1))["status"] == "fails" and S.dina(b, M(21, 1), extra_counts=True)["status"] == "agrees"
    assert S.mahendra(b, M(4, 1))["agrees"] and not S.mahendra(b, M(5, 1))["agrees"]
    assert S.stree_deergha(b, M(14, 1))["agrees"] and not S.stree_deergha(b, M(13, 1))["agrees"]   # count must be more than 13
    assert S.stree_deergha(b, M(14, 1), threshold=14)["agrees"] is False


def test_yoni_porutham_enemies():
    assert not S.yoni(M(1, 1), M(13, 1))["agrees"]    # Horse - Buffalo
    assert not S.yoni(M(2, 1), M(23, 1))["agrees"]    # Elephant - Lion
    assert not S.yoni(M(7, 1), M(10, 1))["agrees"]    # Cat - Rat
    assert S.yoni(M(1, 1), M(2, 1))["agrees"]


def test_rasi_and_rasyadhipati_and_vasya():
    aries, libra, virgo, leo = M(1, 1), C.moon_from_longitude(190), C.moon_from_longitude(160), C.moon_from_longitude(130)
    assert S.rasi(aries, libra)["status"] == "agrees"             # 7th
    assert S.rasi(aries, virgo, allow_exception=False)["status"] == "fails"   # 6th never
    assert S.rasi(aries, virgo)["status"] == "fails"
    assert S.rasi(aries, leo, allow_exception=False)["status"] == "fails"     # 5th
    assert S.rasi(aries, leo)["status"] == "agrees_by_exception"              # 5th with friendly lords (Mars / Sun)
    assert S.rasyadhipati(aries, leo)["status"] == "agrees"
    assert S.rasyadhipati(aries, virgo)["status"] == "fails"       # Mars vs Mercury: enemy + neutral
    assert S.vasya(aries, leo)["agrees"] and not S.vasya(aries, libra)["agrees"]
    assert S.vasya(C.moon_from_longitude(35), C.moon_from_longitude(95))["agrees"]  # Taurus -> Cancer


def test_rajju_and_vedha():
    assert not S.rajju(M(1, 1), M(9, 1))["agrees"] and S.rajju(M(1, 1), M(2, 1))["agrees"]
    assert not S.vedha(M(1, 1), M(18, 1))["agrees"] and not S.vedha(M(18, 1), M(1, 1))["agrees"]
    assert not S.vedha(M(5, 1), M(14, 1))["agrees"] and not S.vedha(M(14, 1), M(23, 1))["agrees"]
    assert S.vedha(M(1, 1), M(2, 1))["agrees"]
    assert S.rajju(M(1, 1), M(1, 1))["note"]


def test_dashakoota_summary_shape():
    out = S.dashakoota(M(22, 3), M(14, 1))
    assert out["of"] == 10 and len(out["poruthams"]) == 10
    assert out["agreeing_count"] == sum(r["agrees"] for r in out["poruthams"])
    assert [r["porutham"] for r in out["poruthams"]] == ["Dina", "Gana", "Mahendra", "Stree Deergha", "Yoni", "Rasi", "Rasyadhipati", "Vasya", "Rajju", "Vedha"]
    assert set(out["failed"]) == {r["porutham"] for r in out["poruthams"] if not r["agrees"]}
    assert {r["porutham"] for r in out["poruthams"] if r["critical"]} == {"Rajju", "Vedha"}
    assert out["one_common_rule_of_thumb"]["count_at_least_6"] == (out["agreeing_count"] >= 6)


def test_every_pair_runs():
    for n1 in range(1, 28):
        for n2 in range(1, 28):
            r = S.dashakoota(M(n1, 1), M(n2, 2))
            assert 0 <= r["agreeing_count"] <= 10
