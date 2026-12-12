"""Knowledge base for the Dosha MCP: evidence tiers, sources, topics, glossary, conventions, per-dosha explainers.

All text is paraphrased from the sources listed in SOURCES. Verse attributions given by secondary sources (e.g. 'Jataka Parijata', 'Muhurta Chintamani')
were NOT checked against the primary texts in this build and are labelled accordingly.
"""

from __future__ import annotations

import re
from typing import Any, Optional

from dosha_core import DoshaError

TIERS = {
    "classical": "Rule appears in a named primary text (e.g. BPHS) that the authors could trace. Verse numbers may still be unchecked.",
    "tradition": "Widely cited rule attributed to classical authority but reached only through secondary sources; the attribution is unverified.",
    "popular": "Modern or regional practice with no known primary-text support. Common in apps and websites.",
    "computational": "Derived arithmetic (positions, arcs, aspects). Correct or not independent of any school.",
}

SOURCES = [
    {"id": "bphs_santhanam", "title": "Brihat Parashara Hora Shastra, English translation (R. Santhanam), archive.org copy", "kind": "primary translation",
     "used_for": "Kemadruma definition (Sun excluded) and its cancellation wording as quoted by secondary pages; not read in full in this build"},
    {"id": "oj_kuja", "title": "OnlineJyotish: Kuja (Mangal) Dosha Analysis and Classical Cancellation Rules (updated 2026)", "kind": "secondary",
     "url": "https://www.onlinejyotish.com/articles/marriage-matching/english/kuja-dosha-nivarana.php",
     "used_for": "Mangal definition verse and cancellation list. Its text attributions are mutually inconsistent in places (e.g. which signs the Muhurta Chintamani rule names), so all are 'tradition'."},
    {"id": "kuja_compilation", "title": "Kuja Dosha mitigations compilation (Scribd, several copies)", "kind": "secondary", "url": "https://www.scribd.com/document/383664645/KujaDoshaMitigations-rtf",
     "used_for": "House-by-house sign exemptions; Jupiter/Mercury verse. Text partly illegible in the retrieved snippets."},
    {"id": "ishvaram_mangal", "title": "Ishvaram: Mangal Dosha in marriage", "kind": "secondary", "url": "https://ishvaram.com/mangal-dosha-calculator/marriage/",
     "used_for": "North Indian 5-house vs South Indian 6-house count."},
    {"id": "vedicbirth_ks", "title": "VedicBirth / JagannathHora / BarbaraPijan / DekhoPanchang Kala Sarpa guides", "kind": "secondary",
     "url": "https://www.barbarapijan.com/bpa/Graha/Rahu/Kala_Sarpa_Yoga.htm", "used_for": "Kala Sarpa absent from BPHS and other classics; twelve names; partial form."},
    {"id": "ksy_critique", "title": "Search of the classics for Kal Sarpa Yoga (Google Sites essay)", "kind": "secondary", "url": "https://sites.google.com/view/thebodymindwellness/blogs/astrology/ksp",
     "used_for": "Lists many classics in which no Kala Sarpa yoga is found; notes the Brihat Jataka 'Sarpa yoga' is a different, nabhasa yoga."},
    {"id": "kemadruma_pages", "title": "aaps.space / JagannathHora / Satyori / VedicBirth Kemadruma guides", "kind": "secondary", "url": "https://aaps.space/docs/yogas/kemadruma-yog/",
     "used_for": "BPHS quotation of the definition; cancellation lists; Sun/nodes exclusion."},
    {"id": "gandanta_docs", "title": "Gandanta and Gandmool compilations (Scribd) and DrikPanchang Gandamool page", "kind": "secondary", "url": "https://www.drikpanchang.com/panchang/gandamool-dates-timings.html",
     "used_for": "Six Gandmool nakshatras; Gandanta junctions; ghatika widths; per-pada results (two variants); Pt. Rath variants."},
    {"id": "nadi_oj", "title": "OnlineJyotish Nadi/Bhakoota articles", "kind": "secondary", "url": "https://www.onlinejyotish.com/articles/marriage-matching/english/nadi-kootam.php",
     "used_for": "Pointer only: Ashtakoota is in the Matching MCP."},
]

