"""Knowledge base for the Mundane Astrology MCP: techniques, houses, planets, regions, evidence, glossary, sources.

Every entry is written to separate (a) what the tradition says from (b) what is established fact, and the final
`EVIDENCE` entry states plainly that mundane astrology has no demonstrated predictive validity.
`verified` marks sources whose relevant content I checked online while building this server (see progress.md);
other entries are standard secondary knowledge and are labelled `recalled`.
"""

from __future__ import annotations

import re
from typing import Any, Optional

import md_astro as A

# ---------------------------------------------------------------------------------------------
# sources
# ---------------------------------------------------------------------------------------------
SOURCES: list[dict[str, str]] = [
    {"id": "ptolemy", "work": "Claudius Ptolemy, Tetrabiblos (Quadripartite), Book II (chorography: lands and the triplicities; eclipses, comets)",
     "tradition": "Hellenistic/Western", "status": "verified",
     "note": "Book II ch. 3 assigns lands to the four triplicities (Aries-Leo-Sagittarius north-west: Britain, Gaul, Germany, Bastarnia, Italy, Apulia, Sicily, Tyrrhenia, Celtica, Spain; Taurus-Virgo-Capricorn south-east: India, Ariana, Gedrosia, Parthia, Media, Persia, Babylonia, Mesopotamia, Assyria). Public-domain translations: Loeb (1940) at Penelope/Thayer, Ashmand (1822) at Gutenberg."},
    {"id": "lilly", "work": "William Lilly, Christian Astrology (1647); Ramesey, Astrology Restored (1653) with Book IV 'Astrologia Munda' (judging revolutions of the world, eclipses, great conjunctions, comets)",
     "tradition": "English traditional", "status": "verified (table of contents)", "note": "The classic English statement of ingress, eclipse and great-conjunction judgment."},
    {"id": "green", "work": "H. S. Green, Mundane or National Astrology (Foulsham, 1911)", "tradition": "Early modern English", "status": "verified (bibliographic)", "note": ""},
    {"id": "barbault", "work": "Andre Barbault, Les Astres et l'Histoire (Pauvert, 1967); L'Astrologie mondiale (1979)", "tradition": "French modern", "status": "verified (index definition)",
     "note": "Origin of the cyclical index: the sum of the ten pairwise angular distances among Jupiter, Saturn, Uranus, Neptune and Pluto."},
    {"id": "campion", "work": "Nick Campion, The Book of World Horoscopes (1988; later editions) and Astrology and Cosmology in the World's Religions",
     "tradition": "Modern reference", "status": "verified (existence and scope)", "note": "Catalogue of founding charts with documentary evidence and disputes; the standard source for national-chart times."},
    {"id": "greer", "work": "John Michael Greer, The Astrology of Nations (2018)", "tradition": "Modern practical", "status": "verified (existence)", "note": ""},
    {"id": "dykes", "work": "Benjamin Dykes, lectures on historical astrology (Saturn-Jupiter conjunctions, triplicity shifts, Aries ingresses, eclipses)", "tradition": "Medieval/Arabic revival", "status": "verified (description)", "note": ""},
    {"id": "brihat_samhita", "work": "Varahamihira, Brihat Samhita (6th c. CE; Iyer 1884 translation; Bhat ed. 1981/1996)", "tradition": "Jyotisha Samhita skandha", "status": "verified (ch. 14)",
     "note": "Encyclopaedia of natural and mundane astrology; ch. 14 Kurma Vibhaga divides India among nine nakshatra triads; ch. 17 treats planetary war (graha yuddha); ch. 43 Indradhvaja."},
    {"id": "av_parisista", "work": "Atharvaveda-Parisishta 56 (Kurmavibhaga); see M. Maejima and M. Yano (2010)", "tradition": "Vedic supplement", "status": "verified",
     "note": "Earlier form of the nine-triad tortoise scheme later in the Brihat Samhita."},
    {"id": "narada_samhita", "work": "Narada Samhita (quoted for Sasyesha = weekday lord of Karka Sankranti)", "tradition": "Samhita", "status": "verified (quotation seen via Drik Panchang)", "note": ""},
    {"id": "drik", "work": "Drik Panchang, 'Samvat Mantri Mandala'; Astrogle 'Nava Nayaka calculation method'", "tradition": "Modern almanac", "status": "verified (web)",
     "note": "Practical formulas for the nine offices. Web almanacs, not primary texts; they disagree with each other on some years."},
    {"id": "carlson", "work": "S. Carlson, 'A double-blind test of astrology', Nature 318 (1985) 419-425; Ertel (2009) and Vidmar reanalyses", "tradition": "Science", "status": "verified (abstracts)",
     "note": "Tests natal astrology only. Carlson found no matching skill; Ertel and Vidmar argue the analysis was flawed. No comparable controlled test exists for mundane astrology."},
]

