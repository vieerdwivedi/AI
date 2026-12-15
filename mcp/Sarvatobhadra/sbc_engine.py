"""Sarvatobhadra Chakra engine: grid geometry, vedha lines (three published schools), graha state, natal reference points, transit analysis, scanning.

Pure functions over sbc_data tables plus the Sky objects of sbc_chart. See sbc_guide.py for sources and for where the literature disagrees.
"""

from __future__ import annotations

from typing import Any, Optional

import sbc_data as D
from sbc_chart import ChartError, Moment, Sky, build_sky, clock_warning, shift, tithi_number

SCHOOLS = {
    "all_three": "Every graha pierces all three lines (front, left, right) and every cell on them. P.V.R. Narasimha Rao, Vedic Astrology: An Integrated Approach "
                 "ch.26; implemented in Jagannatha Hora.",
    "classical_single": "One operative line per graha, chosen by motion (Phaladeepika XXVI.48 and the Horaratna/Rajavijaya verses quoted there): retrograde -> right, "
                        "swift -> left, mean -> front; Sun and Moon left, Rahu and Ketu right. The front line strikes only the nakshatra at its far end; the side lines "
                        "strike stars, consonants, rasis and vowels only (not the tithi/vara cells) unless sides_include_tithi_vara=true.",
    "predominance": "All three lines exist but motion decides which predominates (Sanjay Rath / SJC teaching, as summarised by modern calculators): luminaries never "
                    "pierce backward (no right line), the nodes never pierce forward (no left line). Every existing line strikes every cell on it; the motion line is flagged predominant.",
}
DIRECTIONS = ("front", "left", "right")


class SBCError(ValueError):
    pass


# ---------------------------------------------------------------------------------------------- grid
def cell_info(rc: tuple[int, int]) -> dict[str, Any]:
    r, c = rc
    kind, key = D.GRID_TOKENS[r][c]
    out = {"row": r, "col": c, "kind": kind, "key": key, "label": D.GRID_LABELS[r][c]}
    if kind == "vowel":
        out["roman"] = D.VOWEL_DEV[key]
    elif kind == "consonant":
        out["roman"] = D.CONSONANTS[key]
    elif kind == "tithi":
        out["tithis"] = D.GROUP_TITHIS[key]
        out["weekdays"] = D.GROUP_WEEKDAYS[key]
        out["varga"] = D.GROUP_VARGA[key]
    return out


def grid_report(include_cells: bool = True) -> dict[str, Any]:
    rows = [[cell_info((r, c)) if include_cells else D.GRID_LABELS[r][c] for c in range(9)] for r in range(9)]
    return {
        "orientation": "row 0 = north (top), col 8 = east (right). Nakshatras run clockwise from Krittika on the east wall (right column, second cell from the top).",
        "grid": rows, "text": [" | ".join(f"{x:<18}" for x in row) for row in D.GRID_LABELS],
        "counts": D.KIND_COUNTS, "total": 81,
        "rings": {"outer (32)": "28 nakshatras + 4 corner vowels", "second (24)": "20 akshara cells + 4 vowels", "third (16)": "12 rasis + 4 vowels", "fourth (8)": "4 tithi groups + 4 vowels",
                  "centre (1)": "Poorna (5, 10, 15, 20, 25, 30) with Saturday"},
        "vowel_cells": "the 16 cells on the two diagonals, dealt clockwise from the NE corner one per arm in turn: a aa i ee / u uu ri rii / lri lrii e ai / o au am ah",
    }


def find_cells(query: str) -> list[dict[str, Any]]:
    q = query.strip()
    if not q:
        raise SBCError("Empty query")
    hits: list[tuple[int, int]] = []

    def add(tok: tuple[str, str]) -> None:
        rc = D.CELL_OF[tok]
        if rc not in hits:
            hits.append(rc)

    try:
        add(("nakshatra", D.norm_nak(q)))
    except ValueError:
        pass
    try:
        add(("rasi", D.norm_sign(q)))
    except ValueError:
        pass
    ql = q.lower()
    for wd in D.VARA_LORDS:
        if ql == wd.lower() or ql == wd.lower()[:3]:
            add(("tithi", D.VARA_GROUP[wd]))
    for g in D.TITHI_GROUPS:
        if ql == g.lower():
            add(("tithi", g))
    if q.isdigit() and 1 <= int(q) <= 30:
        add(("tithi", D.TITHI_GROUPS[(int(q) - 1) % 5]))
    for dev in D.VOWEL_DEV:
        if q == dev or ql == D.VOWEL_DEV[dev]:
            add(("vowel", dev))
    for dev, lab in D.CONSONANTS.items():
        if q == dev or q == lab:
            add(("consonant", dev))
        elif ql == lab.lower() and q not in ("da", "Da", "ta", "Ta"):
            add(("consonant", dev))
    if q in D.LETTER_ALIAS_CELL:
        add(("consonant", D.LETTER_ALIAS_CELL[q]))
    if not hits:
        raise SBCError(f"Nothing in the chakra matches '{query}'. Try a nakshatra, sign, weekday, tithi group/number, vowel or akshara (Devanagari or roman).")
    return [cell_info(rc) for rc in hits]