GLOSSARY = {
    "dosha": "Fault, affliction or imbalance. In Jyotish: a chart configuration regarded as difficult. In Ayurveda: vata/pitta/kapha, a different system.",
    "bhanga": "Cancellation or reduction of a dosha or yoga (dosha-bhanga, kemadruma-bhanga).",
    "parihara": "Exception or remedy. In matching texts it usually means a rule under which a dosha is not applied.",
    "manglik": "Person whose chart shows Mangal (Kuja) dosha.",
    "kuja": "Mars. Kuja dosha = Mangal dosha = Bhauma dosha.",
    "dosha samya": "Balancing of two comparable doshas in the charts of both partners.",
    "kendra": "Houses 1, 4, 7, 10 from a reference point.",
    "dusthana": "Houses 6, 8, 12.",
    "gandanta": "'Knot of the end': the junction where a water sign ends and a fire sign begins (three junctions).",
    "gandmool": "The six junction nakshatras: Ashwini, Ashlesha, Magha, Jyeshtha, Moola, Revati. Also called Mool or Ganda Mool.",
    "ghatika": "1/60 of a day; as an arc 1/60 of a nakshatra = 13deg20'/60 = 13.33'.",
    "sade sati": "'Seven and a half': Saturn in the 12th, 1st and 2nd signs from the natal Moon.",
    "dhaiya": "'Two and a half': Saturn in the 4th (Kantaka) or 8th (Ashtama) from the natal Moon.",
    "kala sarpa": "All seven planets on one side of the Rahu-Ketu axis (modern construct).",
    "grahan": "Eclipse; Grahan dosha = Sun or Moon with a node.",
    "pitra dosha": "Ancestral affliction. No single classical definition; indicators vary.",
    "udit / anudit": "Names used by some authors for the two directions of Kala Sarpa; usage is inconsistent, so this server reports only the geometry.",
}

CONVENTIONS = {
    "mangal_houses": {"five": "1,4,7,8,12 (North Indian)", "six": "adds the 2nd (South Indian); default"},
    "mangal_references": "lagna (primary), Moon and Venus (secondary in most schools)",
    "kala_sarpa_method": {"degree": "exact arc Rahu->Ketu (default)", "sign": "whole-sign hemming; planets sharing a node sign are ambiguous"},
    "conjunction_method": {"sign": "same sign (default)", "orb": "within orb_deg degrees, across sign boundaries"},
    "kemadruma": {"count_nodes": "False by default (BPHS tradition)", "sun_counts": "False by default (BPHS excludes the Sun)"},
    "gandanta_width": {"wide": "last/first 3deg20' (one pada)", "narrow": "last 5 / first 3 ghatikas", "nakshatra": "2 + 2 ghatikas"},
    "ayanamsa": "LAHIRI default; also RAMAN, KP, FAGAN_BRADLEY, YUKTESHWAR, TRUE_CITRA, LAHIRI_1940. Near a sign or nakshatra edge a different ayanamsa can change a result.",
    "node": "mean (default) or true Rahu/Ketu",
    "aspects": "Parashari graha drishti by sign: all planets 7th; Mars 4,8; Jupiter 5,9; Saturn 3,10; nodes none.",
}