# ---------------------------------------------------------------------------------------------
# houses and planets (common modern lists; authors vary)
# ---------------------------------------------------------------------------------------------
MUNDANE_HOUSES = [
    {"house": 1, "rules": "The nation as a whole: its people, general condition, public mood and character"},
    {"house": 2, "rules": "National wealth: revenue, the treasury, banking, currency (stock exchanges are often also assigned here or to the 5th/8th)"},
    {"house": 3, "rules": "Communications: press and media, post, rail and road transport, neighbours, primary education"},
    {"house": 4, "rules": "The land: agriculture, mining, housing, the opposition party or the 'end of the matter'; also the nation's roots"},
    {"house": 5, "rules": "Children and birth rate, schools, entertainment, speculation; sometimes ambassadors and the stock market"},
    {"house": 6, "rules": "Armed forces (rank and file), civil service, labour, public health, food supply"},
    {"house": 7, "rules": "Foreign relations: allies and open enemies, treaties, war; also courts of law in some lists"},
    {"house": 8, "rules": "Death rate, national debt and foreign loans, taxation, the finances of other countries"},
    {"house": 9, "rules": "Religion and the church, the judiciary and law, universities, foreign trade, shipping and long-distance travel"},
    {"house": 10, "rules": "The government and its head, rulers, national reputation and standing"},
    {"house": 11, "rules": "The legislature or parliament, allies and supporters, national hopes"},
    {"house": 12, "rules": "Prisons, hospitals, asylums, secret enemies, espionage and hidden activity"},
]
HOUSES_NOTE = "Lists of this kind come from Lilly through Raphael, Carter and later authors; they differ in detail (e.g. where courts, taxes or the stock market sit). Treat them as conventions."

MUNDANE_PLANETS = {
    "Sun": "The ruler or head of state, the government, national prestige and vitality",
    "Moon": "The people and public opinion, popularity, women, shipping, the mood of the masses; fast-changing",
    "Mercury": "Trade, the press and media, communications, schools, transport and post",
    "Venus": "Finance and the arts, diplomacy and peace, luxury, women's affairs",
    "Mars": "The military and police, war and conflict, fire, accidents, surgery",
    "Jupiter": "Law, justice and religion, growth and prosperity, banking and trade; expansion",
    "Saturn": "Authority, borders and restriction, the aged, agriculture and mining, the established order",
    "Uranus": "Sudden change and revolt, reform, technology, electricity, aviation (discovered 1781, so absent from traditional texts)",
    "Neptune": "Seas, oil and chemicals, ideals and illusions, fraud and mass delusion (discovered 1846)",
    "Pluto": "Concentrated power, transformation, secret services, nuclear and mass-scale forces (discovered 1930)",
    "Rahu/Ketu": "Lunar nodes: eclipse points; in Jyotisha, shadow planets associated with sudden disruption, foreign influence and unrest (Rahu) and detachment (Ketu)",
}

