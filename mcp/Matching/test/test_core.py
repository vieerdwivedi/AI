"""Pure-rule tests: table integrity, worked examples from published sources, boundary behaviour, exhaustive bounds."""

from collections import Counter

import pytest

import mt_core as C
import mt_data as D

M = C.moon_from_nak_pada


# ---------------------------------------------------------------- table integrity
def test_gana_nadi_partition_all_27():
    for table, size in ((D.GANA, 9), (D.NADI, 9)):
        flat = sorted(n for v in table.values() for n in v)
        assert flat == list(range(1, 28))
        assert all(len(v) == size for v in table.values())


def test_nadi_zigzag():
    seq = ["Aadi", "Madhya", "Antya", "Antya", "Madhya", "Aadi"]
    for n in range(1, 28):
        assert C.nadi_of(n) == seq[(n - 1) % 6]


def test_rajju_partition():
    flat = sorted(n for v in D.RAJJU.values() for n in v)
    assert flat == list(range(1, 28))
    assert sorted(len(v) for v in D.RAJJU.values()) == [3, 6, 6, 6, 6]
    for name, stars in D.RAJJU.items():
        assert set(D.RAJJU_DIRECTION[name]) == set(stars)


def test_vedha_pairs_are_valid_and_cover_27():
    stars = {s for p in D.VEDHA_PAIRS for s in p}
    assert stars == set(range(1, 28))
    assert all(a != b for a, b in D.VEDHA_PAIRS)
    assert len({tuple(sorted(p)) for p in D.VEDHA_PAIRS}) == len(D.VEDHA_PAIRS)


def test_yoni_tables():
    assert sorted(D.YONI_OF) == list(range(1, 28))
    cnt = Counter(D.YONI_ANIMALS[a] for a, _ in D.YONI_OF.values())
    assert cnt["Mongoose"] == 1 and all(v == 2 for k, v in cnt.items() if k != "Mongoose")
    m = D.YONI_MATRIX
    assert len(m) == 14 and all(len(r) == 14 for r in m)
    for i in range(14):
        assert m[i][i] == 4
        for j in range(14):
            assert m[i][j] == m[j][i]
    zero = {tuple(sorted((D.YONI_ANIMALS[i], D.YONI_ANIMALS[j]))) for i in range(14) for j in range(14) if m[i][j] == 0}
    assert zero == {tuple(sorted(p)) for p in D.YONI_ENEMY_PAIRS}
    # sex split: every animal except the mongoose has one male and one female nakshatra
    for a in range(14):
        sexes = sorted(s for x, s in D.YONI_OF.values() if x == a)
        assert sexes == (["M"] if a == 12 else ["F", "M"])


def test_graha_maitri_derived_equals_published_table():
    for i, a in enumerate(D.PLANETS):
        for j, b in enumerate(D.PLANETS):
            assert C.maitri_points(a, b) == D.GRAHA_MAITRI_PUBLISHED[i][j], (a, b)


def test_friendship_table_complete():
    for p, rel in D.FRIENDS.items():
        others = set(D.PLANETS) - {p}
        assert set(rel["friend"]) | set(rel["neutral"]) | set(rel["enemy"]) == others
        assert not (set(rel["friend"]) & set(rel["enemy"]))


def test_vashya_tables_shape_and_vanachara_row():
    for t in D.VASHYA_TABLES.values():
        assert len(t) == 5 and all(len(r) == 5 for r in t)
        assert all(t[i][i] == 2 for i in range(5))
        assert t[3][:3] == [0, 0, 0] and t[3][4] == 0


def test_vasya_south_signs_valid():
    assert all(0 <= k <= 11 and all(0 <= x <= 11 for x in v) for k, v in D.VASYA_SOUTH.items()) and len(D.VASYA_SOUTH) == 12


def test_nakshatra_to_sign_nine_padas_each():
    cnt = Counter(C.rasi_from_nak_pada(n, p) for n in range(1, 28) for p in range(1, 5))
    assert cnt == {r: 9 for r in range(12)}
    assert C.rasi_from_nak_pada(1, 1) == 0 and C.rasi_from_nak_pada(3, 1) == 0 and C.rasi_from_nak_pada(3, 2) == 1
    assert C.rasi_from_nak_pada(27, 4) == 11


# ---------------------------------------------------------------- geometry helpers
def test_moon_from_longitude_boundaries():
    m = C.moon_from_longitude(0.0)
    assert (m.nak, m.pada, m.rasi) == (1, 1, 0)
    m = C.moon_from_longitude(13.3333334)
    assert (m.nak, m.pada) == (2, 1)
    m = C.moon_from_longitude(26.7)
    assert (m.nak, m.pada, m.rasi) == (3, 1, 0)
    m = C.moon_from_longitude(359.999)
    assert (m.nak, m.pada, m.rasi) == (27, 4, 11)
    assert C.moon_from_longitude(360.0).nak == 1  # wraps