TOPICS: list[dict[str, Any]] = [
    {"id": "what_is_dosha", "category": "foundations", "title": "What 'dosha' means here, and what this server does not do", "tier": "computational",
     "text": "In Jyotish a dosha is a chart configuration that texts or later tradition regard as difficult for some area of life. Many are conditions with built-in exceptions. "
             "This server separates three things: (1) the placement fact, computed exactly; (2) the rule that turns it into a dosha, with an evidence tier; (3) the cancellation conditions, each tiered and "
             "evaluated separately. It never outputs a severity percentage, a probability, or a decision about marriage, health or remedies. "
             "The word dosha is also used in Ayurveda (vata, pitta, kapha); that is a different system and is not covered here."},
    {"id": "mangal_definition", "category": "mangal", "title": "Mangal (Kuja) dosha: definition", "tier": "tradition",
     "text": "Mars in certain houses counted from the lagna, and in most schools also from the Moon and from Venus. A verse widely quoted online lists the 1st, 12th, 4th, 7th and 8th from Mars's position, "
             "while many South Indian authorities add the 2nd, giving six houses. Which text first states it, and with which houses, is not settled by the secondary sources used here: one page says Parashara "
             "treats it in a late chapter of BPHS, another says the 'authentic classical' basis for Moon/Venus references is lacking. Treat the lagna reference as primary and Moon/Venus as secondary."},
    {"id": "mangal_cancellations", "category": "mangal", "title": "Mangal dosha: cancellation conditions and how well they are sourced", "tier": "tradition",
     "text": "Conditions listed in the sources and implemented as separate rows: Mars in own or exalted sign; Mars in a movable sign; sign-by-house exemptions (e.g. 2nd in Gemini/Virgo, 4th in Aries/Scorpio/Taurus/Libra); "
             "Jupiter or Mercury joining or aspecting Mars; lagna in Leo or Cancer; and (popular tier) Venus or Moon with Mars, benefic in lagna, Aquarius lagna with Mars in 4th/8th, Mars not in a dosha house in the Navamsa. "
             "The same secondary sources disagree on some details (for instance the signs named in the 'Muhurta Chintamani' rule), so even the 'tradition' rows should be read as 'commonly cited' not 'verified'. "
             "Not computed per chart: the 'after age 28' relaxation (popular), and dosha samya, which compare_mangal reports for two charts."},
    {"id": "mangal_schools", "category": "mangal", "title": "Mangal dosha: where schools differ", "tier": "popular",
     "text": "Five vs six houses; whether Moon and Venus count as references; whether the 2nd-house trigger is a full dosha or a lighter one; which cancellations are accepted; whether one cancellation is enough; "
             "and whether both-partners-Manglik always balances. A commonly cited statistic is that counting six houses from lagna alone makes roughly half of charts Manglik, and counting Moon and Venus too makes most charts Manglik, "
             "which is the main practical argument for reading the dosha with its cancellations and not as a switch."},
    {"id": "kala_sarpa_origin", "category": "kala_sarpa", "title": "Kala Sarpa: not in the classics", "tier": "popular",
     "text": "All seven planets (Sun to Saturn) lie on one side of the Rahu-Ketu axis. Several reviews that searched BPHS, Phaladeepika, Jataka Parijata, Saravali, Brihat Jataka and others report no Kala Sarpa yoga, "
             "and the 'Sarpa yoga' of Brihat Jataka is a different nabhasa yoga (malefics in kendras). One essay traces the modern usage to articles in an Indian astrological magazine in the 1960s-90s that quoted an unsourced verse. "
             "It is therefore tagged 'popular'. The pattern itself (a hemmed chart) is a computable fact; its dire reputation is modern, and the cost of 'nivarana' rituals is an industry matter outside this server."},
    {"id": "kala_sarpa_types", "category": "kala_sarpa", "title": "Kala Sarpa: the twelve names and partial forms", "tier": "popular",
     "text": "By Rahu's house from the lagna: 1 Anant, 2 Kulik, 3 Vasuki, 4 Shankhapal, 5 Padma, 6 Mahapadma, 7 Takshak, 8 Karkotak, 9 Shankhachur, 10 Ghatak, 11 Vishdhar, 12 Sheshnag (spellings vary; some lists swap names for 9th). "
             "Partial (ardha) is usually one planet outside, or one planet conjunct a node; authors disagree about which is milder. The server reports both the degree geometry and the whole-sign view so the user can see where they differ."},
    {"id": "kemadruma", "category": "lunar", "title": "Kemadruma yoga", "tier": "classical",
     "text": "No planet with the Moon, in the 2nd from it or in the 12th from it. BPHS (as translated) excludes the Sun from the planets that prevent it; nodes are conventionally not counted. "
             "BPHS also lists cancellations: a planet in a kendra from the lagna or from the Moon; the Moon in a kendra and aspected by Mercury, Venus or Jupiter. Later lists add Moon in own/exalted sign and benefic aspects (popular). "
             "Because a planet in some kendra is very common, a fully uncancelled Kemadruma is uncommon. Classical effects (poverty, isolation) are textual claims and are not endorsed."},
    {"id": "gandmool", "category": "lunar", "title": "Gandmool nakshatras", "tier": "tradition",
     "text": "Birth with the Moon in Ashwini, Ashlesha, Magha, Jyeshtha, Moola or Revati (the nakshatras at the three water-to-fire junctions, ruled by Mercury and Ketu). Compilations assign results per pada to family members "
             "(father, mother, siblings) or to status and wealth; two published variants disagree, and one author (Rath) differs again. Some modern writers restrict the concern to the junction pada only (see gandanta). "
             "Classical remedial rites (Gandmool shanti) are described by the same tradition; this server does not give remedies (see the remedies MCP)."},
    {"id": "gandanta", "category": "lunar", "title": "Gandanta: the junction itself", "tier": "tradition",
     "text": "Three junction points at 0, 120 and 240 degrees sidereal: Pisces-Aries (Revati/Ashwini), Cancer-Leo (Ashlesha/Magha), Scorpio-Sagittarius (Jyeshtha/Moola). Width differs by author: a pada (3deg20') either side; "
             "or the last 5 ghatikas before and first 3 after (about 1deg07' and 0deg40'); or 2 ghatikas each side. Applies to the Moon, lagna and planets. The server checks all three widths. "
             "Classifications by day/night birth (Pitri/Matri) and by junction (Swa/Matri/Pitri Gandanta) are described in the sources but not computed, since they need sunrise."},
    {"id": "sade_sati", "category": "transit", "title": "Sade Sati, Dhaiya and Ashtama Shani", "tier": "tradition",
     "text": "Saturn over the 12th, 1st and 2nd signs from the natal Moon (rising, peak, setting, about 2.5 years each); Saturn in the 4th (Kantaka) or 8th (Ashtama) from the Moon is Dhaiya. "
             "Computed here with sidereal whole-sign Saturn; ingress dates come from the ephemeris and retrograde re-entries are shown. Many authors qualify the effect by Saturn's dignity, Moon's strength and Ashtakavarga: "
             "those refinements are in other MCPs (ashtakavarga, transit), not here."},
    {"id": "pitra", "category": "ancestral", "title": "Pitra dosha: indicators, not a definition", "tier": "popular",
     "text": "Commonly listed: Sun with Rahu/Ketu, a node in the 9th, the 9th lord with a node or in a dusthana, Sun in the 9th with malefics, Saturn with or aspecting the Sun. The server counts the indicators and weighs none. "
             "Classical texts discuss pitr-shapa (ancestral curse) yogas associated with the 5th house and the Sun, Saturn, Rahu; that textual topic is separate from the modern 'Pitra dosha' of websites."},
    {"id": "conjunction_doshas", "category": "conjunctions", "title": "Guru Chandal, Shrapit, Angarak, Grahan, Vish", "tier": "popular",
     "text": "Jupiter-Rahu (Guru Chandal), Saturn-Rahu (Shrapit), Mars-Rahu (Angarak), Sun or Moon with a node (Surya/Chandra Grahan), Saturn-Moon conjunction or mutual 7th (Vish; Punarphoo is a related name). "
             "These are named combinations of a conjunction; the names and the strict definition (same sign vs orb, Ketu included or not) vary. Sources used here do not trace them to BPHS. Both sign and orb methods are available."},
    {"id": "interpretation_ethics", "category": "ethics", "title": "Reading doshas responsibly", "tier": "computational",
     "text": "A dosha is a conditional statement about a chart, not a fact about a person's future. Many people carry several. Do not base a marriage, a medical, a legal or a financial decision on a dosha result, "
             "and be cautious about urgent or expensive remedial offers tied to fear. Check the birth time first (birth_time_sensitivity): Moon, lagna and Gandanta results can flip within minutes."},
    {"id": "scope_neighbours", "category": "scope", "title": "What lives in other MCPs", "tier": "computational",
     "text": "Ashtakoota matching including Nadi, Bhakoot and Gana doshas: Matching MCP. Remedies: remedies MCP. Dasha timing: dasha / DBA. Ashtakavarga strength: ashtakavarga. Transit detail: transit. "
             "Dosha provides placements, tiered rules and cancellation checks only."},
]