# ---------------------------------------------------------------------------------------------
# techniques
# ---------------------------------------------------------------------------------------------
TECHNIQUES: dict[str, dict[str, Any]] = {
    "overview": {
        "title": "What mundane astrology is",
        "summary": ("The branch of astrology that applies planetary cycles and charts to collective affairs: nations, cities, governments, weather, harvests, prices, wars. "
                    "In the Indian tradition it belongs to the Samhita skandha of Jyotisha (alongside Hora and Ganita); in the Western tradition it is mundane astrology."),
        "points": [
            "Charts used: ingress charts (a season or year), lunation and eclipse charts, great-conjunction charts, founding charts of nations and cities, and transits to those charts.",
            "Slow planets (Jupiter, Saturn, and since their discovery Uranus, Neptune, Pluto) carry most interpretive weight because their cycles match the pace of history.",
            "Historically, early Mesopotamian omen astrology was mostly about kings and states rather than private persons.",
            "Everything computed by this server is astronomy; everything interpretive is tradition. Keep the two apart when reporting results.",
        ],
        "tools": ["mundane_overview", "get_planet_positions", "get_ingress_chart"],
    },
    "ingress_charts": {
        "title": "Ingress charts (Aries and the four quarters)",
        "summary": ("A chart cast for the exact moment the Sun enters Aries, Cancer, Libra or Capricorn (the equinoxes and solstices), for a capital or other place, read for the quarter or year that follows. "
                    "The Aries ingress is the master chart for the year."),
        "points": [
            "Place matters: the Ascendant and houses change with the location, so astrologers cast for the capital (or for each region).",
            "Traditional reading looks at the Ascendant and its ruler (the people), the Midheaven and its ruler (government), the Moon and angular planets, and the preceding lunation and eclipses.",
            "In Jyotisha the corresponding event is the Sankranti (sidereal ingress); the Mesha Sankranti chart is the solar-year chart and also fixes the Mantri of the Nava Nayaka.",
            "The tool uses Placidus houses by default; whole-sign houses (option whole_sign) are the Hellenistic and Jyotisha norm.",
        ],
        "tools": ["get_ingress_chart", "list_solar_ingresses"],
        "sources": ["lilly", "dykes", "drik"],
    },
    "lunations": {
        "title": "Lunations (new and full moons)",
        "summary": "Charts for the new moon (and sometimes full moon) before an ingress and for each month; read for the following month in the tradition of Lilly and later authors.",
        "points": ["A lunation is the same astronomical moment for all places but its chart depends on location.", "Eclipses are lunations near the lunar nodes; the tool flags them."],
        "tools": ["find_lunations", "list_eclipses"],
    },
    "eclipses": {
        "title": "Eclipses",
        "summary": "Eclipses are read as turning points. Tradition judges them by where they are visible, the sign and house they fall in, contacts to national charts, and duration.",
        "points": [
            "Ptolemy (Tetrabiblos II) gives a duration rule: effects of a solar eclipse last as many years as the eclipse lasted in hours; of a lunar eclipse, as many months. The tool reports this from the local contacts when you supply a location.",
            "Eclipses are always read as troubling in Ptolemaic and Lilly-style texts; modern writers treat them more as catalysts.",
            "In Jyotisha the eclipsed nakshatra and its Kurma-Chakra division indicate the region said to suffer; Rahu is the cause of eclipses in Indian tradition (Brihat Samhita treats eclipses at length).",
            "A Saros series repeats about every 6585.32 days (18 years, 11 days, 8 hours); the extra eight hours shifts the visibility track about 120 degrees west. The tool lists the previous and next eclipse of the same series.",
        ],
        "tools": ["list_eclipses", "get_eclipse_chart"],
        "sources": ["ptolemy", "lilly", "brihat_samhita"],
    },
    "great_conjunctions": {
        "title": "Great conjunctions (Jupiter-Saturn) and the triplicity shifts",
        "summary": ("Jupiter and Saturn meet about every 19.86 years. For roughly two centuries the meetings fall in signs of one element, then move to the next element (a 'mutation'); an element-shift is traditionally a major epochal omen."),
        "points": [
            "The conjunction advances about 242 degrees each time, so successive meetings trace a triangle (a trine) of signs.",
            "The shift is not clean: a series can touch the new element, then return to the old one (the tool shows 1981 Libra air, 2000 Taurus earth, 2020 Aquarius air).",
            "Medieval astrology used these cycles to frame dynasties and religions (see Benjamin Dykes' lectures on historical astrology).",
            "Triple conjunctions (three exact passes within about a year because of retrograde motion) occur in some cycles.",
        ],
        "tools": ["get_great_conjunctions", "get_cycle_state"],
        "sources": ["dykes", "lilly"],
    },
    "outer_planet_cycles": {
        "title": "Outer-planet cycles",
        "summary": "Pairs of slow planets conjoin on regular average intervals. Their conjunctions, oppositions and squares mark phases of long cycles.",
        "points": ["The tool computes mean synodic periods from orbital periods and finds the last and next real conjunction for every pair.",
                   "Jupiter-Saturn 19.9 y, Saturn-Pluto 33.4 y, Saturn-Neptune 35.9 y, Saturn-Uranus 45.4 y, Jupiter-Pluto 12.4 y, Jupiter-Neptune 12.8 y, Jupiter-Uranus 13.8 y, Uranus-Pluto 127 y, Uranus-Neptune 171 y, Neptune-Pluto 492 y (means)."],
        "tools": ["get_cycle_state", "find_planet_aspects"],
    },
    "barbault": {
        "title": "Barbault cyclical index",
        "summary": "Andre Barbault's index is the sum of the ten pairwise angular distances (each 0-180 degrees) among Jupiter, Saturn, Uranus, Neptune and Pluto. Its low points (planets clustered) were linked by him to periods of crisis.",
        "points": ["Range 0-1800. The index is purely a description of the sky.", "Barbault's most-cited claims were made retrospectively; a minimum is not a tested predictor of crises."],
        "tools": ["get_barbault_index"],
        "sources": ["barbault"],
    },
    "national_charts": {
        "title": "National and city founding charts",
        "summary": "A nation is given a chart for its founding moment (independence, constitution, treaty, coronation) and read like a natal chart, then compared with transits, progressions and returns.",
        "points": [
            "The founding-moment problem is real: which event, and which minute? Rival charts exist for almost every country; Campion catalogues many.",
            "The curated charts in this server carry a reliability note. USA 'Sibly' (1776), India midnight (1947), China (1949), Israel (1948) are the most used.",
            "Returns are popular: the US Pluto return (2022-2024 in the Sibly chart) and Saturn returns every 29.5 years. The tools compute exact return dates.",
        ],
        "tools": ["list_world_charts", "get_world_chart", "transits_to_chart", "get_planetary_returns"],
        "sources": ["campion", "greer"],
    },
    "regions_ptolemy": {
        "title": "Lands and the triplicities (Ptolemy)",
        "summary": ("Ptolemy (Tetrabiblos II.3) ties regions of the known world to the four triplicities and their rulers. The scheme works at the triplicity (and a few single-sign) level."),
        "points": [
            "Aries-Leo-Sagittarius (north-west, Jupiter with Mars): Britain, Gaul, Germany, Bastarnia, Italy, Apulia, Sicily, Tyrrhenia, Celtica, Spain; Britain, Gaul, Germany and Bastarnia especially with Aries and Mars; Italy, Apulia, Cisalpine Gaul and Sicily with Leo and the Sun.",
            "Taurus-Virgo-Capricorn (south-east, Venus with Saturn): India, Ariana, Gedrosia, Parthia, Media, Persia, Babylonia, Mesopotamia, Assyria; Parthia, Media and Persia especially with Taurus and Venus.",
            "Gemini-Libra-Aquarius is north-east (Saturn with Jupiter) and Cancer-Scorpio-Pisces is south-west (Mars with Venus), according to the same chapter; the country lists for those two I have not entered here.",
            "Later authors (Lilly, Raphael, Manilius and others) give sign-by-sign lists that disagree; modern allocations (e.g. 'USA = Cancer/Gemini') are conventions.",
        ],
        "sources": ["ptolemy"],
    },
    "jyotisha_samhita": {
        "title": "Jyotisha Samhita (Indian mundane astrology)",
        "summary": ("Samhita is the third skandha of Jyotisha beside Hora (horoscopy) and Ganita (mathematics). Varahamihira's Brihat Samhita is the main compendium, citing Garga, Parashara, Narada, Vasishtha and others."),
        "points": ["Topics: the courses of the Sun, Moon, Rahu and planets; planetary war; rain and monsoon; earthquakes; omens; prices of commodities; the Kurma Vibhaga; portents for kings.",
                   "Sidereal zodiac throughout; Varahamihira's text refers to the fixed zodiac beginning at Revati's Aries."],
        "sources": ["brihat_samhita", "narada_samhita"],
        "tools": ["get_nava_nayaka", "get_kurma_chakra", "get_graha_yuddha", "get_sun_nakshatra_entry"],
    },
    "kurma_chakra": {
        "title": "Kurma Chakra (tortoise division)",
        "summary": "India is imagined as a tortoise; the 27 nakshatras from Krittika are given to nine directions, three at a time. Affliction of a triad is said to harm its division.",
        "points": ["Centre: Krittika, Rohini, Mrigashira. East: Ardra, Punarvasu, Pushya. South-east: Ashlesha, Magha, Purva Phalguni. South: Uttara Phalguni, Hasta, Chitra. "
                   "South-west: Swati, Vishakha, Anuradha. West: Jyeshtha, Mula, Purva Ashadha. North-west: Uttara Ashadha, Shravana, Dhanishta. "
                   "North: Shatabhisha, Purva Bhadrapada, Uttara Bhadrapada. North-east: Revati, Ashwini, Bharani.",
                   "The scheme appears in the Atharvaveda-Parisishta (ch. 56) and in the Brihat Samhita ch. 14."],
        "sources": ["brihat_samhita", "av_parisista"],
        "tools": ["get_kurma_chakra"],
    },
    "samvatsara_nava_nayaka": {
        "title": "Samvatsara and the Nava Nayaka (cabinet of the year)",
        "summary": ("The 60-year Jovian cycle names each year; the Panchanga assigns nine offices (Raja, Mantri, Senadhipati and so on) to weekday lords of key moments of the year."),
        "points": ["Raja: weekday of Chaitra Shukla Pratipada (Ugadi) at sunrise. Mantri: weekday of the Sun's Mesha entry. Senadhipati: Simha. Arghadhipati: Mithuna. Meghadhipati: Ardra entry. Sasyadhipati: Karka (Narada Samhita). Rasadhipati: Tula. Dhanyadhipati: Dhanu. Nirasadhipati: Makara.",
                   "Almanacs disagree on details (civil weekday vs sunrise weekday; ayanamsa; Surya Siddhanta vs Drik calculation). The tool shows both weekday conventions.",
                   "Rule of thumb in almanacs: malefics (Sun, Mars, Saturn) holding five or more offices signals a harsh year; this is a tradition, not tested."],
        "sources": ["drik", "narada_samhita"],
        "tools": ["get_samvatsara", "get_ugadi", "get_nava_nayaka"],
    },
    "ardra_pravesh_rain": {
        "title": "Ardra Pravesh and the monsoon",
        "summary": "The Sun's entry into Ardra nakshatra (sidereal 66 deg 40 min, around 22 June) is used in the Indian almanac tradition for the monsoon outlook; its weekday lord is the Meghadhipati.",
        "points": ["The Brihat Samhita has a long rain chapter (signs from the Moon with Rohini, Swati, Ashadha, wind and cloud omens) which I have not summarized in detail.",
                   "No controlled evidence supports weather forecasting by these rules; modern monsoon forecasts are based on atmospheric and ocean models."],
        "tools": ["get_sun_nakshatra_entry"],
    },
    "graha_yuddha": {
        "title": "Graha Yuddha (planetary war)",
        "summary": "A close conjunction (within about one degree of longitude) of two of Mars, Mercury, Jupiter, Venus, Saturn is treated as a 'war'; the winner is judged by rules that differ among authors (often the planet farther north in ecliptic latitude).",
        "points": ["The Brihat Samhita (ch. 17) treats this; later texts add subtypes. The tool gives the war window and the more northern planet, labelled as one rule only."],
        "tools": ["get_graha_yuddha"],
        "sources": ["brihat_samhita"],
    },
    "tropical_vs_sidereal": {
        "title": "Tropical vs sidereal zodiac",
        "summary": "Western mundane astrology uses the tropical zodiac (0 Aries at the March equinox); Jyotisha uses the sidereal zodiac (Lahiri ayanamsa about 24.2 degrees in 2026). Same planets, different sign labels.",
        "points": ["Never mix: an ingress, eclipse sign or conjunction degree is stated in one zodiac. All tools take zodiac and ayanamsa."],
    },
    "workflow": {
        "title": "A careful workflow for a mundane question",
        "summary": "How an assistant should use these tools without over-claiming.",
        "points": [
            "1. Fix the question: which place, which time frame, which tradition (tropical Western or Jyotisha).",
            "2. Pull astronomical facts first (positions, ingress and eclipse dates, aspects, cycle state). State them as facts.",
            "3. Add traditional meaning from the knowledge tools, naming the source tradition for each claim.",
            "4. Prefer ranges and themes over dated predictions; never present a chart as proof of a specific event.",
            "5. Note where authorities disagree (founding charts, weekday conventions, house lists).",
            "6. Close with the limits: no demonstrated predictive validity; do not base financial, health, safety or political decisions on it.",
        ],
    },
}