def test_counts():
    assert C.count_stars(5, 5) == 1 and C.count_stars(27, 1) == 2 and C.count_stars(1, 27) == 27 and C.count_stars(22, 14) == 20
    assert C.count_rasis(9, 5) == 9 and C.count_rasis(5, 9) == 5


def test_bad_input():
    with pytest.raises(C.MatchingError):
        M(28, 1)
    with pytest.raises(C.MatchingError):
        M(1, 5)
    with pytest.raises(C.MatchingError):
        M(1, 1, rasi=5)


# ---------------------------------------------------------------- published worked example (Astrotalk): Shravana bride, Chitra groom -> 17.5 / 36
def test_worked_example_17_5():
    bride, groom = M(22, 3), M(14, 1)  # Shravana pada 3 (Capricorn, 2nd half), Chitra pada 1 (Virgo)
    res = C.ashtakoota(bride, groom)
    got = {k["koota"]: k["score"] for k in res["kootas"]}
    assert got == {"Varna": 1, "Vashya": 0.5, "Tara": 3, "Yoni": 1, "Graha Maitri": 4, "Gana": 0, "Bhakoot": 0, "Nadi": 8}
    assert res["total"] == 17.5 and res["max"] == 36
    assert res["doshas"]["nadi"]["present"] is False
    assert res["doshas"]["bhakoot"]["present"] and res["doshas"]["bhakoot"]["type"] == "5/9"
    assert res["doshas"]["gana"]["present"]


def test_graha_maitri_examples():
    # Cancer (Moon) bride, Taurus (Venus) groom: Moon neutral to Venus, Venus enemy of Moon -> 0.5
    assert C.graha_maitri(M(8, 1), M(4, 1))["score"] == 0.5
    # Same lord -> 5 (Taurus / Libra)
    assert C.graha_maitri(M(4, 1), M(16, 1))["score"] == 5


def test_gana_classical_and_symmetric():
    bride_manu, groom_deva = M(2, 1), M(1, 1)  # Bharani (Manushya) bride, Ashwini (Deva) groom
    assert C.gana(bride_manu, groom_deva)["score"] == 5
    assert C.gana(groom_deva, bride_manu)["score"] == 6  # Deva bride, Manushya groom
    assert C.gana(M(3, 1), M(1, 1))["score"] == 1       # Rakshasa bride, Deva groom
    assert C.gana(M(1, 1), M(3, 1))["score"] == 0       # Deva bride, Rakshasa groom
    assert C.gana(M(1, 1), M(3, 1), "symmetric")["score"] == 1
    with pytest.raises(C.MatchingError):
        C.gana(M(1, 1), M(3, 1), "nope")


def test_varna_direction():
    cancer, gemini = M(8, 1), M(5, 3)  # Cancer Moon (Brahmin), Gemini Moon (Shudra)
    assert cancer.sign_name == "Cancer" and gemini.sign_name == "Gemini"
    assert C.varna(gemini, cancer)["score"] == 1   # Shudra bride, Brahmin groom
    assert C.varna(cancer, gemini)["score"] == 0   # Brahmin bride, Shudra groom
    assert C.varna(cancer, cancer)["score"] == 1


def test_tara_rules():
    assert C.tara(M(5, 3), M(5, 3))["score"] == 3                  # same star: counts 1 and 1
    t = C.tara(M(1, 1), M(3, 1))                                    # count 3 (Vipat) one way; 27-... other way 26 -> 8
    assert t["count_bride_to_groom"] == 3 and t["score"] == 1.5
    both_bad = C.tara(M(1, 1), M(5, 1))
    assert both_bad["count_bride_to_groom"] == 5 and both_bad["count_groom_to_bride"] == 24 and both_bad["score"] == 1.5  # 24%9=6 ok


def test_bhakoot_all_distances():
    base = M(1, 1)  # Aries
    expect = {1: 7, 2: 0, 3: 7, 4: 7, 5: 0, 6: 0, 7: 7, 8: 0, 9: 0, 10: 7, 11: 7, 12: 0}
    for d, pts in expect.items():
        groom = C.moon_from_longitude(((d - 1) * 30 + 1) % 360)
        assert C.bhakoot(base, groom)["score"] == pts, d


def test_nadi_same_and_different():
    assert C.nadi(M(1, 1), M(6, 1))["score"] == 0   # Aadi / Aadi
    assert C.nadi(M(1, 1), M(2, 1))["score"] == 8