EXPLAIN = {
    "mangal": ["mangal_definition", "mangal_cancellations", "mangal_schools"],
    "kala_sarpa": ["kala_sarpa_origin", "kala_sarpa_types"],
    "kemadruma": ["kemadruma"], "gandmool": ["gandmool", "gandanta"], "gandanta": ["gandanta", "gandmool"], "sade_sati": ["sade_sati"],
    "pitra": ["pitra"], "guru_chandal": ["conjunction_doshas"], "shrapit": ["conjunction_doshas"], "angarak": ["conjunction_doshas"],
    "surya_grahan": ["conjunction_doshas"], "chandra_grahan": ["conjunction_doshas"], "grahan": ["conjunction_doshas"], "vish": ["conjunction_doshas"],
}
_BY_ID = {t["id"]: t for t in TOPICS}


def list_topics(category: Optional[str] = None) -> dict[str, Any]:
    cats = sorted({t["category"] for t in TOPICS})
    if category is not None and category not in cats:
        raise DoshaError(f"Unknown category {category!r}; use one of {cats}")
    return {"categories": cats, "topics": [{"id": t["id"], "category": t["category"], "title": t["title"], "tier": t["tier"]} for t in TOPICS if category in (None, t["category"])]}


def get_topic(topic_id: str) -> dict[str, Any]:
    t = _BY_ID.get(topic_id)
    if not t:
        raise DoshaError(f"Unknown topic {topic_id!r}; see list_topics")
    return t