GLOSSARY = {
    "ingress": "The Sun (or another planet) entering a sign. The four cardinal Sun ingresses are the equinoxes and solstices.",
    "sankranti": "Sidereal solar ingress; Mesha Sankranti is the Sun entering sidereal Aries (about 14 April).",
    "lunation": "A new or full moon.",
    "great conjunction": "A Jupiter-Saturn conjunction (about every 20 years); sometimes any conjunction of the outer planets.",
    "mutation": "The move of the Jupiter-Saturn conjunction series to a different element (triplicity).",
    "saros": "Eclipse cycle of about 18 years 11 days 8 hours (6585.32 days).",
    "synodic period": "Mean time between successive conjunctions of two planets.",
    "samvatsara": "A year of the 60-year Jovian cycle.",
    "ugadi": "Chaitra Shukla Pratipada, first day of the lunisolar new year in the south of India.",
    "nava nayaka": "The nine office-bearers of the year (Raja, Mantri and others), each a planet.",
    "graha yuddha": "Planetary war: close conjunction of two of the five star-planets.",
    "kurma chakra": "Tortoise diagram dividing India among nine nakshatra triads.",
    "tithi": "Lunar day: 12 degrees of Moon-Sun elongation.",
    "ayanamsa": "Offset between tropical and sidereal zodiacs (Lahiri about 24.2 degrees in 2026).",
    "triplicity": "The four elemental groups of three signs (fire, earth, air, water).",
    "reliability (chart)": "How well documented the founding time of a chart is; most national charts are low to medium.",
}

