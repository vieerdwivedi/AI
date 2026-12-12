"""Ayadi (Ayadi-shadvarga) building-dimension formulae.

Formulae (Samarangana Sutradhara / Mayamata tradition, as commonly tabulated):
  Aya    = (length x 8) mod 12        Vyaya = (breadth x 9) mod 10      (Aya should exceed Vyaya)
  Rksha  = (length x 8) mod 27        (a nakshatra; judge it by Tara Bala against the owner's birth star)
  Yoni   = (breadth x 3) mod 8        (odd = Dhvaja, Simha, Vrishabha, Gaja: good; even: bad)
  Vara   = (height  x 9) mod 7        Tithi = (height x 9) mod 30
Convention used here: a remainder of 0 counts as the divisor (12, 10, 27, 8, 30), Vara 1 = Sunday ... 0 = Saturday.
The numbers are whole units; measures are rounded to the nearest whole unit of the chosen basis. This is traditional numerology applied
to dimensions, not building science.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import vastu_data as D
from vastu_geometry import VastuError


def to_basis(value: float, unit: str, basis: str) -> int:
    unit = unit.strip().lower()
    if unit not in D.UNIT_TO_HASTA:
        raise VastuError(f"Unknown unit '{unit}'. Use one of {sorted(D.UNIT_TO_HASTA)}")
    if value <= 0:
        raise VastuError("dimensions must be positive")
    if basis == "as_given":
        return int(round(value))
    if basis == "hasta":
        return int(round(value * D.UNIT_TO_HASTA[unit]))
    raise VastuError("measure_basis must be 'as_given' or 'hasta'")


def _rem(x: int, mult: int, div: int) -> int:
    r = (x * mult) % div
    return div if r == 0 else r


def tara_between(janma_idx: int, other_idx: int) -> Dict[str, Any]:
    count = (other_idx - janma_idx) % 27 + 1
    tara = (count - 1) % 9 + 1
    return {"count_from_janma_nakshatra": count, "tara_number": tara, "tara": D.TARA_NAMES[tara],
            "quality": "good" if tara in D.TARA_GOOD else "bad" if tara in D.TARA_BAD else "neutral (Janma)"}


def ayadi(length: float, breadth: float, height: Optional[float] = None, unit: str = "feet", measure_basis: str = "as_given",
          use_perimeter: bool = False, owner_nakshatra: Optional[int] = None, facing: Optional[str] = None) -> Dict[str, Any]:
    L = to_basis(length, unit, measure_basis)
    B = to_basis(breadth, unit, measure_basis)
    Lm = 2 * (L + B) if use_perimeter else L
    aya = _rem(Lm, 8, 12)
    vyaya = _rem(B, 9, 10)
    rk = _rem(Lm, 8, 27)
    yoni = _rem(B, 3, 8)
    out: Dict[str, Any] = {
        "inputs": {"length": length, "breadth": breadth, "height": height, "unit": unit, "measure_basis": measure_basis,
                   "values_used": {"length": L, "breadth": B, "length_term_for_aya_rksha": Lm}, "use_perimeter": use_perimeter},
        "aya": {"value": aya, "rule": "(length x 8) mod 12"},
        "vyaya": {"value": vyaya, "rule": "(breadth x 9) mod 10"},
        "aya_exceeds_vyaya": aya > vyaya,
        "rksha": {"value": rk, "nakshatra": D.NAKSHATRAS[rk - 1], "rule": "(length x 8) mod 27"},
        "yoni": {"value": yoni, "name": D.YONI_NAMES[yoni], "good": yoni in D.YONI_GOOD, "traditional_direction": D.YONI_DIR[yoni],
                 "rule": "(breadth x 3) mod 8"},
    }
    if owner_nakshatra is not None:
        t = tara_between(owner_nakshatra, rk - 1)
        t["owner_nakshatra"] = D.NAKSHATRAS[owner_nakshatra]
        out["rksha"]["tara_vs_owner"] = t
    if facing:
        out["yoni"]["orientation_matches_facing"] = (D.YONI_DIR[yoni] == facing)
    if height is not None:
        H = to_basis(height, unit, measure_basis)
        vr = _rem(H, 9, 7)
        wd = (vr - 1) % 7
        tt = _rem(H, 9, 30)
        out["vara"] = {"value": vr, "weekday": D.WEEKDAYS[wd], "lord": D.WEEKDAY_LORD[wd], "rule": "(height x 9) mod 7",
                       "note": "Tuesday/Saturday are the less-favoured outcomes in popular practice."}
        out["tithi"] = {"value": tt, "name": ("Amavasya" if tt == 30 else "Purnima" if tt == 15 else D.TITHI_NAMES[(tt - 1) % 15]),
                        "rikta_or_amavasya": (tt % 15) in D.RIKTA_TITHIS or tt == 30, "rule": "(height x 9) mod 30"}
        out["inputs"]["values_used"]["height"] = H
    reasons: List[str] = []
    must_ok = True
    if not out["aya_exceeds_vyaya"]:
        must_ok = False
        reasons.append(f"Aya ({aya}) does not exceed Vyaya ({vyaya}).")
    if yoni not in D.YONI_GOOD:
        must_ok = False
        reasons.append(f"Yoni {yoni} ({D.YONI_NAMES[yoni]}) is even/unfavourable (odd yonis are favoured).")
    if owner_nakshatra is not None and out["rksha"]["tara_vs_owner"]["quality"] == "bad":
        reasons.append(f"Rksha star {out['rksha']['nakshatra']} is a {out['rksha']['tara_vs_owner']['tara']} tara from the owner's star.")
    if height is not None:
        if out["tithi"]["rikta_or_amavasya"]:
            reasons.append("Height-Tithi falls on a Rikta tithi or Amavasya.")
        if out["vara"]["weekday"] in ("Tuesday", "Saturday"):
            reasons.append(f"Height-Vara is {out['vara']['weekday']} (less favoured).")
    out["verdict"] = {"core_checks_pass": must_ok, "all_checks_pass": must_ok and not reasons,
                      "issues": reasons or ["none"],
                      "caveat": "Traditional numerology on dimensions; whole-unit rounding and the choice of hasta length change every result."}
    return out


def suggest_dimensions(length: float, breadth: float, unit: str = "feet", measure_basis: str = "as_given", tolerance: int = 3,
                       owner_nakshatra: Optional[int] = None, use_perimeter: bool = False, max_results: int = 8) -> Dict[str, Any]:
    L0 = to_basis(length, unit, measure_basis)
    B0 = to_basis(breadth, unit, measure_basis)
    tolerance = max(1, min(int(tolerance), 12))
    found = []
    for L in range(max(1, L0 - tolerance), L0 + tolerance + 1):
        for B in range(max(1, B0 - tolerance), B0 + tolerance + 1):
            Lm = 2 * (L + B) if use_perimeter else L
            aya, vyaya, yoni = _rem(Lm, 8, 12), _rem(B, 9, 10), _rem(B, 3, 8)
            if not (aya > vyaya and yoni in D.YONI_GOOD):
                continue
            rk = _rem(Lm, 8, 27)
            tara = tara_between(owner_nakshatra, rk - 1)["quality"] if owner_nakshatra is not None else None
            if tara == "bad":
                continue
            found.append({"length": L, "breadth": B, "aya": aya, "vyaya": vyaya, "yoni": D.YONI_NAMES[yoni],
                          "rksha": D.NAKSHATRAS[rk - 1], "tara_vs_owner": tara,
                          "distance": abs(L - L0) + abs(B - B0)})
    found.sort(key=lambda r: (r["distance"], 0 if r["tara_vs_owner"] == "good" else 1, r["length"], r["breadth"]))
    return {"requested": {"length": L0, "breadth": B0, "unit": unit if measure_basis == "as_given" else "hasta"},
            "count_found": len(found), "options": found[:max_results],
            "note": "Nearest whole-unit pairs passing Aya>Vyaya and odd Yoni (and a non-bad Tara vs the owner's star when given). Distances are in whole units."}