# ---------------------------------------------------------------------------------------------- lines
def _walk(rc: tuple[int, int], d: tuple[int, int]) -> list[tuple[int, int]]:
    out = []
    r, c = rc[0] + d[0], rc[1] + d[1]
    while 0 <= r < 9 and 0 <= c < 9:
        out.append((r, c))
        r, c = r + d[0], c + d[1]
    return out


def raw_lines(nak: str) -> dict[str, Any]:
    """Geometric front/left/right lines from a border nakshatra (all cells passed, start excluded). Left = the diagonal on the zodiacal (clockwise) side."""
    nak = D.norm_nak(nak)
    rc = D.CELL_OF[("nakshatra", nak)]
    geo = D.border_geometry(rc)
    if geo is None:  # pragma: no cover - every nakshatra cell is a non-corner border cell
        raise SBCError(f"{nak} has no border geometry")
    n, t = geo["inward"], geo["clockwise"]
    dirs = {"front": n, "left": (n[0] + t[0], n[1] + t[1]), "right": (n[0] - t[0], n[1] - t[1])}
    return {"nakshatra": nak, "cell": rc, "side": geo["side"], "lines": {k: _walk(rc, v) for k, v in dirs.items()}}


def directions_for(graha: str, motion: str, school: str) -> dict[str, bool]:
    """{direction: predominant?} for a graha in a school."""
    if school not in SCHOOLS:
        raise SBCError(f"school must be one of {list(SCHOOLS)}")
    if graha in ("Sun", "Moon"):
        by_motion = "left"
    elif graha in ("Rahu", "Ketu"):
        by_motion = "right"
    else:
        by_motion = {"retrograde": "right", "swift": "left", "mean": "front"}[motion]
    if school == "all_three":
        return {d: True for d in DIRECTIONS}
    if school == "classical_single":
        return {by_motion: True}
    out = {d: d == by_motion for d in DIRECTIONS}
    if graha in ("Sun", "Moon"):
        out.pop("right")
    if graha in ("Rahu", "Ketu"):
        out.pop("left")
    return out


def pierce(graha: str, lon: float, motion: str, school: str = "all_three", sides_include_tithi_vara: bool = False) -> dict[str, Any]:
    """Everything a graha at sidereal `lon` strikes on the chakra."""
    nak, _, _ = D.nakshatra28(lon)
    rl = raw_lines(nak)
    dirs = directions_for(graha, motion, school)
    cells: dict[tuple[int, int], list[str]] = {}
    lines_out: dict[str, Any] = {}
    for d, predominant in dirs.items():
        line = rl["lines"][d]
        if school == "classical_single":
            if d == "front":
                struck = line[-1:]  # far-end nakshatra only
            else:
                struck = line if sides_include_tithi_vara else [x for x in line if D.GRID_TOKENS[x[0]][x[1]][0] != "tithi"]
        else:
            struck = line
        for x in struck:
            cells.setdefault(x, []).append(d)
        lines_out[d] = {"predominant": predominant, "path": [D.GRID_LABELS[r][c] for r, c in line], "struck": [D.GRID_LABELS[r][c] for r, c in struck]}
    corner = None
    for vow, z in D.CORNER_ZONES.items():
        if z["from"] <= lon % 360.0 < z["to"]:
            corner = vow
    extra = list(D.EXTRA_LETTERS.get(nak, []))
    return {"graha": graha, "nakshatra": nak, "from_cell": rl["cell"], "side": rl["side"], "directions": dirs, "lines": lines_out, "cells": cells,
            "corner_vowel": corner, "extra_letters": extra}


