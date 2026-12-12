"""Engine for the Matching MCP: glue between the input model, the pure rules, the dosha module and Vimshottari timing.

Roles: tables are published for a bride and a groom.  `bride` / `groom` here are the table roles; for any other couple the choice of
role is the caller's, and `both_orientations` shows what changes when the roles are swapped.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import mt_astro as A
import mt_core as C
import mt_data as D
import mt_dosha as X
import mt_knowledge as K
import mt_south as S

DISCLAIMER = ("Traditional matching rules applied as written; sources disagree in places and each output names the table or rule used. "
              "This is not a prediction and not advice on whether to marry; the nadi / health remarks are tradition, not medical or genetic findings.")
YEAR_DAYS = 365.25


def _pair(bride: A.PersonInput, groom: A.PersonInput) -> tuple[A.Resolved, A.Resolved]:
    return A.resolve_person(bride), A.resolve_person(groom)


def _header(rb: A.Resolved, rg: A.Resolved) -> dict[str, Any]:
    notes = [f"{r.summary['name']}: {n}" for r in (rb, rg) for n in r.notes]
    return {"bride": rb.summary, "groom": rg.summary, "notes": notes}


# ------------------------------------------------------------------ Ashtakoota
def ashtakoota(bride: A.PersonInput, groom: A.PersonInput, vashya_table: str = "common", gana_table: str = "classical",
               both_orientations: bool = False) -> dict[str, Any]:
    rb, rg = _pair(bride, groom)
    res = C.ashtakoota(rb.moon, rg.moon, vashya_table, gana_table)
    out: dict[str, Any] = {**_header(rb, rg), **res, "disclaimer": DISCLAIMER}
    out["common_reading_of_the_total"] = ("Many sources quote 18 of 36 as the usual minimum and higher bands as better; the same sources say Nadi and Bhakoot doshas "
                                          "matter separately from the total. Shown as a statement of the convention, not a verdict.")
    if both_orientations:
        sw = C.ashtakoota(rg.moon, rb.moon, vashya_table, gana_table)
        diffs = {a["koota"]: {"as_given": a["score"], "swapped": b["score"]} for a, b in zip(res["kootas"], sw["kootas"]) if a["score"] != b["score"]}
        out["swapped_roles"] = {"total": sw["total"], "kootas_that_change": diffs, "note": "Roles swapped: the first person takes the groom's column and the second the bride's row."}
    return out


def dashakoota(bride: A.PersonInput, groom: A.PersonInput, dina_extra_counts: bool = False, stree_deergha_threshold: int = 13,
               rasi_exception: bool = True, neutral_lords_agree: bool = False) -> dict[str, Any]:
    rb, rg = _pair(bride, groom)
    return {**_header(rb, rg), **S.dashakoota(rb.moon, rg.moon, dina_extra_counts=dina_extra_counts, stree_deergha_threshold=stree_deergha_threshold,
                                              rasi_exception=rasi_exception, neutral_lords_agree=neutral_lords_agree), "disclaimer": DISCLAIMER}


def compare_variants(bride: A.PersonInput, groom: A.PersonInput) -> dict[str, Any]:
    """The same pair under every table variant and both role orientations, to show how much the total depends on the convention."""
    rb, rg = _pair(bride, groom)
    rows = []
    for vt in D.VASHYA_TABLES:
        for gt in D.GANA_TABLES:
            a = C.ashtakoota(rb.moon, rg.moon, vt, gt)
            s = C.ashtakoota(rg.moon, rb.moon, vt, gt)
            rows.append({"vashya_table": vt, "gana_table": gt, "total_as_given": a["total"], "total_roles_swapped": s["total"],
                         "with_cancellations_as_given": a["total_if_applicable_cancellations_restore_full_points"]})
    totals = [r["total_as_given"] for r in rows] + [r["total_roles_swapped"] for r in rows]
    return {**_header(rb, rg), "variants": rows, "lowest_total": min(totals), "highest_total": max(totals), "spread": max(totals) - min(totals),
            "south_indian_ten_porutham_count": S.dashakoota(rb.moon, rg.moon)["agreeing_count"], "disclaimer": DISCLAIMER}


# ------------------------------------------------------------------ Mangal dosha / 7th house
def mangal_dosha(person: A.PersonInput, houses: str = "standard", references: str = "lagna_moon_venus") -> dict[str, Any]:
    r = A.resolve_person(person)
    return {"person": r.summary, "notes": r.notes, **X.mangal_dosha(r.chart, houses, references)}


def mangal_dosha_pair(first: A.PersonInput, second: A.PersonInput, houses: str = "standard", references: str = "lagna_moon_venus") -> dict[str, Any]:
    ra, rb = A.resolve_person(first), A.resolve_person(second)
    da, db = X.mangal_dosha(ra.chart, houses, references), X.mangal_dosha(rb.chart, houses, references)
    return {"first": {"person": ra.summary, **da}, "second": {"person": rb.summary, **db}, "pair": X.mangal_pair(da, db), "disclaimer": DISCLAIMER}


def seventh_house(person: A.PersonInput) -> dict[str, Any]:
    r = A.resolve_person(person)
    return {"person": r.summary, "notes": r.notes, **X.seventh_house(r.chart)}


# ------------------------------------------------------------------ full report
def full_report(bride: A.PersonInput, groom: A.PersonInput, vashya_table: str = "common", gana_table: str = "classical",
                mangal_houses: str = "standard", mangal_references: str = "lagna_moon_venus") -> dict[str, Any]:
    rb, rg = _pair(bride, groom)
    out: dict[str, Any] = {**_header(rb, rg), "ashtakoota": C.ashtakoota(rb.moon, rg.moon, vashya_table, gana_table), "dashakoota": S.dashakoota(rb.moon, rg.moon)}
    if rb.chart is not None and rg.chart is not None:
        da, db = X.mangal_dosha(rb.chart, mangal_houses, mangal_references), X.mangal_dosha(rg.chart, mangal_houses, mangal_references)
        out["mangal_dosha"] = {"bride": da, "groom": db, "pair": X.mangal_pair(da, db)}
        out["seventh_house"] = {"bride": X.seventh_house(rb.chart), "groom": X.seventh_house(rg.chart)}
    else:
        out["mangal_dosha"] = {"available": False, "reason": "Needs a chart for both: birth data, or manual_lagna + manual_planets."}
    out["disclaimer"] = DISCLAIMER
    return out


# ------------------------------------------------------------------ partner search
def find_compatible_stars(person: A.PersonInput, role: str = "bride", top_n: int = 15, min_total: float = 0.0, exclude_nadi_dosha: bool = False,
                          exclude_bhakoot_dosha: bool = False, exclude_gana_dosha: bool = False, vashya_table: str = "common", gana_table: str = "classical") -> dict[str, Any]:
    """Rank all 108 nakshatra-pada Moon positions as partners for this person by Ashtakoota total."""
    if role not in ("bride", "groom"):
        raise C.MatchingError("role must be 'bride' or 'groom' (the table role of the given person)")
    r = A.resolve_person(person)
    rows = []
    for nak in range(1, 28):
        for pada in range(1, 5):
            cand = C.moon_from_nak_pada(nak, pada)
            res = C.ashtakoota(r.moon, cand, vashya_table, gana_table) if role == "bride" else C.ashtakoota(cand, r.moon, vashya_table, gana_table)
            d = res["doshas"]
            rows.append({"nakshatra": cand.nak_name, "pada": pada, "moon_sign": cand.sign_name, "total": res["total"], "nadi_dosha": d["nadi"]["present"],
                         "bhakoot_dosha": d["bhakoot"]["present"], "gana_dosha": d["gana"]["present"],
                         "total_if_cancellations_apply": res["total_if_applicable_cancellations_restore_full_points"],
                         "vashya_uncertain": bool(res["kootas"][1].get("ambiguous"))})
    keep = [x for x in rows if x["total"] >= min_total and not (exclude_nadi_dosha and x["nadi_dosha"]) and not (exclude_bhakoot_dosha and x["bhakoot_dosha"])
            and not (exclude_gana_dosha and x["gana_dosha"])]
    keep.sort(key=lambda x: (-x["total"], x["nakshatra"], x["pada"]))
    return {"person": r.summary, "person_role": role, "candidates_considered": len(rows), "candidates_kept": len(keep), "top": keep[:top_n],
            "note": "Moon-position-only ranking over all 108 padas; a list of who scores well on the 36-point table, not a list of people to marry.", "disclaimer": DISCLAIMER}


# ------------------------------------------------------------------ Vimshottari / dasha sandhi
def _need_birth(p: A.PersonInput, r: A.Resolved) -> None:
    if r.birth_utc is None or r.moon.lon is None:
        raise C.MatchingError(f"{p.name}: dasha work needs full birth data (date, time, place) so the Moon's longitude and the birth moment are known")


def mahadashas(moon_lon: float, birth_utc: datetime, years: float = 120.0) -> list[dict[str, Any]]:
    nak = int((moon_lon % 360.0) // C.NAK_SPAN)
    lord0 = D.DASHA_ORDER[nak % 9]
    frac = ((moon_lon % 360.0) - nak * C.NAK_SPAN) / C.NAK_SPAN
    start = birth_utc - timedelta(days=D.DASHA_YEARS[lord0] * frac * YEAR_DAYS)
    idx = D.DASHA_ORDER.index(lord0)
    out, t, total = [], start, 0.0
    while total < years + D.DASHA_YEARS[lord0]:
        lord = D.DASHA_ORDER[idx % 9]
        end = t + timedelta(days=D.DASHA_YEARS[lord] * YEAR_DAYS)
        out.append({"lord": lord, "start": t, "end": end})
        total += D.DASHA_YEARS[lord]
        t, idx = end, idx + 1
    return out


def antardashas(md: dict[str, Any]) -> list[dict[str, Any]]:
    lord = md["lord"]
    idx = D.DASHA_ORDER.index(lord)
    t, out = md["start"], []
    for k in range(9):
        al = D.DASHA_ORDER[(idx + k) % 9]
        end = t + timedelta(days=D.DASHA_YEARS[lord] * D.DASHA_YEARS[al] / 120.0 * YEAR_DAYS)
        out.append({"lord": al, "start": t, "end": end})
        t = end
    return out


def _fmt(d: datetime) -> str:
    return d.strftime("%Y-%m-%d")


def dasha_state(moon_lon: float, birth_utc: datetime, on: datetime) -> dict[str, Any]:
    mds = mahadashas(moon_lon, birth_utc, 130)
    md = next(m for m in mds if m["start"] <= on < m["end"])
    ad = next(a for a in antardashas(md) if a["start"] <= on < a["end"])
    nxt = mds[mds.index(md) + 1]
    return {"mahadasha": md["lord"], "mahadasha_start": _fmt(md["start"]), "mahadasha_end": _fmt(md["end"]), "antardasha": ad["lord"],
            "antardasha_start": _fmt(ad["start"]), "antardasha_end": _fmt(ad["end"]), "next_mahadasha": nxt["lord"],
            "months_to_next_mahadasha": round((md["end"] - on).days / 30.4375, 1), "months_since_mahadasha_start": round((on - md["start"]).days / 30.4375, 1)}


def dasha_compatibility(first: A.PersonInput, second: A.PersonInput, on_date: Optional[str] = None, window_months: float = 12.0) -> dict[str, Any]:
    """Current Vimshottari periods of both, how the two mahadasha lords regard each other, and whether either person's mahadasha changes within the window."""
    ra, rb = A.resolve_person(first), A.resolve_person(second)
    _need_birth(first, ra)
    _need_birth(second, rb)
    on = datetime.fromisoformat(on_date).replace(tzinfo=timezone.utc) if on_date else datetime.now(timezone.utc)
    sa, sb = dasha_state(ra.moon.lon, ra.birth_utc, on), dasha_state(rb.moon.lon, rb.birth_utc, on)  # type: ignore[arg-type]
    la, lb = sa["mahadasha"], sb["mahadasha"]
    near_a = sa["months_to_next_mahadasha"] <= window_months or sa["months_since_mahadasha_start"] <= window_months
    near_b = sb["months_to_next_mahadasha"] <= window_months or sb["months_since_mahadasha_start"] <= window_months

    def rel(a: str, b: str) -> str:
        return "same planet" if a == b else (C.view(a, b) if a in D.FRIENDS and b in D.FRIENDS else "n/a (node)")

    return {"on": _fmt(on), "window_months": window_months, "first": {"person": ra.summary["name"], **sa}, "second": {"person": rb.summary["name"], **sb},
            "mahadasha_lords_relation": {"first_regards_second": rel(la, lb), "second_regards_first": rel(lb, la)},
            "mahadasha_change_within_window": {"first": near_a, "second": near_b, "both": near_a and near_b},
            "note": ("'Dasha sandhi' (a junction between two mahadashas) is treated by some authors as a delicate time to start a marriage; this is one such reading, "
                     "not a standard koota. Periods use Vimshottari with a 365.25-day year from the Moon's sidereal longitude."), "disclaimer": DISCLAIMER}


# ------------------------------------------------------------------ knowledge
def explain_koota(name: str) -> dict[str, Any]:
    return K.explain(name)


def list_sources() -> dict[str, Any]:
    return {"sources": K.SOURCES, "caveat": "Rule statements come from modern summaries and compiled notes of classical verses; the classical texts were not consulted directly."}


def nakshatra_lookup(nakshatra: Optional[str | int] = None) -> dict[str, Any]:
    if nakshatra is None:
        return {"nakshatras": [K.nakshatra_row(n) for n in range(1, 28)]}
    return K.nakshatra_row(A.parse_nakshatra(nakshatra))


def moon_position(person: A.PersonInput) -> dict[str, Any]:
    r = A.resolve_person(person)
    return {**r.summary, "notes": r.notes, "chart_available": r.chart is not None}
