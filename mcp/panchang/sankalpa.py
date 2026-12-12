"""Panchanga sankalpa: the traditional time-and-place formula recited at the start of a puja.

Built from the live panchang at a moment: samvatsara, ayana, ritu, masa, paksha, tithi, vara, nakshatra, yoga, karana.
Words are given in the usual locative forms (IAST without diacritics). The personal part of a sankalpa (name, gotra,
purpose, place) is deliberately not generated; a priest supplies it.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import astro
import data
import elements
import hindu_calendar as hc
from astro import Ephem
from state import Location, PanchangOptions


def _tithi_loc(n: int) -> str:
    if n == 15:
        return "Paurnamasyam"
    if n == 30:
        return "Amavasyayam"
    return data.TITHI_LOCATIVE[(n - 1) % 15]


def sankalpa(E: Ephem, loc: Location, options: PanchangOptions, dt_local: datetime) -> dict[str, Any]:
    jd = astro.dt_to_jd(dt_local)
    d_vedic = astro.vedic_date_of(dt_local, loc, options)
    limbs = elements.moment_limbs(E, jd)
    month = hc.lunar_month_at(E, jd)
    tn = limbs["tithi"]["number"]
    labels = hc.month_labels(month, tn)
    masa = labels["purnimanta"] if options.month_system == "purnimanta" else labels["amanta"]
    years = hc.year_info(month["number0"], dt_local.date())
    ayana = hc.ayana_info(E, jd)["vedic"]
    ritu = hc.ritu_info(E, jd, month["number0"])["vedic"]["name"]
    wd = astro.weekday_index(d_vedic)
    paksha = "Shukla" if tn <= 15 else "Krishna"
    parts = {
        "samvatsara": f"{years['samvatsara_south']} nama samvatsare",
        "ayana": "Uttarayane" if ayana == "Uttarayana" else "Dakshinayane",
        "ritu": f"{ritu} ritau",
        "masa": f"{masa} maase",
        "paksha": f"{paksha} pakshe",
        "tithi": f"{_tithi_loc(tn)} tithau",
        "vara": f"{data.VARA_SANKALPA[wd]} vasare",
        "nakshatra": f"{limbs['nakshatra']['name']} nakshatre",
        "yoga": f"{limbs['yoga']['name']} yoge",
        "karana": f"{limbs['karana']['name']} karane",
    }
    text = ", ".join(parts.values())
    return {
        "datetime": dt_local.isoformat(),
        "place": loc.place_name,
        "panchanga_sankalpa": text,
        "components": parts,
        "month_system_used": options.month_system,
        "notes": ["The samvatsara is the 60-year Prabhavadi name (South/Telugu-Kannada count); North Indian usage may differ.",
                  "Add your own name, gotra, purpose and place in the full sankalpa; consult a priest for the complete text."],
    }