def explain_dosha(name: str) -> dict[str, Any]:
    key = re.sub(r"[\s\-]+", "_", name.strip().lower())
    if key not in EXPLAIN:
        raise DoshaError(f"Unknown dosha {name!r}; use one of {sorted(EXPLAIN)}")
    return {"dosha": key, "tier_legend": TIERS, "topics": [_BY_ID[i] for i in EXPLAIN[key]]}


def search_knowledge(query: str, limit: int = 8) -> dict[str, Any]:
    words = [w for w in re.findall(r"[a-z0-9']+", query.lower()) if len(w) > 1]
    if not words:
        raise DoshaError("query is empty")
    scored = []
    for t in TOPICS:
        hay_t, hay_x = t["title"].lower(), t["text"].lower()
        s = sum(3 * hay_t.count(w) + hay_x.count(w) for w in words)
        if s:
            i = min((hay_x.find(w) for w in words if w in hay_x), default=0)
            scored.append((s, {"id": t["id"], "title": t["title"], "tier": t["tier"], "score": s, "snippet": t["text"][max(0, i - 60):i + 180]}))
    scored.sort(key=lambda x: -x[0])
    return {"query": query, "results": [r for _, r in scored[:max(1, min(limit, 25))]]}


def glossary(term: Optional[str] = None) -> dict[str, Any]:
    if term is None:
        return {"glossary": GLOSSARY}
    t = term.strip().lower()
    hits = {k: v for k, v in GLOSSARY.items() if t in k or t in v.lower()}
    return {"term": term, "matches": hits}


def list_sources() -> dict[str, Any]:
    return {"tiers": TIERS, "sources": SOURCES,
            "caveat": "All sources are secondary web pages or translations read via search snippets in this build; verse attributions and numbers were not verified against primary texts."}


def list_conventions() -> dict[str, Any]:
    return CONVENTIONS
