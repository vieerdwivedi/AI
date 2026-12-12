"""Reference text for the Matching MCP: what each koota / porutham measures, the rule, the variants, and the sources used.

Kept as data so `explain_koota`, `list_sources`, and the README stay in step with the code.  Source quality is stated honestly: most published
rule statements are modern web or book summaries of classical verses; the verses themselves (Muhurta Chintamani, Jyotirnibandha, Brihat Parashara
Hora Shastra, Prasna Marga, Kalaprakasika) were not consulted directly.
"""

from __future__ import annotations

from typing import Any

import mt_data as D

KOOTAS: dict[str, dict[str, Any]] = {
    "Varna": {"max": 1, "input": "Moon sign of each", "meaning": "Spiritual development / ego level, read from the Moon sign's varna.",
              "rule": "Cancer, Scorpio, Pisces = Brahmin; Aries, Leo, Sagittarius = Kshatriya; Taurus, Virgo, Capricorn = Vaishya; Gemini, Libra, Aquarius = Shudra. 1 point if the groom's varna is equal or higher than the bride's.",
              "variants": "Directional; swapping roles can change the score. Some software derives varna differently (PyJHora's table does not match this standard assignment)."},
    "Vashya": {"max": 2, "input": "Moon sign of each (Sagittarius/Capricorn split at 15 degrees)", "meaning": "Mutual influence / attraction.",
               "rule": "Groups: Chatushpada (Aries, Taurus, 2nd half Sagittarius, 1st half Capricorn), Manava (Gemini, Virgo, Libra, Aquarius, 1st half Sagittarius), Jalachara (Cancer, Pisces, 2nd half Capricorn), Vanachara (Leo), Keeta (Scorpio). 5x5 table, 0 to 2.",
               "variants": "'common' (symmetric table) and 'astroyogi' (adds 1.5 for Chatushpada-Vanachara and Manava-Jalachara). Other tables exist (e.g. the Saravali-attributed one in PyJHora)."},
    "Tara": {"max": 3, "input": "Birth nakshatra of each", "meaning": "Health / well-being / fortune of the couple.",
             "rule": "Count bride->groom and groom->bride (inclusive), remainder mod 9. Remainders 3 (Vipat), 5 (Pratyari), 7 (Vadha) are inauspicious. 3 if both directions auspicious, 1.5 if one, 0 if none.",
             "variants": "Some texts also treat Janma (1) or Naidhana as unfavourable. PyJHora's Ashtakoota class scores the inauspicious remainders as good (inverted) so it is not used as a reference here."},
    "Yoni": {"max": 4, "input": "Birth nakshatra of each", "meaning": "Instinctive / physical compatibility via the nakshatra's animal.",
             "rule": "14 animals, 14x14 table: same 4, friendly 3, neutral 2, inimical 1, sworn enemy 0 (Horse-Buffalo, Elephant-Lion, Sheep-Monkey, Serpent-Mongoose, Dog-Deer, Cat-Rat, Cow-Tiger).",
             "variants": "Male/female animal of each nakshatra is reported but not used for the score. Some South Indian practice treats Snake-Rat as hostile; the North Indian table does not."},
    "Graha Maitri": {"max": 5, "input": "Lords of the two Moon signs", "meaning": "Mental rapport / friendship.",
                     "rule": "Natural (naisargika) friendship in both directions: same lord or mutual friends 5; friend+neutral 4; both neutral 3; friend+enemy 1; neutral+enemy 0.5; mutual enemies 0.",
                     "variants": "Reproduces the published 7x7 table exactly (checked in tests). Some authors also allow the Navamsa lords to soften a poor score; not scored here."},
    "Gana": {"max": 6, "input": "Birth nakshatra of each", "meaning": "Temperament: Deva (gentle), Manushya (human), Rakshasa (intense).",
             "rule": "Same gana 6. Classical table (bride row, groom column): Deva bride 6/6/0, Manushya bride 5/6/0, Rakshasa bride 1/0/6 for Deva/Manushya/Rakshasa grooms.",
             "variants": "'classical' (default) or 'symmetric' (Deva-Manushya 5 both ways, Deva-Rakshasa 1 both ways, Manushya-Rakshasa 0). Sources disagree on which cross pairs score 5, 1 and 0."},
    "Bhakoot": {"max": 7, "input": "Moon sign of each", "meaning": "Emotional bond, family welfare, finances (varies by author).",
                "rule": "Sign distance 1/1, 1/7, 3/11, 4/10 = 7 points. 2/12, 5/9, 6/8 = 0 (Bhakoot dosha); 6/8 is read most gravely.",
                "variants": "Cancelled by the same sign lord or friendly lords per most sources; some say 6/8 needs mutual friends."},
    "Nadi": {"max": 8, "input": "Birth nakshatra of each", "meaning": "Constitution / health / progeny (traditional claims; not a medical or genetic test).",
             "rule": "Nakshatras are Aadi / Madhya / Antya in a zig-zag of nine each. Different nadis 8; the same nadi 0 (Nadi dosha).",
             "variants": "Cancellations: same sign different star, same star different sign, same star different pada, friendly sign lords. Sources differ on which count."},
}

