"""Vastu geometry: bearing -> outer pada (32) -> zone (16), entrance checks, and the 81-pada mandala layout."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import vastu_data as D


class VastuError(ValueError):
    pass


PADA_ARC = 360.0 / 32  # 11.25 degrees


def _pada_record(side: str, idx: int) -> Dict[str, Any]:
    name, effect, val = D.PADAS[side][idx]
    key = name.split(" ")[0]
    return {"side": side, "number_on_side": idx + 1, "label": f"{side}{idx + 1}", "devata": name, "classical_effect": effect,
            "valence": {"A": "auspicious", "I": "inauspicious", "M": "mixed"}[val],
            "tradition_note": D.PADA_TRADITION_NOTE.get(key)}


def pada_global_index(bearing: float) -> int:
    """Global index 0..31 of the outer pada containing `bearing` (degrees clockwise from true north); ring starts at the NW corner (315 deg)."""
    return int((((bearing % 360.0) - 315.0) % 360.0) // PADA_ARC)


def pada_at_bearing(bearing: float) -> Dict[str, Any]:
    side, idx = D.PADA_ORDER[pada_global_index(bearing)]
    rec = _pada_record(side, idx)
    start = (315.0 + pada_global_index(bearing) * PADA_ARC) % 360.0
    rec["bearing_range"] = [round(start, 2), round((start + PADA_ARC) % 360.0, 2)]
    return rec


def side_padas(side: str) -> List[Dict[str, Any]]:
    side = norm_side(side)
    out = []
    for i in range(8):
        r = _pada_record(side, i)
        g = D.PADA_ORDER.index((side, i))
        start = (315.0 + g * PADA_ARC) % 360.0
        r["bearing_range"] = [round(start, 2), round((start + PADA_ARC) % 360.0, 2)]
        out.append(r)
    return out


def norm_side(s: str) -> str:
    s = str(s).strip().upper()
    names = {"NORTH": "N", "EAST": "E", "SOUTH": "S", "WEST": "W"}
    s = names.get(s, s)
    if s not in D.PADA_SIDES:
        raise VastuError(f"side must be one of N, E, S, W (got '{s}')")
    return s


def norm_dir(d: str) -> str:
    """Accept N/NE/... or words like 'north-east', 'northeast', 'ishanya', 'agneya'."""
    s = str(d).strip().upper().replace("-", "").replace(" ", "").replace("_", "")
    words = {"NORTH": "N", "NORTHEAST": "NE", "EAST": "E", "SOUTHEAST": "SE", "SOUTH": "S", "SOUTHWEST": "SW", "WEST": "W", "NORTHWEST": "NW",
             "ISHANYA": "NE", "ISHANA": "NE", "AGNEYA": "SE", "NAIRRITYA": "SW", "NAIRUTYA": "SW", "VAYAVYA": "NW", "UTTARA": "N",
             "PURVA": "E", "DAKSHINA": "S", "PASCHIMA": "W"}
    s = words.get(s, s)
    if s in D.DIRS8:
        return s
    raise VastuError(f"Unknown direction '{d}'. Use one of {D.DIRS8}")


def norm_zone(z: str) -> str:
    """Accept 8 directions or 16-zone names (NNE, ENE, ...)."""
    s = str(z).strip().upper().replace("-", "").replace(" ", "")
    if s in D.ZONES16:
        return s
    if s in ("CENTER", "CENTRE", "BRAHMASTHAN", "BRAHMASTHANA"):
        return "CENTER"
    return norm_dir(z)


def zone_at_bearing(bearing: float) -> str:
    return D.ZONES16[int(((bearing % 360.0) + 11.25) // 22.5) % 16]


def zone_padas(zone: str) -> List[Dict[str, Any]]:
    zone = norm_zone(zone)
    if zone == "CENTER":
        return []
    k = D.ZONES16.index(zone)
    start_g = int((((k * 22.5 - 11.25) - 315.0) % 360.0) // PADA_ARC)
    out = []
    for g in (start_g, (start_g + 1) % 32):
        side, idx = D.PADA_ORDER[g]
        r = _pada_record(side, idx)
        out.append(r)
    return out


def zone_card(zone: str) -> Dict[str, Any]:
    zone = norm_zone(zone)
    if zone == "CENTER":
        return {"zone": "CENTER", "name": "Brahmasthana (centre)", "deity": "Brahma", "element": "Space (Akasha)",
                "guidance": "Keep open, light and uncluttered; no heavy load, toilet, kitchen or staircase at the centre."}
    k = D.ZONES16.index(zone)
    card: Dict[str, Any] = {"zone": zone, "bearing_centre": k * 22.5, "bearing_range": [(k * 22.5 - 11.25) % 360, (k * 22.5 + 11.25) % 360],
                            "outer_padas": [f"{p['label']} {p['devata']} ({p['valence']})" for p in zone_padas(zone)],
                            "modern_school_use": D.ZONE_MODERN_USE[zone]}
    if zone in D.DIKPALA:
        dk = D.DIKPALA[zone]
        card.update({"name": D.DIR_NAME[zone], "classical": True, "deity": dk["deity"], "planet": dk["planet"], "element": dk["element"],
                     "themes": dk["themes"]})
    else:
        a, b = D.ZONE_NEIGHBOURS[zone]
        card.update({"name": f"{zone} (between {a} and {b})", "classical": False,
                     "blend_of": {a: D.DIKPALA[a]["deity"], b: D.DIKPALA[b]["deity"]},
                     "note": "Intermediate zone of the 16-zone refinement: judged as a blend of its two neighbours; uses are modern-school."})
    return card


def check_entrance(side: Optional[str] = None, pada_number: Optional[int] = None, bearing: Optional[float] = None,
                   door_offset: Optional[float] = None, frontage: Optional[float] = None) -> Dict[str, Any]:
    """Locate a door on the 32-pada ring.

    Provide ONE of: `bearing` (degrees clockwise from true north from the plot centre to the door); `side` + `pada_number` (1..8, counted from the
    NW corner for N, NE for E, SE for S, SW for W); or `side` + `door_offset` + `frontage` (distance of the door centre from that side's first
    corner, and the length of that side, same unit)."""
    if bearing is not None:
        p = pada_at_bearing(bearing)
        how = f"bearing {bearing} deg"
    else:
        if side is None:
            raise VastuError("Give `bearing`, or `side` with `pada_number`, or `side` with `door_offset` and `frontage`.")
        side = norm_side(side)
        if pada_number is None:
            if door_offset is None or not frontage or frontage <= 0:
                raise VastuError("With `side`, give `pada_number` (1-8) or both `door_offset` and `frontage`.")
            if not 0 <= door_offset <= frontage:
                raise VastuError("door_offset must lie between 0 and frontage")
            pada_number = min(8, int(door_offset / frontage * 8) + 1)
        if not 1 <= int(pada_number) <= 8:
            raise VastuError("pada_number must be 1..8")
        p = side_padas(side)[int(pada_number) - 1]
        how = f"side {side}, pada {pada_number}"
    p = dict(p)
    p["located_by"] = how
    p["zone16"] = zone_at_bearing(sum(p["bearing_range"]) / 2 if p["bearing_range"][0] < p["bearing_range"][1] else (p["bearing_range"][0] + 360 + p["bearing_range"][1]) / 2)
    p["good_alternatives_on_side"] = [f"{q['label']} {q['devata']}" for q in side_padas(p["side"]) if q["valence"] == "auspicious"]
    p["source"] = "Brihat Samhita 53.71-75 (door effects by pada), via Bhat's commentary-based allocation"
    return p


def mandala_layout(grid: int = 81) -> Dict[str, Any]:
    """Devata layout of the Vastu Purusha Mandala (81-pada Paramashayika or 64-pada Manduka), summarised by ring."""
    if grid not in (81, 64, 9):
        raise VastuError("grid must be 81, 64 or 9")
    if grid == 9:
        return {"grid": 9, "cells": {z: D.DIKPALA[z]["deity"] for z in D.DIRS8} | {"CENTER": "Brahma"},
                "note": "Nine-zone simplification: eight Dikpalas around Brahma at the centre."}
    outer = [f"{s}{i + 1} {D.PADAS[s][i][0]}" for s, i in D.PADA_ORDER]
    brahma = {"81": "Brahma holds the central 9 padas (3x3)", "64": "Brahma holds the central 4 padas (2x2)"}[str(grid)]
    return {"grid": grid, "outer_ring_32": outer,
            "inner": {"Brahma": brahma,
                      "axis_devatas_adjoining_brahma": {"E": "Aryaman", "S": "Vivasvan", "W": "Mitra", "N": "Prithvidhara"}},
            "counts": {"total_devatas_81": 45, "outer": 32, "inner": 13},
            "note": ("The 81-pada mandala has 45 devatas: 32 on the outer ring and 13 inside (Brahma plus 12). Outer-pada names/effects above are "
                     "the ones used for entrance judgments. Inner-ring placement details vary by text (Brihat Samhita, Mayamata, Manasara); "
                     "this summary lists counts rather than asserting one text's inner placement."),
            "brahmasthana": "Central open space: keep light and uncluttered."}