EVIDENCE = {
    "bottom_line": ("There is no scientific evidence that astrological charts predict world events. The scientific community regards astrology as without validity; "
                    "where astrology has made testable predictions, tests have been negative or inconclusive."),
    "points": [
        "The famous controlled test, Carlson (Nature, 1985), tested natal astrology: matching charts to personality profiles. A later reanalysis (Ertel 2009, and Vidmar) disputes parts of Carlson's analysis and finds marginal effects; the results are regarded as insufficient to call astrology empirically verified. None of this is a test of mundane astrology.",
        "Mundane astrology specifically has no pre-registered, controlled evaluation. Claims of success (the Barbault minimum and the 2020 pandemic, Saturn-Pluto and wars, eclipses and crises) are almost entirely retrospective.",
        "Weaknesses that matter: many interpretive choices (zodiac, house system, chart, orbs, which planets) so something always fits; vague outcomes; and small numbers of events versus many possible correlations.",
        "A cycle is also a cheap calendar: over any decade there are eclipses, ingresses and aspects, and the world also always has crises, so coincidence is expected.",
        "What astronomy gives is exact: ingress, eclipse and conjunction times are reliable. What those moments mean is tradition.",
    ],
    "responsible_use": [
        "Use as a cultural, historical and symbolic study, or for fun, not for forecasting.",
        "Do not use chart readings to forecast markets, deaths, disasters or elections, or to justify decisions on health, safety, money or violence.",
        "Do not present a prediction as certain; give themes, alternatives and the evidence caveat.",
    ],
}