def test_vashya_split_signs():
    cap_first = C.moon_from_longitude(270 + 5)     # Capricorn 5 deg -> Chatushpada
    cap_second = C.moon_from_longitude(270 + 20)   # Capricorn 20 deg -> Jalachara
    sag_first = C.moon_from_longitude(240 + 5)     # Sagittarius 5 deg -> Manava
    sag_second = C.moon_from_longitude(240 + 20)   # Sagittarius 20 deg -> Chatushpada
    assert D.VASHYA_GROUPS[C.vashya_group(cap_first)["group"]] == "Chatushpada"
    assert D.VASHYA_GROUPS[C.vashya_group(cap_second)["group"]] == "Jalachara"
    assert D.VASHYA_GROUPS[C.vashya_group(sag_first)["group"]] == "Manava"
    assert D.VASHYA_GROUPS[C.vashya_group(sag_second)["group"]] == "Chatushpada"


def test_vashya_ambiguity_flagged_without_longitude():
    shravana_p2 = M(22, 2)  # Capricorn 13d20 - 16d40, straddles 15
    assert C.vashya_group(shravana_p2)["ambiguous"] is True
    out = C.vashya(shravana_p2, M(14, 1))
    assert out["ambiguous"] and len(out["possible_scores"]) == 2
    assert C.vashya_group(M(22, 1))["ambiguous"] is False and C.vashya_group(M(22, 3))["ambiguous"] is False
    # with a longitude the ambiguity disappears
    exact = C.moon_from_longitude(270 + 14.0)
    assert exact.nak == 22 and C.vashya_group(exact)["ambiguous"] is False


# ---------------------------------------------------------------- exhaustive bounds
def test_all_pairs_bounds_and_sums():
    moons = [M(n, p) for n in range(1, 28) for p in (1, 4)]
    for b in moons:
        for g in moons:
            r = C.ashtakoota(b, g)
            for k in r["kootas"]:
                assert 0 <= k["score"] <= k["max"], (b, g, k)
            assert r["total"] == sum(k["score"] for k in r["kootas"]) <= 36
            assert r["total"] <= r["total_if_applicable_cancellations_restore_full_points"] <= 36 + 1e-9


def test_identical_moons():
    r = C.ashtakoota(M(10, 2), M(10, 2))
    assert r["total"] == 28 and r["doshas"]["nadi"]["present"]
    rules = {x["id"]: x["applies"] for x in r["doshas"]["nadi"]["cancellation_rules"]}
    assert rules["N3"] is False and rules["N1"] is False and rules["N2"] is False and rules["N4"] is True


# ---------------------------------------------------------------- cancellations
def test_nadi_cancellations():
    # Same sign, different nakshatra, same nadi: Ashwini (Aadi) and ... Aries has Ashwini(Aadi), Bharani(Madhya), Krittika p1 (Antya): none same nadi.
    # Taurus: Krittika p2-4 (Antya), Rohini (Antya) -> same sign, same nadi, different star
    k, ro = M(3, 2), M(4, 1)
    assert k.rasi == ro.rasi == 1 and C.nadi_of(3) == C.nadi_of(4)
    rules = {x["id"]: x["applies"] for x in C.nadi_cancellations(k, ro)}
    assert rules["N1"] is True
    # same nakshatra, different sign (Krittika p1 Aries vs p2 Taurus)
    a, b = M(3, 1), M(3, 2)
    rules = {x["id"]: x["applies"] for x in C.nadi_cancellations(a, b)}
    assert rules["N2"] is True
    # same star same sign different pada
    rules = {x["id"]: x["applies"] for x in C.nadi_cancellations(M(10, 1), M(10, 3))}
    assert rules["N3"] is True


def test_bhakoot_cancellations_same_lord():
    taurus, libra = M(4, 1), M(16, 1)  # Venus lords both, 6/8 relation
    b = C.bhakoot(taurus, libra)
    assert b["dosha"] and b["relation"] == "6/8"
    rules = {x["id"]: x["applies"] for x in C.bhakoot_cancellations(taurus, libra)}
    assert rules["B1"] and rules["B2"]
    res = C.ashtakoota(taurus, libra)
    assert res["doshas"]["bhakoot"]["any_rule_applies"]
    assert res["total_if_applicable_cancellations_restore_full_points"] >= res["total"] + 7


def test_gana_cancellation_flags():
    res = C.ashtakoota(M(1, 1), M(3, 1))  # Deva bride, Rakshasa groom: 0
    assert res["doshas"]["gana"]["present"]
    assert {r["id"] for r in res["doshas"]["gana"]["cancellation_rules"]} == {"G1", "G2", "G3"}
    ok = C.ashtakoota(M(1, 1), M(1, 1))
    assert ok["doshas"]["gana"]["present"] is False