# ---------------------------------------------------------------------------------------------- graha state
def graha_states(sky: Sky, moon_rule: str = "tithi_band", mercury_rule: str = "with_malefic") -> dict[str, dict[str, Any]]:
    if moon_rule not in ("tithi_band", "paksha", "always_benefic"):
        raise SBCError("moon_rule must be tithi_band, paksha or always_benefic")
    if mercury_rule not in ("with_malefic", "always_benefic"):
        raise SBCError("mercury_rule must be with_malefic or always_benefic")
    tithi = sky.tithi
    sign_of = {g: int(sky.lon[g] // 30) for g in D.GRAHAS}
    out: dict[str, dict[str, Any]] = {}
    for g in D.GRAHAS:
        lon = sky.lon[g]
        nak, s, e = D.nakshatra28(lon)
        sign = sign_of[g]
        motion = sky.motion.get(g, "mean")
        reason = ""
        if g in D.MALEFICS:
            nature, reason = "malefic", "natural malefic"
        elif g in D.BENEFICS:
            nature, reason = "benefic", "natural benefic"
        elif g == "Moon":
            if moon_rule == "always_benefic":
                nature, reason = "benefic", "Moon treated as benefic (rule)"
            elif moon_rule == "paksha":
                nature = "malefic" if tithi >= 16 else "benefic"
                reason = f"waning Moon (tithi {tithi})" if tithi >= 16 else f"waxing Moon (tithi {tithi})"
            else:
                bad = tithi <= 4 or tithi >= 26
                nature = "malefic" if bad else "benefic"
                reason = f"tithi {tithi}: " + ("Krishna 11 - Shukla 4 band is malefic" if bad else "Shukla 5 - Krishna 10 band is benefic")
        else:  # Mercury
            comp = [x for x in D.MALEFICS if x != "Mercury" and sign_of[x] == sign]
            if mercury_rule == "with_malefic" and comp:
                nature, reason = "malefic", "joined with " + ", ".join(comp)
            else:
                nature, reason = "benefic", "alone or with benefics" if mercury_rule == "with_malefic" else "Mercury treated as benefic (Phaladeepika)"
        mult, why = 1.0, []
        if motion == "retrograde" and g in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
            mult *= 2.0
            why.append("retrograde x2")
        if g in D.EXALT_SIGN and sign == D.EXALT_SIGN[g]:
            mult *= 3.0
            why.append("exalted x3")
        if g in D.DEBIL_SIGN and sign == D.DEBIL_SIGN[g]:
            mult *= 0.5
            why.append("debilitated x0.5")
        deg_in_nak = lon - s
        out[g] = {"graha": g, "longitude": round(lon, 4), "sign": D.SIGNS[sign], "degrees_in_sign": round(lon % 30, 4), "nakshatra": nak,
                  "nakshatra_27": D.nakshatra27(lon), "degrees_in_nakshatra": round(deg_in_nak, 4), "motion": motion,
                  "speed_deg_per_day": round(sky.speed[g], 4) if g in sky.speed else None, "nature": nature, "nature_reason": reason,
                  "strength": mult, "strength_reasons": why}
    return out


# ---------------------------------------------------------------------------------------------- names
_DIGRAPHS = ["chh", "ksh", "kh", "gh", "ch", "jh", "th", "dh", "ph", "bh", "sh", "ng", "ny"]
_ROMAN_CONS = {"k": "क", "g": "ग", "c": "क", "j": "ज", "t": "त", "d": "द", "n": "न", "p": "प", "b": "ब", "m": "म", "y": "य", "r": "र", "l": "ल", "v": "व", "w": "व",
               "s": "स", "h": "ह", "f": "फ", "z": "ज", "q": "क", "x": "क"}
_ROMAN_DIGRAPH = {"kh": "ख", "gh": "घ", "ch": "च", "chh": "छ", "jh": "झ", "th": "थ", "dh": "ध", "ph": "फ", "bh": "भ", "sh": "श", "ng": "ङ", "ny": "ञ", "ksh": "क"}
_VOWEL_TOKENS = ["aa", "ai", "au", "ee", "ii", "oo", "uu", "a", "e", "i", "o", "u"]
_VOWEL_MAP = {"a": "अ", "aa": "आ", "i": "इ", "ii": "ई", "ee": "ई", "u": "उ", "uu": "ऊ", "oo": "ऊ", "ri": "ऋ", "e": "ए", "ai": "ऐ", "o": "ओ", "au": "औ"}
_DEV_CONS_RANGE = (0x0915, 0x0939)
_DEV_MATRA = {"ा": "आ", "ि": "इ", "ी": "ई", "ु": "उ", "ू": "ऊ", "ृ": "ऋ", "े": "ए", "ै": "ऐ", "ो": "ओ", "ौ": "औ", "ं": "अं", "ः": "अः"}
_DEV_VOWELS = {"अ", "आ", "इ", "ई", "उ", "ऊ", "ऋ", "ॠ", "ऌ", "ॡ", "ए", "ऐ", "ओ", "औ"}


def parse_name(name: str, akshara: Optional[str] = None, svara: Optional[str] = None) -> dict[str, Any]:
    """First akshara and first svara of a name. Devanagari or roman input. Roman input is read phonetically in the Indian way (d, t dental; no retroflex
    distinction): pass `akshara` (Devanagari consonant) and/or `svara` (Devanagari vowel or roman label) to override."""
    raw = name.strip()
    if not raw:
        raise SBCError("name is empty")
    cons: Optional[str] = None
    vow: Optional[str] = None
    notes: list[str] = []
    first = raw[0]
    if "\u0900" <= first <= "\u097f":
        if first in _DEV_VOWELS:
            vow = first
            if len(raw) > 1 and raw[1] in ("ं", "ः"):
                vow = _DEV_MATRA[raw[1]]
        elif _DEV_CONS_RANGE[0] <= ord(first) <= _DEV_CONS_RANGE[1]:
            cons = first
            nxt = raw[1] if len(raw) > 1 else ""
            if nxt == "्":
                vow = "अ"
                notes.append("conjunct: first consonant of the cluster used")
            else:
                vow = _DEV_MATRA.get(nxt, "अ")
        else:
            raise SBCError(f"Cannot read the first character '{first}'")
    else:
        s = "".join(ch for ch in raw.lower() if ch.isalpha())
        if not s:
            raise SBCError("name has no letters")
        i = 0
        if s[0] in "aeiou":
            for t in _VOWEL_TOKENS:
                if s.startswith(t):
                    vow = _VOWEL_MAP.get(t, "अ")
                    break
        else:
            for t in ["chh", "ksh"] + [x for x in _DIGRAPHS if len(x) == 2]:
                if s.startswith(t):
                    cons, i = _ROMAN_DIGRAPH[t], len(t)
                    break
            else:
                if s[0] in _ROMAN_CONS:
                    cons, i = _ROMAN_CONS[s[0]], 1
                else:
                    raise SBCError(f"Cannot read the first letter '{s[0]}'")
            rest = s[i:]
            vow = "अ"
            for t in _VOWEL_TOKENS:
                if rest.startswith(t):
                    vow = _VOWEL_MAP.get(t, "अ")
                    break
            if rest.startswith("a") is False and rest[:1] and rest[0] not in "aeiou":
                notes.append("no vowel after the first consonant: short 'a' assumed")
    if akshara:
        if akshara not in D.CONSONANTS and akshara not in D.EXTRA_LETTER_LABEL:
            raise SBCError(f"akshara '{akshara}' is not a known consonant")
        cons = akshara
    if svara:
        vow = D.VOWEL_BY_LABEL.get(svara.lower(), svara)
        if vow not in D.VOWEL_DEV and vow not in _DEV_VOWELS:
            raise SBCError(f"svara '{svara}' is not one of the 16 vowels")
    if cons is None:
        cons = "अ"
        notes.append("vowel-initial name: the 'a' akshara cell is used for the akshara point")
    return {"name": raw, "akshara": cons, "akshara_roman": D.CONSONANTS.get(cons) or D.EXTRA_LETTER_LABEL.get(cons, cons),
            "svara": vow, "svara_roman": D.VOWEL_DEV.get(vow, vow), "notes": notes}


def resolve_letter(letter: str) -> dict[str, Any]:
    """Where an akshara lives: its own cell, another letter's cell (b=v, sh=s, Sh=kh) or, for the letters with no cell, a nakshatra that carries it."""
    base = letter
    if base in D.LETTER_ALIAS_CELL:
        base = D.LETTER_ALIAS_CELL[base]
    if base in D.CONSONANTS:
        return {"letter": letter, "cell": D.CELL_OF[("consonant", base)], "via_nakshatra": None}
    for nak, letters in D.EXTRA_LETTERS.items():
        if letter in letters:
            return {"letter": letter, "cell": None, "via_nakshatra": nak}
    raise SBCError(f"Letter '{letter}' is not placed in the chakra")


# ---------------------------------------------------------------------------------------------- special nakshatras
def _ord(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def special_nakshatras(janma: str, scheme: str = "phaladeepika_28") -> dict[str, Any]:
    if scheme not in D.SPECIAL_SCHEMES:
        raise SBCError(f"scheme must be one of {list(D.SPECIAL_SCHEMES)}")
    janma = D.norm_nak(janma)
    if janma == "Abhijit":
        raise SBCError("The janma nakshatra is one of the 27 (a Moon in the Abhijit span is Uttara Ashadha or Shravana); give one of those.")
    sc = D.SPECIAL_SCHEMES[scheme]
    seq = D.NAK28 if sc["count"] == 28 else D.NAK27
    i0 = seq.index(janma)
    out = {name: {"count": n, "nakshatra": seq[(i0 + n - 1) % len(seq)], "meaning": D.SPECIAL_MEANING[name]} for name, n in sc["points"].items()}
    return {"scheme": scheme, "janma_nakshatra": janma, "points": out}


# ---------------------------------------------------------------------------------------------- references
def build_references(janma_nakshatra: Optional[str] = None, rasi: Optional[str] = None, name: Optional[str] = None, tithi: Optional[int] = None,
                     vara: Optional[str] = None, special_scheme: Optional[str] = "phaladeepika_28", special_points: Optional[list[str]] = None,
                     extra_nakshatras: Optional[list[str]] = None, extra_rasis: Optional[list[str]] = None, akshara: Optional[str] = None,
                     svara: Optional[str] = None) -> list[dict[str, Any]]:
    """The natal points whose piercing is read: janma nakshatra (+ special nakshatras), rasi, name akshara and svara, tithi group, vara."""
    refs: list[dict[str, Any]] = []

    def add(**kw: Any) -> None:
        refs.append(kw)

    if janma_nakshatra:
        j = D.norm_nak(janma_nakshatra)
        add(id="janma_nakshatra", type="nakshatra", label=f"Janma nakshatra {j}", nakshatra=j, cell=D.CELL_OF[("nakshatra", j)])
        if special_scheme:
            sp = special_nakshatras(j, special_scheme)["points"]
            try:
                want = [D.norm_special(x) for x in special_points] if special_points else ["Karma", "Sanghatika", "Samudayika", "Adhana", "Vinashika"]
            except ValueError as exc:
                raise SBCError(str(exc)) from exc
            for pname in want:
                if pname == "Janma":
                    continue
                if pname not in sp:
                    raise SBCError(f"Special point '{pname}' is not in scheme {special_scheme}: {list(sp)}")
                nk = sp[pname]["nakshatra"]
                add(id=f"{pname.lower()}_nakshatra", type="nakshatra", label=f"{pname} nakshatra {nk} ({_ord(sp[pname]['count'])})", nakshatra=nk,
                    cell=D.CELL_OF[("nakshatra", nk)], special=pname)
    for nk in extra_nakshatras or []:
        n = D.norm_nak(nk)
        add(id=f"extra_nakshatra_{n.lower().replace(' ', '_')}", type="nakshatra", label=f"Nakshatra {n}", nakshatra=n, cell=D.CELL_OF[("nakshatra", n)])
    if rasi:
        s = D.norm_sign(rasi)
        add(id="rasi", type="rasi", label=f"Rasi {s}", rasi=s, cell=D.CELL_OF[("rasi", s)])
    for rs in extra_rasis or []:
        s = D.norm_sign(rs)
        add(id=f"extra_rasi_{s.lower()}", type="rasi", label=f"Rasi {s}", rasi=s, cell=D.CELL_OF[("rasi", s)])
    if name or akshara or svara:
        pn = parse_name(name or "a", akshara, svara) if (name or akshara or svara) else None
        assert pn is not None
        res = resolve_letter(pn["akshara"])
        add(id="akshara", type="akshara", label=f"Name akshara {pn['akshara']} ({pn['akshara_roman']})", letter=pn["akshara"], resolution=res, cell=res["cell"])
        vcell = D.CELL_OF[("vowel", pn["svara"])] if ("vowel", pn["svara"]) in D.CELL_OF else None
        if vcell is None:
            raise SBCError(f"svara '{pn['svara']}' has no cell")
        add(id="svara", type="svara", label=f"Name svara {pn['svara']} ({pn['svara_roman']})", vowel=pn["svara"], cell=vcell)
    if tithi is not None:
        if not 1 <= tithi <= 30:
            raise SBCError("tithi must be 1..30")
        g = D.TITHI_GROUPS[(tithi - 1) % 5]
        add(id="tithi", type="tithi", label=f"Tithi {tithi} ({g})", group=g, tithi=tithi, cell=D.CELL_OF[("tithi", g)])
    if vara:
        wd = vara.strip().capitalize()
        if wd not in D.VARA_GROUP:
            raise SBCError(f"vara must be a weekday name, got '{vara}'")
        g = D.VARA_GROUP[wd]
        add(id="vara", type="vara", label=f"Vara {wd} ({g})", weekday=wd, group=g, cell=D.CELL_OF[("tithi", g)])
    if not refs:
        raise SBCError("No references given: provide at least one of janma_nakshatra, rasi, name, tithi, vara (or a natal chart).")
    return refs


def refs_from_natal(natal: Moment, name: Optional[str] = None, use: str = "moon", special_scheme: Optional[str] = "phaladeepika_28",
                    special_points: Optional[list[str]] = None, karma_tithi: bool = False, dhana_tithi: bool = False,
                    akshara: Optional[str] = None, svara: Optional[str] = None, include_lagna: bool = True,
                    houses: Optional[list[int]] = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """References derived from a natal moment: Moon's nakshatra and sign (use='moon'), janma tithi and vara, optional name, karma/dhana tithi."""
    sky = build_sky(natal)
    moon = sky.lon["Moon"]
    sign = D.SIGNS[int(moon // 30)]
    janma = D.nakshatra27(moon)
    refs = build_references(janma, sign, name, sky.tithi, sky.weekday, special_scheme, special_points, akshara=akshara, svara=svara)
    diff = (sky.lon["Moon"] - sky.lon["Sun"]) % 360.0
    info = {"janma_nakshatra": janma, "moon_in_abhijit_span": D.ABHIJIT_START <= moon < D.ABHIJIT_END, "moon_sign": sign, "tithi": sky.tithi, "weekday": sky.weekday,
            "vara_note": sky.vara_note, "moon_longitude": round(moon, 4), "ayanamsa": sky.ayanamsa, "ayanamsa_value": sky.ayanamsa_value, "source": sky.source}
    if karma_tithi or dhana_tithi:
        if karma_tithi:
            kt = int(((diff * 10) % 360.0) // 12.0) + 1
            g = D.TITHI_GROUPS[(kt - 1) % 5]
            refs.append({"id": "karma_tithi", "type": "tithi", "label": f"Karma tithi {kt} ({g})", "group": g, "tithi": kt, "cell": D.CELL_OF[("tithi", g)]})
            info["karma_tithi"] = kt
        if dhana_tithi:
            dt = int(((diff * 2) % 360.0) // 12.0) + 1
            g = D.TITHI_GROUPS[(dt - 1) % 5]
            refs.append({"id": "dhana_tithi", "type": "tithi", "label": f"Dhana tithi {dt} ({g})", "group": g, "tithi": dt, "cell": D.CELL_OF[("tithi", g)]})
            info["dhana_tithi"] = dt
    lagna_sign = int(sky.lagna // 30) if sky.lagna is not None else None
    if lagna_sign is not None:
        info["lagna"] = {"longitude": round(sky.lagna, 4), "sign": D.SIGNS[lagna_sign]}
        if include_lagna:
            refs.append({"id": "lagna_rasi", "type": "rasi", "label": f"Lagna rasi {D.SIGNS[lagna_sign]}", "rasi": D.SIGNS[lagna_sign], "cell": D.CELL_OF[("rasi", D.SIGNS[lagna_sign])]})
    elif include_lagna:
        info["lagna_note"] = "No lagna: give latitude and longitude (or manual_lagna) to include the ascendant sign as a reference."
    if houses:
        if lagna_sign is None:
            raise SBCError("`houses` needs the lagna: give latitude and longitude with the natal moment (or manual_lagna with manual longitudes).")
        for h in houses:
            if not 1 <= int(h) <= 12:
                raise SBCError(f"house must be 1..12, got {h}")
            sg = D.SIGNS[(lagna_sign + int(h) - 1) % 12]
            refs.append({"id": f"house_{int(h)}", "type": "rasi", "label": f"House {int(h)} ({sg})", "rasi": sg, "cell": D.CELL_OF[("rasi", sg)], "house": int(h)})
    if info["moon_in_abhijit_span"]:
        info["abhijit_note"] = "Moon lies in the Abhijit span; the janma star is read as " + janma + " (27-star rule). Abhijit's own cell can be added via extra_nakshatras."
    return refs, info


# ---------------------------------------------------------------------------------------------- piercing of references
def _ref_pierced(ref: dict[str, Any], pc: dict[str, Any]) -> Optional[dict[str, Any]]:
    """If graha-pierce `pc` strikes the reference, return {'directions': [...], 'via': text} else None."""
    cells = pc["cells"]
    t = ref["type"]
    if t in ("nakshatra", "rasi", "tithi", "vara"):
        c = ref["cell"]
        if c in cells:
            return {"directions": cells[c], "via": "line"}
        return None
    if t == "svara":
        v = ref["vowel"]
        for cand, why in ((v, "line"), (D.VOWEL_PARTNER.get(v), "similar vowel")):
            if cand and ("vowel", cand) in D.CELL_OF and D.CELL_OF[("vowel", cand)] in cells:
                return {"directions": cells[D.CELL_OF[("vowel", cand)]], "via": why if why == "line" else f"similar vowel {cand}"}
        corner = pc.get("corner_vowel")
        if corner and (corner == v or corner == D.VOWEL_PARTNER.get(v)):
            return {"directions": ["corner"], "via": f"corner vowel {corner} (graha in the corner's pada zone)"}
        return None
    if t == "akshara":
        letter = ref["letter"]
        for cand, why in ((letter, "line"), (D.LETTER_PARTNER.get(letter), "paired letter")):
            if not cand:
                continue
            try:
                res = resolve_letter(cand)
            except SBCError:
                continue
            if res["cell"] is not None and res["cell"] in cells:
                return {"directions": cells[res["cell"]], "via": "line" if why == "line" else f"paired letter {cand}"}
            if res["via_nakshatra"] and res["via_nakshatra"] == pc["nakshatra"]:
                return {"directions": ["nakshatra"], "via": f"letter belongs to {pc['nakshatra']}" + ("" if why == "line" else f" (paired letter {cand})")}
        return None
    return None


COUNT_TEXT_MALEFIC = {1: "misunderstanding, jealousy, ill feeling", 2: "loss", 3: "illness or serious trouble", 4: "the gravest classical indication (seek the whole chart's support)"}
COUNT_TEXT_ANY = {1: "friction or conflict", 2: "loss of wealth", 3: "defeat or failure", 4: "the gravest classical indication (seek the whole chart's support)"}


def analyze(refs: list[dict[str, Any]], sky: Sky, school: str = "all_three", moon_rule: str = "tithi_band", mercury_rule: str = "with_malefic",
            sides_include_tithi_vara: bool = False, grahas: Optional[list[str]] = None) -> dict[str, Any]:
    states = graha_states(sky, moon_rule, mercury_rule)
    use = grahas or list(D.GRAHAS)
    pcs = {g: pierce(g, sky.lon[g], states[g]["motion"], school, sides_include_tithi_vara) for g in use}
    ref_out = []
    for ref in refs:
        pierced_by = []
        for g in use:
            hit = _ref_pierced(ref, pcs[g])
            if hit:
                st = states[g]
                pierced_by.append({"graha": g, "nakshatra": st["nakshatra"], "nature": st["nature"], "strength": st["strength"], "motion": st["motion"],
                                   "directions": hit["directions"], "via": hit["via"], "classical_effect": D.GRAHA_VEDHA_TEXT[g]})
        fav = sum(p["strength"] for p in pierced_by if p["nature"] == "benefic")
        unf = sum(p["strength"] for p in pierced_by if p["nature"] == "malefic")
        n_mal = sum(1 for p in pierced_by if p["nature"] == "malefic")
        if not pierced_by:
            status = "free"
        elif unf == 0:
            status = "benefic"
        elif fav == 0:
            status = "malefic"
        else:
            status = "mitigated" if fav >= unf else "mixed"
        item = {"id": ref["id"], "type": ref["type"], "label": ref["label"], "cell": list(ref["cell"]) if ref.get("cell") else None, "pierced_by": pierced_by,
                "favourable_weight": fav, "unfavourable_weight": unf, "status": status}
        if pierced_by:
            item["when_pierced_classically"] = D.REF_VEDHA_TEXT[ref["type"] if ref["type"] != "vara" else "tithi"]
            if ref.get("special"):
                item["special_nakshatra_text"] = D.SPECIAL_VEDHA_TEXT.get(ref["special"] if ref["special"] != "Janma" else "Janma")
            if n_mal:
                item["count_reading_malefic"] = COUNT_TEXT_MALEFIC[min(n_mal, 4)]
            if len(pierced_by) >= 1:
                item["count_reading_any"] = COUNT_TEXT_ANY[min(len(pierced_by), 4)]
        ref_out.append(item)
    bad = [r for r in ref_out if r["status"] == "malefic" or (r["status"] == "mixed")]
    good = [r for r in ref_out if r["status"] in ("benefic", "mitigated")]
    pierced_types = sorted({r["type"] for r in ref_out if r["pierced_by"]})
    if not bad and not good:
        tone = "quiet"
    elif bad and not good:
        tone = "unfavourable"
    elif good and not bad:
        tone = "favourable"
    else:
        tone = "mixed"
    max_mal = max((sum(1 for p in r["pierced_by"] if p["nature"] == "malefic") for r in ref_out), default=0)
    if not bad:
        grade = "clear" if tone != "favourable" else "favourable"
    elif len(bad) == 1 and max_mal <= 1:
        grade = "mild_caution"
    elif len(bad) >= 3 or max_mal >= 3:
        grade = "strong_caution"
    else:
        grade = "caution"
    return {
        "school": school, "grahas": {g: {k: v for k, v in states[g].items()} for g in use},
        "references": ref_out,
        "summary": {"tone": tone, "grade": grade, "points_with_unfavourable_vedha": [r["label"] for r in bad], "points_with_favourable_vedha": [r["label"] for r in good],
                    "pierced_point_types": pierced_types, "max_malefics_on_one_point": max_mal,
                    "note": "Grade is a heuristic summary of the classical counts (one pierced point = friction, several together = real caution; a benefic vedha can offset a malefic one). "
                            "The all_three school strikes many cells, so its grades run stricter than classical_single; compare schools before leaning on a grade. It is a timing caution, not a verdict."},
    }, pcs


# ---------------------------------------------------------------------------------------------- transit chart view
def chakra_view(sky: Sky, school: str, moon_rule: str, mercury_rule: str, sides_include_tithi_vara: bool = False) -> dict[str, Any]:
    states = graha_states(sky, moon_rule, mercury_rule)
    pcs = {g: pierce(g, sky.lon[g], states[g]["motion"], school, sides_include_tithi_vara) for g in D.GRAHAS}
    occupy: dict[str, list[str]] = {}
    struck: dict[str, list[str]] = {}
    for g, pc in pcs.items():
        occupy.setdefault(pc["nakshatra"], []).append(g)
        for rc, dirs in pc["cells"].items():
            struck.setdefault(D.GRID_LABELS[rc[0]][rc[1]], []).append(f"{g}({'+'.join(dirs)})")
    rows = []
    for r in range(9):
        row = []
        for c in range(9):
            tok = D.GRID_TOKENS[r][c]
            cell = {"label": D.GRID_LABELS[r][c]}
            if tok[0] == "nakshatra" and tok[1] in occupy:
                cell["occupied_by"] = occupy[tok[1]]
            hits = struck.get(D.GRID_LABELS[r][c])
            if hits:
                cell["struck_by"] = hits
            row.append(cell)
        rows.append(row)
    grahas = []
    for g in D.GRAHAS:
        pc, st = pcs[g], states[g]
        grahas.append({**st, "lines": {d: v for d, v in pc["lines"].items()}, "struck_cells": [D.GRID_LABELS[r][c] + "  <" + "+".join(d) + ">" for (r, c), d in pc["cells"].items()],
                       "corner_vowel_struck": pc["corner_vowel"], "extra_letters_struck": pc["extra_letters"]})
    return {"school": school, "grid": rows, "grahas": grahas, "tithi": sky.tithi, "tithi_group": D.TITHI_GROUPS[(sky.tithi - 1) % 5], "weekday": sky.weekday}


# ---------------------------------------------------------------------------------------------- scanning
def scan(refs: list[dict[str, Any]], start: Moment, hours: float, step_hours: float, school: str, moon_rule: str, mercury_rule: str,
         sides_include_tithi_vara: bool, grahas: Optional[list[str]], only: str = "all") -> dict[str, Any]:
    if not 0.25 <= step_hours <= 48:
        raise SBCError("step_hours must be between 0.25 and 48")
    if not 1 <= hours <= 24 * 366:
        raise SBCError("hours must be between 1 and 8784")
    n = int(hours / step_hours) + 1
    if n > 3000:
        raise SBCError(f"{n} steps requested; the limit is 3000. Raise step_hours or shorten the span.")
    open_: dict[tuple[str, str], dict[str, Any]] = {}
    windows: list[dict[str, Any]] = []
    for k in range(n):
        m = shift(start, k * step_hours) if k else start
        sky = build_sky(m)
        res, _ = analyze(refs, sky, school, moon_rule, mercury_rule, sides_include_tithi_vara, grahas)
        current: dict[tuple[str, str], dict[str, Any]] = {}
        for r in res["references"]:
            for p in r["pierced_by"]:
                if only != "all" and p["nature"] != only:
                    continue
                current[(p["graha"], r["id"])] = {"graha": p["graha"], "reference": r["label"], "nature": p["nature"], "from_nakshatra": p["nakshatra"], "via": p["via"]}
        local = sky.local or sky.utc
        for key in list(open_):
            if key not in current:
                w = open_.pop(key)
                w["ends_before"] = local
                windows.append(w)
        for key, info in current.items():
            if key not in open_:
                open_[key] = {**info, "starts_by": local, "steps": 0}
            open_[key]["steps"] += 1
    last_local = (shift(start, (n - 1) * step_hours) if n > 1 else start)
    last = build_sky(last_local).local
    for w in open_.values():
        w["ends_before"] = f"(still active at {last}, end of scan)"
        windows.append(w)
    windows.sort(key=lambda w: (w["starts_by"], w["graha"]))
    for w in windows:
        w["approx_duration_hours"] = round(w.pop("steps") * step_hours, 2)
    return {"step_hours": step_hours, "samples": n, "resolution_note": f"Boundaries are only known to the {step_hours} h sampling step ('starts_by' = first sample at which the vedha was present).",
            "windows": windows}


def compare_schools(sky: Sky, refs: Optional[list[dict[str, Any]]], moon_rule: str, mercury_rule: str, sides_include_tithi_vara: bool) -> dict[str, Any]:
    states = graha_states(sky, moon_rule, mercury_rule)
    out: dict[str, Any] = {}
    for sc in SCHOOLS:
        per = {}
        for g in D.GRAHAS:
            pc = pierce(g, sky.lon[g], states[g]["motion"], sc, sides_include_tithi_vara)
            per[g] = {"nakshatra": pc["nakshatra"], "motion": states[g]["motion"], "directions": list(pc["directions"]),
                      "cells": sorted(D.GRID_LABELS[r][c] for r, c in pc["cells"])}
        out[sc] = per
    res: dict[str, Any] = {"schools": SCHOOLS, "per_school": out}
    if refs:
        res["references"] = {sc: [{"label": r["label"], "status": r["status"], "pierced_by": [p["graha"] for p in r["pierced_by"]]} for r in analyze(refs, sky, sc, moon_rule, mercury_rule, sides_include_tithi_vara)[0]["references"]] for sc in SCHOOLS}
    return res