# ---------------------------------------------------------------------------------------------
# lookups
# ---------------------------------------------------------------------------------------------
def synodic_table() -> list[dict[str, Any]]:
    import md_events as E
    rows = []
    for a, b in E.PAIRS:
        rows.append({"pair": f"{a}-{b}", "mean_synodic_years": round(E.mean_synodic_years(a, b), 2)})
    return rows


def overview() -> dict[str, Any]:
    return {
        "what": "Mundane astrology MCP: exact astronomical computation (Swiss Ephemeris) plus a sourced knowledge base for Western and Vedic (Jyotisha Samhita) mundane astrology.",
        "ephemeris": A.ephemeris_in_use(),
        "topics": list(TECHNIQUES),
        "mean_synodic_periods": synodic_table(),
        "how_to_use": ["Start with list_topics / get_topic for concepts.", "Use calculation tools for dates and positions; they take zodiac='tropical'|'sidereal'.",
                       "Use search_knowledge for free-text questions.", "Always carry the evidence caveat (get_evidence_and_limits) into any forecast-like answer."],
        "bottom_line": EVIDENCE["bottom_line"],
    }


def list_topics() -> dict[str, Any]:
    return {"topics": [{"id": k, "title": v["title"], "summary": v["summary"][:160] + ("..." if len(v["summary"]) > 160 else "")} for k, v in TECHNIQUES.items()]}