POR = {
    "Dina": "Count bride->groom star; 2,4,6,8,9,11,13,15,18,20,24,26 agree (some add 17,21,25).",
    "Gana": "Same gana or Deva-Manushya agrees; Rakshasa mismatch does not.",
    "Mahendra": "Groom's star 4th,7th,10th,13th,16th,19th,22nd or 25th from the bride's.",
    "Stree Deergha": "Count bride->groom more than 13 (thresholds 7, 13 and 15 are all quoted).",
    "Yoni": "Fails only for sworn-enemy animals.",
    "Rasi": "Groom's sign 7th or later from the bride's; below 6 accepted by some when lords friendly; 6th never.",
    "Rasyadhipati": "Sign lords same or friendly.",
    "Vasya": "Tamil vasya table of sign pairs.",
    "Rajju": "Stars must be in different rajju (foot, waist, stomach, neck, head). Weighted heavily in Tamil practice.",
    "Vedha": "Stars must not be a vedha pair. Weighted heavily in Tamil practice.",
}

SOURCES = [
    {"id": "wiki-synastry", "what": "Overview of the eight scored factors and the extra Mahendra, Vedha, Rajju, Stree Deergha factors", "url": "https://www.Wikipedia.org/wiki/Synastry", "kind": "encyclopedia"},
    {"id": "onlinejyotish", "what": "Per-koota articles quoting classical verses (Vashya, Graha Maitri, Gana, Bhakoota, Nadi, Kuja dosha nivarana); score tables and cancellation rules", "url": "https://www.onlinejyotish.com/articles/marriage-matching/english/", "kind": "modern web, quotes verses"},
    {"id": "astrotalk", "what": "Vashya, Gana, Graha Maitri tables and a fully worked 17.5/36 example used as a test vector", "url": "https://astrotalk.com/matchmaking/vashya-koota", "kind": "commercial web"},
    {"id": "astroyogi", "what": "Vashya (variant table) and Gana tables", "url": "https://www.astroyogi.com/blog/vasya-koota-in-kundli-matching.aspx", "kind": "commercial web"},
    {"id": "vedicmarga", "what": "Tara rule (remainder 3, 5, 7), Gana exceptions", "url": "https://vedicmarga.com/guna-milan-explained/", "kind": "modern web"},
    {"id": "hindutone", "what": "Bhakoot pairs, Graha Maitri scoring, 10 poruthams, Mangal dosha worked counts", "url": "https://hindutone.com/astrology/porutham-10-poruthams-south-indian-marriage-matching/", "kind": "modern web"},
    {"id": "kuja-mitigations", "what": "Kuja dosha mitigation rules 1-12 by house and sign (quoted Sanskrit verses with translation)", "url": "https://www.scribd.com/document/383664645/KujaDoshaMitigations-rtf", "kind": "compiled notes"},
    {"id": "nadi-dosha-paper", "what": "Nadi dosha cancellations from Jyotirnibandha / Vasishtha Samhita; padavedha caution", "url": "https://www.scribd.com/doc/275297716/NadiDosha", "kind": "compiled notes"},
    {"id": "prokerala-porutham", "what": "Ten South Indian poruthams: Dina, Gana, Mahendra, Stree Deergha, Yoni, Rasi, Rasyadhipati, Vasya, Rajju, Vedha", "url": "https://apiorigin.prokerala.com/reports/sample/porutham-tamil-en.pdf", "kind": "commercial web"},
    {"id": "pyjhora", "what": "Cross-check of tables (Yoni matrix, Graha Maitri 7x7, Nadi, Rajju, Vasya-South). Found NOT reliable for Tara, Varna and Vedha.", "url": "https://github.com/naturalstupid/PyJHora", "kind": "open-source library (installed in this repo)"},
]


def explain(name: str) -> dict[str, Any]:
    key = next((k for k in KOOTAS if k.lower().replace(" ", "") == name.lower().replace(" ", "").replace("_", "")), None)
    if key:
        return {"koota": key, **KOOTAS[key]}
    pk = next((k for k in POR if k.lower().replace(" ", "") == name.lower().replace(" ", "").replace("_", "").replace("porutham", "")), None)
    if pk:
        return {"porutham": pk, "rule": POR[pk], "system": "Dashakoota (South Indian)"}
    raise ValueError(f"unknown koota/porutham {name!r}; known: {list(KOOTAS) + list(POR)}")


def nakshatra_row(n: int) -> dict[str, Any]:
    from mt_core import gana_of, nadi_of, rajju_of
    a, sex = D.YONI_OF[n]
    signs = sorted({((n - 1) * 4 + p) // 9 for p in range(4)})
    return {"number": n, "name": D.NAKSHATRAS[n - 1], "signs": [D.SIGNS[s] for s in signs], "gana": gana_of(n), "nadi": nadi_of(n), "rajju": rajju_of(n),
            "yoni": D.YONI_ANIMALS[a], "yoni_sex": sex, "vimshottari_lord": D.DASHA_ORDER[(n - 1) % 9],
            "vedha_with": [D.NAKSHATRAS[(y if x == n else x) - 1] for x, y in D.VEDHA_PAIRS if n in (x, y)]}
