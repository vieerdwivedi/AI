"""Vastu knowledge base: room placement, plot guidance, remedies, glossary, sources and honest limitations.

Room/plot rules are the commonly taught Vastu rules (classical texts plus modern manuals); they do not all agree and are labelled as such.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import vastu_data as D
from vastu_geometry import VastuError, norm_zone

# ideal / acceptable / avoid are zones among the 8 directions plus CENTER.
ROOMS: Dict[str, Dict[str, Any]] = {
    "living_room": {"ideal": ["N", "NE", "E"], "acceptable": ["NW", "W"], "avoid": ["SW", "CENTER"],
                    "notes": "Heavy furniture to the S/W side of the room; keep the NE of the room light and open."},
    "master_bedroom": {"ideal": ["SW"], "acceptable": ["S", "W"], "avoid": ["NE", "SE", "CENTER"],
                       "notes": "Head of the bed to the South (or East); avoid sleeping with the head to the North. SW suits the head of the household."},
    "children_bedroom": {"ideal": ["W", "NW"], "acceptable": ["N", "E"], "avoid": ["SE", "CENTER"],
                         "notes": "NW/W suit growing children (movement, independence); study table facing E or N."},
    "elders_bedroom": {"ideal": ["SW", "S"], "acceptable": ["W"], "avoid": ["NE", "SE"],
                       "notes": "Ground-floor SW/S rooms give stability and ease of access."},
    "guest_bedroom": {"ideal": ["NW"], "acceptable": ["N", "W", "E"], "avoid": ["SW", "NE"],
                      "notes": "NW (Vayu) is the guest/movement corner."},
    "kitchen": {"ideal": ["SE"], "acceptable": ["NW"], "avoid": ["NE", "SW", "CENTER", "N"],
                "notes": "Cook facing East; stove in the SE of the kitchen; water sink in the NE of the kitchen, away from the stove."},
    "dining_room": {"ideal": ["W"], "acceptable": ["E", "N", "NW"], "avoid": ["SW", "CENTER"], "notes": "Preferably adjoining the kitchen."},
    "pooja_room": {"ideal": ["NE"], "acceptable": ["E", "N"], "avoid": ["S", "SW", "SE", "CENTER"],
                   "notes": "Worshipper faces East or North; not under a staircase or sharing a wall with a toilet."},
    "meditation_room": {"ideal": ["NE"], "acceptable": ["E", "N"], "avoid": ["S", "SW", "SE", "CENTER"], "notes": "Same logic as the pooja room."},
    "study_room": {"ideal": ["W", "NE"], "acceptable": ["N", "E", "NW", "S"], "avoid": ["SE", "CENTER"],
                   "notes": "Face East or North while studying; back to a solid wall."},
    "home_office": {"ideal": ["W", "NW"], "acceptable": ["N", "E", "S"], "avoid": ["SE", "CENTER"],
                    "notes": "Owner's seat in the SW of the room facing N or E; avoid sitting under a beam."},
    "toilet": {"ideal": ["NW", "W"], "acceptable": ["S"], "avoid": ["NE", "CENTER", "SW", "SE", "E", "N"],
               "notes": "Seat oriented N-S in older texts; avoid NE and the Brahmasthana above all."},
    "bathroom": {"ideal": ["E"], "acceptable": ["N", "W", "NW"], "avoid": ["NE", "SW", "CENTER", "SE"], "notes": "Bathing room in the East catches morning light."},
    "staircase": {"ideal": ["S", "W", "SW"], "acceptable": ["SE", "NW"], "avoid": ["NE", "CENTER"],
                  "notes": "Clockwise ascent; odd number of steps is a common custom (not a classical rule everywhere)."},
    "store_room": {"ideal": ["SW", "NW", "W"], "acceptable": ["S"], "avoid": ["NE", "CENTER", "SE"], "notes": "Grain/heavy stores in SW or NW."},
    "underground_water_tank_or_bore": {"ideal": ["NE"], "acceptable": ["N", "E"], "avoid": ["S", "SW", "SE", "CENTER", "NW"],
                                       "notes": "Water element belongs to the NE; never in the SW or SE."},
    "overhead_water_tank": {"ideal": ["SW", "W"], "acceptable": ["S", "NW"], "avoid": ["NE", "CENTER"], "notes": "Heavy load to the SW/W."},
    "septic_tank": {"ideal": ["NW"], "acceptable": ["W"], "avoid": ["NE", "E", "N", "SW", "SE", "CENTER"], "notes": "Keep away from the NE and from the boundary of the plot's centre."},
    "safe_or_locker": {"ideal": ["SW", "S"], "acceptable": ["W"], "avoid": ["NE", "SE"],
                       "notes": "Traditional advice: keep valuables in a SW/S room with the locker door opening towards the North (Kubera)."},
    "garage": {"ideal": ["NW", "SE"], "acceptable": ["W", "S"], "avoid": ["NE", "SW"], "notes": "Vehicles are fire/air element: SE or NW."},
    "balcony": {"ideal": ["N", "E", "NE"], "acceptable": ["NW", "W"], "avoid": ["SW", "S"], "notes": "Open, light structures to N/E."},
    "gym": {"ideal": ["W", "NW"], "acceptable": ["S", "SE"], "avoid": ["NE", "CENTER"], "notes": "Active/yang use suits W/NW/S."},
}
ROOM_ALIASES = {"bedroom": "master_bedroom", "master bedroom": "master_bedroom", "kids_room": "children_bedroom", "kids room": "children_bedroom",
                "child_bedroom": "children_bedroom", "puja": "pooja_room", "puja_room": "pooja_room", "pooja": "pooja_room", "mandir": "pooja_room",
                "temple": "pooja_room", "study": "study_room", "office": "home_office", "wc": "toilet", "lavatory": "toilet", "stairs": "staircase",
                "stair": "staircase", "borewell": "underground_water_tank_or_bore", "bore": "underground_water_tank_or_bore", "well": "underground_water_tank_or_bore",
                "sump": "underground_water_tank_or_bore", "water_tank": "overhead_water_tank", "tank": "overhead_water_tank", "septic": "septic_tank",
                "locker": "safe_or_locker", "safe": "safe_or_locker", "living": "living_room", "hall": "living_room", "drawing_room": "living_room",
                "dining": "dining_room", "guest_room": "guest_bedroom", "store": "store_room", "storeroom": "store_room", "bath": "bathroom",
                "elder_bedroom": "elders_bedroom", "parents_bedroom": "elders_bedroom"}


def norm_room(r: str) -> str:
    k = str(r).strip().lower().replace("-", "_").replace(" ", "_")
    k = ROOM_ALIASES.get(k, ROOM_ALIASES.get(k.replace("_", " "), k))
    if k not in ROOMS:
        raise VastuError(f"Unknown room '{r}'. Known: {sorted(ROOMS)}")
    return k


def room_guide(room: Optional[str] = None) -> Dict[str, Any]:
    if room is None:
        return {"rooms": {k: {"ideal": v["ideal"], "acceptable": v["acceptable"], "avoid": v["avoid"]} for k, v in ROOMS.items()},
                "basis": "Commonly taught Vastu rules (classical texts plus modern manuals); schools differ on several rooms.",
                "personal_tailoring": "Use recommend_rooms_for_person to rank the permitted zones for a specific birth chart."}
    k = norm_room(room)
    return {"room": k, **ROOMS[k], "zones_detail": {z: (D.DIKPALA[z]["deity"] + " / " + D.DIKPALA[z]["element"]) for z in ROOMS[k]["ideal"] + ROOMS[k]["acceptable"] if z in D.DIKPALA},
            "basis": "Commonly taught Vastu rules; classical texts do not all agree."}


def rate_room_in_zone(room: str, zone: str) -> Dict[str, Any]:
    """Rate a room placed in a zone (8 directions, CENTER, or 16-zone intermediates judged via their two neighbours)."""
    k = norm_room(room)
    z = norm_zone(zone)
    rules = ROOMS[k]

    def rate(x: str) -> str:
        return "ideal" if x in rules["ideal"] else "acceptable" if x in rules["acceptable"] else "avoid" if x in rules["avoid"] else "neutral"

    if z in D.ZONE_NEIGHBOURS:
        a, b = D.ZONE_NEIGHBOURS[z]
        ra, rb = rate(a), rate(b)
        order = ["avoid", "neutral", "acceptable", "ideal"]
        if "avoid" in (ra, rb):
            r = "borderline" if ra != rb else "avoid"
        else:
            r = order[min(order.index(ra), order.index(rb))]
            if ra == "ideal" and rb == "ideal":
                r = "ideal"
        detail = f"intermediate zone judged between {a} ({ra}) and {b} ({rb})"
    else:
        r = rate(z)
        detail = f"{z}: {r}"
    score = {"ideal": 3, "acceptable": 1, "neutral": 0, "borderline": -1, "avoid": -3}[r]
    return {"room": k, "zone": z, "rating": r, "score": score, "detail": detail}


def check_layout(rooms: Dict[str, str]) -> Dict[str, Any]:
    rows = []
    for room, zone in rooms.items():
        r = rate_room_in_zone(room, zone)
        rows.append(r)
    bad = [r for r in rows if r["rating"] in ("avoid", "borderline")]
    total = sum(r["score"] for r in rows)
    mx = 3 * len(rows) or 1
    return {"rooms_checked": len(rows), "results": rows, "layout_score": f"{total}/{mx}",
            "percent": round(100 * max(0, total) / mx, 1), "problem_rooms": [f"{r['room']} in {r['zone']} ({r['rating']})" for r in bad],
            "next_step": "Use get_remedies for each problem room; structural correction beats symbolic remedies."}


# --------------------------------------------------------------------------------------------------------------------
# plot guidance
# --------------------------------------------------------------------------------------------------------------------
PLOT_RULES = {
    "shape": {
        "square": ("excellent", "Square plots are the classical ideal."),
        "rectangle": ("good", "Good when the length:breadth ratio is no more than 1:2."),
        "long_rectangle": ("caution", "Ratios beyond 1:2 are avoided (energy imbalance, hard to place zones)."),
        "circular": ("avoid", "Round plots are discouraged for residences in most texts."),
        "triangular": ("avoid", "Triangular plots are avoided for houses."),
        "l_shaped": ("caution", "Treat as a rectangle with a cut/extension: fix by squaring the plot off."),
        "irregular": ("caution", "Square off the building footprint; leave the odd corners as open land."),
        "trapezoid": ("caution", "Avoid if the narrow side is at the back (SW) and wide side at the front is opposite; wide North/East sides are better."),
    },
    "slope": {
        "N": ("good", "Land sloping down to the North (water/wealth direction)."), "E": ("good", "Land sloping down to the East (morning sun)."),
        "NE": ("excellent", "NE lower than the rest is the classically favoured slope."),
        "S": ("avoid", "South lower than North is avoided."), "W": ("caution", "West lower than East is discouraged."),
        "SW": ("avoid", "SW lower than the rest is strongly avoided."), "SE": ("caution", "SE lower: fire corner depression, avoid."),
        "NW": ("caution", "NW lower: avoid if heavy rain pooling; modest tolerance."), "center_high": ("caution", "High centre (Kurma-prishtha) is mixed; for residences prefer level or NE-low."),
        "flat": ("good", "Level land with a very slight fall to the NE is ideal."),
    },
    "extension": {
        "N": ("good", "North extension supports opportunity and wealth."), "E": ("good", "East extension supports vitality and standing."),
        "NE": ("good", "NE extension is considered favourable (keep it open/light)."),
        "SE": ("avoid", "SE extension is associated with fire-related and conflict issues."), "S": ("caution", "South extension: weigh with the road and slope."),
        "SW": ("avoid", "SW extension is avoided."), "W": ("caution", "West extension is moderate."),
        "NW": ("caution", "NW extension is associated with restlessness; moderate."),
    },
    "cut": {
        "NE": ("avoid", "A cut/missing corner in the NE is the most discouraged defect."), "SW": ("avoid", "A SW cut weakens the stable anchor of the plot."),
        "SE": ("caution", "A SE cut is discouraged."), "NW": ("caution", "A NW cut is mildly discouraged."),
        "N": ("caution", "A North cut reduces the wealth zone."), "E": ("caution", "An East cut reduces the vitality zone."),
        "S": ("neutral", "A South cut is of lesser concern."), "W": ("neutral", "A West cut is of lesser concern."),
    },
    "road": {
        "N": ("good", "Road on the North side is favourable."), "E": ("good", "Road on the East side is favourable."),
        "NE": ("good", "Roads touching the NE are traditionally favourable."), "W": ("neutral", "West road is workable."),
        "S": ("caution", "South road: acceptable with a correct entrance pada."), "SW": ("avoid", "A road ending at the SW corner is discouraged."),
        "SE": ("caution", "A road ending at the SE corner is discouraged."), "NW": ("neutral", "NW road is workable."),
    },
}


def plot_guidance(shape: Optional[str] = None, length: Optional[float] = None, breadth: Optional[float] = None, slope: Optional[str] = None,
                  extension: Optional[str] = None, cut: Optional[str] = None, road_side: Optional[str] = None) -> Dict[str, Any]:
    out: Dict[str, Any] = {"findings": [], "basis": "Commonly taught Vastu plot rules (Brihat Samhita, Mayamata and modern manuals); schools differ."}
    if length and breadth:
        a, b = max(length, breadth), min(length, breadth)
        ratio = a / b
        s = "square" if ratio < 1.15 else "rectangle" if ratio <= 2.0 else "long_rectangle"
        out["length_breadth_ratio"] = round(ratio, 2)
        shape = shape or s
        if shape in ("square", "rectangle", "long_rectangle") and shape != s:
            out["findings"].append({"item": "shape", "value": f"{shape} (declared) vs {s} (from dimensions)", "rating": "note",
                                    "comment": "Declared shape differs from the dimension ratio; using the declared shape."})
    for key, val in (("shape", shape), ("slope", slope), ("extension", extension), ("cut", cut), ("road", road_side)):
        if val is None:
            continue
        v = str(val).strip()
        if key == "shape":
            v = v.lower().replace("-", "_").replace(" ", "_")
        elif v.lower().replace("-", "_").replace(" ", "_") in ("center_high", "flat"):
            v = v.lower().replace("-", "_").replace(" ", "_")
        else:
            v = norm_zone(v)  # accepts N/NE/..., 'north-east', 'ishanya'
        table = PLOT_RULES[key]
        if v not in table:
            raise VastuError(f"Unknown {key} '{val}'. Options: {sorted(table)}")
        rating, comment = table[v]
        out["findings"].append({"item": key, "value": v, "rating": rating, "comment": comment})
    bad = [f for f in out["findings"] if f["rating"] in ("avoid", "caution")]
    out["summary"] = ("No notable plot defects flagged." if not bad else f"{len(bad)} point(s) to review: " + "; ".join(f"{f['item']} {f['value']} ({f['rating']})" for f in bad))
    return out


# --------------------------------------------------------------------------------------------------------------------
# remedies
# --------------------------------------------------------------------------------------------------------------------
REMEDIES: Dict[str, Dict[str, Any]] = {
    "kitchen_in_ne": {"title": "Kitchen in the North-East", "structural": ["Relocate the cooking point to the SE (or NW) corner of the kitchen if the room cannot move.", "Keep the NE corner of the kitchen for water/sink and storage of drinking water, not the stove."],
                      "symbolic": ["Place a small water vessel in the NE corner; keep the zone clean and light-coloured."]},
    "toilet_in_ne": {"title": "Toilet in the North-East", "structural": ["Best fix is relocation; otherwise seal the connection and keep the toilet door closed and well ventilated.", "Avoid adjoining the pooja room wall."],
                     "symbolic": ["Keep the NE of the house elsewhere open, bright and uncluttered."]},
    "bedroom_in_ne": {"title": "Bedroom in the North-East", "structural": ["Use the room as a study/prayer/living space and shift sleeping to the SW/S/W.", "If unavoidable, sleep with the head to the South or East."],
                      "symbolic": ["Use light colours; avoid heavy storage in the room's NE."]},
    "bedroom_in_se": {"title": "Bedroom in the South-East", "structural": ["Prefer SW/S/W; if unavoidable, keep electrical gadgets away from the bed, head to the South."],
                      "symbolic": ["Soft pastel colours to cool the fire corner; avoid red/orange walls."]},
    "main_door_in_inauspicious_pada": {"title": "Entrance on an inauspicious pada", "structural": ["Shift the door within its side to the nearest auspicious pada (use check_entrance).", "If the door cannot move, add a porch/vestibule whose outer door sits on an auspicious pada."],
                                       "symbolic": ["Traditional thresholds: a threshold step, toran and a lamp near the door; these do not change the pada."]},
    "entrance_in_south": {"title": "South-facing entrance", "structural": ["Use only S4 Grihakshata (the one auspicious pada on the South side) for the door.", "Keep the area outside the door clear; a threshold step and a porch help."],
                          "symbolic": ["Traditional: a Ganesha image above the door; a lamp at dusk."]},
    "entrance_in_sw": {"title": "South-West entrance", "structural": ["Move the entrance to the nearest auspicious pada on the West or North side if layout permits.", "Build a closed vestibule to buffer the SW."],
                       "symbolic": ["Heavy, solid door; keep SW rooms occupied by the head of the household."]},
    "ne_cut": {"title": "North-East cut or missing corner", "structural": ["Square the plot by acquiring the missing part, or build the compound wall to include it.", "Keep the NE of the built area open, with no heavy structure."],
               "symbolic": ["Water feature or prayer corner at the NE of the open land."]},
    "sw_cut": {"title": "South-West cut", "structural": ["Square the footprint by extending the SW wall; keep the SW room solid and heavy."], "symbolic": ["Heavy planters or a boulder at the SW of the open plot."]},
    "brahmasthan_blocked": {"title": "Centre (Brahmasthana) blocked or heavy", "structural": ["Open the centre as a courtyard/atrium or light well where possible.", "Remove toilets, kitchens, staircases and heavy pillars from the centre in renovations."],
                            "symbolic": ["Keep the centre uncluttered; a skylight or a plain floor motif."]},
    "staircase_in_ne": {"title": "Staircase in the North-East", "structural": ["Relocate to S/W/SW in a renovation; otherwise keep the space under and around it open and light."], "symbolic": ["Light colours, good lighting, no storage underneath."]},
    "water_in_sw": {"title": "Water source (bore/sump) in the South-West or South-East", "structural": ["Relocate the underground water source to the NE/N/E."], "symbolic": ["None substitute for relocation; keep the zone dry and clean."]},
    "pooja_in_bad_zone": {"title": "Pooja room in S/SW/SE", "structural": ["Shift to NE/E/N if possible; otherwise face East or North while praying."], "symbolic": ["Keep the space clean; no toilet wall behind the altar."]},
    "sleeping_head_north": {"title": "Head to the North while sleeping", "structural": ["Rotate the bed so the head points South (or East)."], "symbolic": ["None needed after rotation."]},
    "kitchen_in_sw": {"title": "Kitchen in the South-West", "structural": ["Prefer SE; if fixed, place the stove in the SE of the kitchen and cook facing East."], "symbolic": ["Yellow/earth tones in the SW; avoid red there."]},
    "toilet_in_centre": {"title": "Toilet in the centre", "structural": ["Relocation is the only real fix; seal and ventilate if impossible."], "symbolic": ["Keep the area light and ventilated."]},
}
REMEDY_ALIASES = {"kitchen_ne": "kitchen_in_ne", "toilet_ne": "toilet_in_ne", "bedroom_ne": "bedroom_in_ne", "bedroom_se": "bedroom_in_se", "door": "main_door_in_inauspicious_pada",
                  "south_entrance": "entrance_in_south", "sw_entrance": "entrance_in_sw", "ne_missing": "ne_cut", "sw_missing": "sw_cut", "centre": "brahmasthan_blocked",
                  "center": "brahmasthan_blocked", "stairs_ne": "staircase_in_ne", "borewell_sw": "water_in_sw", "puja_south": "pooja_in_bad_zone", "head_north": "sleeping_head_north"}
ROOM_ZONE_TO_REMEDY = {("kitchen", "NE"): "kitchen_in_ne", ("kitchen", "SW"): "kitchen_in_sw", ("toilet", "NE"): "toilet_in_ne", ("toilet", "CENTER"): "toilet_in_centre",
                       ("master_bedroom", "NE"): "bedroom_in_ne", ("master_bedroom", "SE"): "bedroom_in_se", ("staircase", "NE"): "staircase_in_ne",
                       ("pooja_room", "S"): "pooja_in_bad_zone", ("pooja_room", "SW"): "pooja_in_bad_zone", ("pooja_room", "SE"): "pooja_in_bad_zone",
                       ("underground_water_tank_or_bore", "SW"): "water_in_sw", ("underground_water_tank_or_bore", "SE"): "water_in_sw"}

PLANET_ZONE_CARE = {
    "Sun": "East zone: keep it open, bright and free of heavy blocks; morning light should reach the house.",
    "Moon": "North-West zone: keep clean; avoid leaks, damp and clutter; good place for guests, storage of outgoing goods.",
    "Mars": "South zone: keep solid and orderly; avoid open water or toilets here; fire hazards need care.",
    "Mercury": "North zone: keep open, tidy and well lit; avoid toilets and clutter; suits the entrance/living space.",
    "Jupiter": "North-East zone: keep light, clean and quiet; water source and prayer space; avoid toilets, kitchens and heavy storage.",
    "Venus": "South-East zone: kitchen/fire corner; keep it clean and well ventilated; avoid water bodies or bedrooms here.",
    "Saturn": "West zone: orderly, structured; suits study/dining/overhead tank; avoid neglect, rust and broken items.",
    "Rahu": "South-West zone: heavy and anchored; avoid entrances or voids here; keep the master/head-of-household room solid.",
    "Ketu": "Shares the Rahu axis (SW) in most schools; keep the zone solid, quiet and uncluttered.",
}


def get_remedies(defect: Optional[str] = None, room: Optional[str] = None, zone: Optional[str] = None) -> Dict[str, Any]:
    if defect is None and room and zone:
        r = norm_room(room)
        z = norm_zone(zone)
        defect = ROOM_ZONE_TO_REMEDY.get((r, z))
        if defect is None:
            return {"room": r, "zone": z, "found": False, "message": f"No stored remedy for {r} in {z}. Use room_guide to find an ideal zone for {r}.",
                    "general": "Prefer structural correction (relocate or re-orient) over symbolic items."}
    if defect is None:
        return {"available": sorted(REMEDIES), "aliases": sorted(REMEDY_ALIASES),
                "principle": "Structural correction first; symbolic/traditional items are secondary and have no building-science effect."}
    k = str(defect).strip().lower().replace(" ", "_").replace("-", "_")
    k = REMEDY_ALIASES.get(k, k)
    if k not in REMEDIES:
        raise VastuError(f"Unknown defect '{defect}'. Available: {sorted(REMEDIES)}")
    return {"defect": k, **REMEDIES[k], "principle": "Structural correction first; symbolic/traditional items are secondary and have no building-science effect."}


GLOSSARY = {
    "Vastu Purusha Mandala": "The sacred grid (usually 9x9 = 81 padas or 8x8 = 64) laid over a plot, with 45 devatas in the 81-pada plan (32 outer, 13 inner).",
    "Pada": "One square of the mandala; the 32 outer padas are used to judge where the main door sits.",
    "Brahmasthana": "The central open space of the plan, presided over by Brahma.",
    "Dikpala": "Guardian deity of a direction (Indra E, Agni SE, Yama S, Nirriti SW, Varuna W, Vayu NW, Kubera N, Ishana NE).",
    "Ayadi": "Group of six dimension formulae (Aya, Vyaya, Yoni, Rksha, Vara, Tithi) applied to length, breadth and height.",
    "Hasta": "Traditional cubit, about 18 inches (45.72 cm) in common use; regional values vary (e.g. 21-24 angula).",
    "Lagna": "The ascendant sign at the moment of birth; the first house of the chart.",
    "Chaturtha bhava": "Fourth house of the chart: home, property, mother, inner security.",
    "Bhumi karaka": "Mars, the natural significator of land.",
    "Tara Bala": "Strength of a day's nakshatra counted from the birth nakshatra, in nine taras (2,4,6,8,9 favourable; 3,5,7 unfavourable).",
    "Chandra Bala": "Strength of the transit Moon by house from the natal Moon (1,3,6,7,10,11 favourable).",
    "Griha Pravesha": "House-entering ceremony.", "Bhumi Pujan": "Ground-breaking worship before digging.", "Shilanyasa": "Laying of the foundation stone.",
    "Rahu Kala": "A daily inauspicious eighth of the daylight avoided for starts.", "Vishti (Bhadra)": "A karana avoided for auspicious starts.",
    "Kharmas": "Period when the Sun is in Sagittarius or Pisces, avoided for auspicious starts in North India.",
    "Chaturmasya": "The four months from about Devshayani Ekadashi, traditionally set aside for auspicious beginnings.",
    "Digbala": "Directional strength of a planet by house (Jupiter/Mercury in 1st, Sun/Mars in 10th, Saturn in 7th, Moon/Venus in 4th).",
}

SOURCES = [
    {"topic": "Door effects by pada", "source": "Brihat Samhita ch.53 (verses 71-75), effects table via Bhat's commentary-based allocation", "tier": "classical",
     "url": "https://vastu-expert.vercel.app/entity/rul-dvara-phala-by-pada"},
    {"topic": "Ayadi formulae", "source": "Samarangana Sutradhara / Mayamata tradition; tabulations at wisdomlib (Ayadishadvarga), boloji and architectureideas.info", "tier": "classical + secondary",
     "url": "https://de.wisdomlib.org/definition/ayadishadvarga"},
    {"topic": "Vastu Purusha Mandala, 45 devatas, 32 outer / 13 inner", "source": "Wikipedia 'Vastu shastra'; ISVS paper (Malini); NoBroker/J.K. Cement explainers", "tier": "secondary",
     "url": "https://research.ucreative.ac.uk/6316/1/ISVS%203-1%202%20Malini.pdf"},
    {"topic": "Sign directions, digbala, dignity", "source": "Brihat Parashara Hora Shastra (sign directions, digbala, exaltation/own signs)", "tier": "classical", "url": None},
    {"topic": "Dikpala-planet pairing", "source": "Jataka Parijata/BPHS tradition as summarised by housing.com and Kaarwan", "tier": "classical + secondary", "url": "https://housing.com/news/vastu-shastra-tips-main-door/amp/"},
    {"topic": "Griha pravesha months, nakshatras, tithis", "source": "Narada (via hindu-blog); Muhurta Chintamani summaries at astromedha.in and vedicbirth.com", "tier": "classical + secondary",
     "url": "https://astromedha.in/insights/vedic/griha-pravesh-muhurat-2026"},
    {"topic": "Months for starting construction", "source": "Housing.com, TimesBull, NoBroker (sources disagree; tiered as 'disputed')", "tier": "secondary, conflicting", "url": "https://housing.com/news/vastu-muhurat-for-bhumi-pujan-and-house-construction/amp/"},
    {"topic": "16-zone refinement and modern zone uses", "source": "MahaVastu-style schools and 99pandit/Kaarwan guides; the 16-zone/pada mapping here is derived (2 outer padas per zone)", "tier": "modern school", "url": "https://kaarwan.com/blog/architecture/16-directions-vastu-shastra-architecture?id=505"},
    {"topic": "Rahu-mukha (foundation digging corner)", "source": "Traditional Rahu/Shesha chakra as transmitted by scribd/astromedha pages; sources conflict", "tier": "traditional, low confidence", "url": "https://astromedha.in/insights/vedic/bhoomi-pujan-muhurat"},
]

LIMITATIONS = [
    "Vastu Shastra and its Jyotish links are traditional belief systems. There is no controlled empirical evidence that room direction or Ayadi numbers change health, wealth or relationships.",
    "Ayadi is numerology on dimensions (one commentary describes it as having no building-science basis); use it as a cultural/traditional check, not an engineering one.",
    "Schools disagree on many points (months for foundation, Rahu-mukha, entrance padas like Vitatha/Sugriva, element of the West zone, room zones); the tools mark disputed items instead of hiding them.",
    "Chart-to-direction scoring is a transparent synthesis of classical correspondences (sign directions, dikpala, digbala, dignity). It is NOT a single classical algorithm and gives no predictions.",
    "Never replace structural safety, local building codes, engineering or legal advice with Vastu; do not make costly demolition decisions from this output alone.",
    "Accurate birth time matters: the lagna and 4th house change every ~2 hours. With only a name (vastu_by_name) results are low-confidence.",
    "Vastu and Jyotish traditions were formulated for the Indian subcontinent (northern hemisphere, Lahiri sidereal). Applying them elsewhere, especially south of the equator, is debated; the tools do not mirror directions.",
]


def explain_topic(topic: str) -> Dict[str, Any]:
    t = topic.strip().lower()
    for k, v in GLOSSARY.items():
        if t == k.lower() or t in k.lower():
            return {"term": k, "meaning": v}
    raise VastuError(f"Unknown term '{topic}'. Known: {sorted(GLOSSARY)}")