def get_topic(topic: str) -> dict[str, Any]:
    key = topic.strip().lower().replace(" ", "_").replace("-", "_")
    if key in TECHNIQUES:
        t = dict(TECHNIQUES[key])
        t["id"] = key
        t["source_details"] = [s for s in SOURCES if s["id"] in t.get("sources", [])]
        return t
    hits = [k for k, v in TECHNIQUES.items() if key in k or key in v["title"].lower()]
    if hits:
        return get_topic(hits[0])
    raise A.MundaneError(f"Unknown topic '{topic}'. Topics: {', '.join(TECHNIQUES)}")


def get_houses() -> dict[str, Any]:
    return {"houses": MUNDANE_HOUSES, "note": HOUSES_NOTE}


def get_planets() -> dict[str, Any]:
    return {"planets": MUNDANE_PLANETS, "note": "Traditional significations; outer planets are modern additions. Interpretive conventions, not facts."}


def glossary(term: Optional[str] = None) -> dict[str, Any]:
    if term:
        k = term.strip().lower()
        hits = {a: b for a, b in GLOSSARY.items() if k in a}
        if not hits:
            raise A.MundaneError(f"No glossary entry for '{term}'. Terms: {', '.join(GLOSSARY)}")
        return {"terms": hits}
    return {"terms": GLOSSARY}


def sources() -> dict[str, Any]:
    return {"sources": SOURCES, "status_legend": "verified = I checked the relevant content online while building this server; recalled = standard secondary knowledge."}


def evidence() -> dict[str, Any]:
    return EVIDENCE


def search(query: str, limit: int = 8) -> dict[str, Any]:
    words = [w for w in re.split(r"\W+", query.lower()) if len(w) > 2]
    if not words:
        raise A.MundaneError("query too short")
    docs: list[tuple[str, str, str]] = []
    for k, v in TECHNIQUES.items():
        docs.append(("topic", k, f"{v['title']} {v['summary']} {' '.join(v.get('points', []))}"))
    for h in MUNDANE_HOUSES:
        docs.append(("house", str(h["house"]), f"house {h['house']} {h['rules']}"))
    for p, t in MUNDANE_PLANETS.items():
        docs.append(("planet", p, f"{p} {t}"))
    for g, t in GLOSSARY.items():
        docs.append(("glossary", g, f"{g} {t}"))
    for s in SOURCES:
        docs.append(("source", s["id"], f"{s['work']} {s['note']}"))
    docs.append(("evidence", "evidence", " ".join([EVIDENCE["bottom_line"]] + EVIDENCE["points"])))
    scored = []
    for kind, key, text in docs:
        low = text.lower()
        score = sum(low.count(w) for w in words) + (3 if any(w in key.lower() for w in words) else 0)
        if score:
            scored.append((score, kind, key, text))
    scored.sort(reverse=True)
    return {"query": query, "results": [{"kind": k, "id": i, "score": s, "excerpt": t[:300] + ("..." if len(t) > 300 else "")} for s, k, i, t in scored[:limit]]}
