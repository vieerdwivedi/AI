"""Lal Kitab core tables. Pure data, no logic.

Evidence tiers used in this package:
  B = a named modern compilation / lesson series that states the rule (not the primary Urdu text)
  C = commercial / aggregator page; use with care
  V = sources disagree; the variants are listed
No entry here is checked against the 1939-1952 Urdu volumes themselves.
"""
from __future__ import annotations

PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
HINDI = {"Sun": "Surya", "Moon": "Chandra", "Mars": "Mangal", "Mercury": "Budh", "Jupiter": "Guru",
         "Venus": "Shukra", "Saturn": "Shani", "Rahu": "Rahu", "Ketu": "Ketu"}
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn",
         "Aquarius", "Pisces"]

# ------------------------------------------------------------------ friendship (Lal Kitab's own table, tier B)
# Default = onlinejyotish Lesson 2. `variants` lists where astrobix differs.
FRIENDSHIP = {
    "Sun":     {"friends": ["Jupiter", "Mars", "Moon"], "enemies": ["Venus", "Saturn", "Rahu", "Ketu"], "neutral": ["Mercury"]},
    "Moon":    {"friends": ["Sun", "Mercury"], "enemies": ["Rahu", "Ketu"], "neutral": ["Venus", "Saturn", "Mars", "Jupiter"]},
    "Mars":    {"friends": ["Sun", "Moon", "Jupiter"], "enemies": ["Mercury", "Ketu"], "neutral": ["Venus", "Saturn", "Rahu"]},
    "Mercury": {"friends": ["Sun", "Venus", "Rahu"], "enemies": ["Moon"], "neutral": ["Saturn", "Ketu", "Mars", "Jupiter"]},
    "Jupiter": {"friends": ["Sun", "Mars", "Moon"], "enemies": ["Venus", "Mercury"], "neutral": ["Rahu", "Ketu", "Saturn"]},
    "Venus":   {"friends": ["Saturn", "Mercury", "Ketu"], "enemies": ["Sun", "Moon", "Rahu"], "neutral": ["Mars", "Jupiter"]},
    "Saturn":  {"friends": ["Mercury", "Venus", "Rahu"], "enemies": ["Sun", "Moon", "Mars"], "neutral": ["Ketu", "Jupiter"]},
    "Rahu":    {"friends": ["Mercury", "Saturn", "Ketu"], "enemies": ["Sun", "Venus", "Mars"], "neutral": ["Jupiter", "Moon"]},
    "Ketu":    {"friends": ["Venus", "Rahu"], "enemies": ["Moon", "Mars"], "neutral": ["Jupiter", "Saturn", "Mercury", "Sun"]},
}
FRIENDSHIP_VARIANTS = [
    "astrobix lists Saturn as a FRIEND of the Moon (Lesson 2 has it neutral).",
    "astrobix lists the Sun as an ENEMY of Ketu (Lesson 2 has it neutral).",
    "Lesson 2 notes one-sided relations: Mercury counts the Moon as an enemy and the Moon counts Mercury as a friend; "
    "Mercury or the Moon in house 2 or 4 never acts against Jupiter, and Rahu in house 2 obeys Jupiter.",
    "Lal Kitab says two enemies sitting in the same house do not behave as enemies, while friends in one house help each other (astrosage principles 2-3).",
]

# ------------------------------------------------------------------ houses and planets (Kaal Purush frame)
# In a Lal Kitab teva the signs are fixed to houses: house 1 = Aries ... house 12 = Pisces.
HOUSE_SIGN = {h: SIGNS[h - 1] for h in range(1, 13)}
# Kaal Purush lords (sign lords of the fixed signs). Second entry = node sometimes named with the sign (astrobix).
HOUSE_LORD = {1: ["Mars"], 2: ["Venus"], 3: ["Mercury"], 4: ["Moon"], 5: ["Sun"], 6: ["Mercury", "Ketu"], 7: ["Venus"],
              8: ["Mars"], 9: ["Jupiter"], 10: ["Saturn"], 11: ["Saturn"], 12: ["Jupiter", "Rahu"]}

# Pakka ghar ("permanent house"): tier B (astrobix + astrosage). Variants listed.
PAKKA_GHAR = {"Sun": [1], "Moon": [4], "Mars": [3, 8], "Mercury": [7], "Jupiter": [2, 5, 9, 11], "Venus": [7],
              "Saturn": [8, 10], "Rahu": [12], "Ketu": [6]}
PAKKA_VARIANTS = [
    "astrobix also lists Mercury for house 6 (with Ketu); astrosage states house 7 is Mercury's pakka ghar.",
    "Jupiter's houses are 2, 5, 9 and 12 in the Pitru-rin rule, while the pakka list above has 11 instead of 12 (12 is also Rahu's pakka ghar).",
    "Some authors give Venus house 7 only and Mercury houses 6 and 7; others give Saturn house 10 only.",
]

# Houses of exaltation / debilitation (tier B; Rahu and Ketu are V).
EXALTED = {"Sun": [1], "Moon": [2], "Mars": [10], "Mercury": [6], "Jupiter": [4], "Venus": [12], "Saturn": [7],
           "Rahu": [3], "Ketu": [9]}
EXALTED_ALT = {"Rahu": [6], "Ketu": [12]}
DEBILITATED = {"Sun": [7], "Moon": [8], "Mars": [4], "Mercury": [12], "Jupiter": [10], "Venus": [6], "Saturn": [1],
               "Rahu": [9, 12], "Ketu": [3, 6]}

# Planet that "awakens" a sleeping/empty house (Lesson 6; astrosage lists 1-10 the same way)
AWAKENING_PLANET = {1: "Mars", 2: "Moon", 3: "Mercury", 4: "Moon", 5: "Sun", 6: "Rahu", 7: "Venus", 8: "Moon",
                    9: "Jupiter", 10: "Saturn", 11: "Jupiter", 12: "Ketu"}

# House pairs that must be read together (astrosage principle 7-9, tier B)
HOUSE_LINKS = [
    {"houses": [1, 7, 8, 11], "note": "Read together: planets in 1 are the 'ruler', in 7 the 'minister', in 8 the 'eye' of the ruler, in 11 the 'foot'. "
     "Friendly 1 and 8 keep the 7th in check; enemies in 1 and 11 weaken what house 11 gives."},
    {"houses": [2, 6, 8, 11, 12], "note": "Houses 6 and 8 are said to be secretly linked; 8 acts on 2, 2 on 6, and 12 also on 2. Malefics in 6 and 8 are said to magnify each other."},
    {"houses": [3, 5, 9, 10, 11], "note": "A planet in 3 is said to begin giving results after a younger brother's birth; 9 and 5 are read together for children and fortune; "
     "an empty 4 or 4 held only by Rahu, Ketu or Saturn is said to spoil 10; empty 2 and 10 spoil 4."},
]

# Lal Kitab drishti is between HOUSES (no planet has special aspects). PARTIAL: only rows read in sources. tier B/V
DRISHTI_ROWS = [
    {"from": 1, "to": [7], "strength": 100, "label": "full"},
    {"from": 4, "to": [10], "strength": 100, "label": "full"},
    {"from": 5, "to": [9], "strength": 50, "label": "half"},
    {"from": 3, "to": [9, 11], "strength": 50, "label": "half each"},
]
DRISHTI_NOTE = ("Only these rows could be read; the full 12-house table is not reproduced here and the engine does not guess the rest. "
                "Rules read: an aspect does not act if either the aspecting or the aspected house is empty (Lesson 4).")
# Sleeping rules (Lesson 6). A planet is asleep when the house it aspects is empty.
SLEEP_TARGETS = {1: [7], 4: [10], 5: [9], 3: [9, 11], 2: [10], 9: [2], 10: [2]}
SLEEP_SOURCE_NOTE = ("Lesson 6: a planet sleeps when the house it aspects is empty (e.g. Jupiter in 4 with 10 empty); special rules: house-2 planets sleep "
                     "while house 10 is empty, house-9 and house-10 planets sleep while house 2 is empty. Houses without a documented target are reported as 'unevaluated'.")

# ------------------------------------------------------------------ nine debts (rin). tier B/V
# trigger = planets that count, houses = the houses checked. `variants` documents author disagreement.
RIN_RULES = [
    {"id": "pitru", "name": "Pitru Rin (debt to father / ancestors)", "planet": "Jupiter", "trigger": ["Venus", "Mercury", "Rahu"], "houses": [2, 5, 9, 12],
     "tier": "B", "theme": "success slipping away near the end; weak support from elders",
     "variants": ["instaastro: Mercury or Venus in house 1 or 8.", "astrobix: a planet in 9 with Mercury in that planet's sign."]},
    {"id": "matru", "name": "Matru Rin (debt to mother)", "planet": "Moon", "trigger": ["Ketu"], "houses": [4],
     "tier": "B", "theme": "little peace at home; money draining away",
     "variants": ["astrobix adds: Moon in any house other than 2 or 4."]},
    {"id": "stri", "name": "Stri Rin (debt to women / wife)", "planet": "Venus", "trigger": ["Sun", "Moon", "Rahu"], "houses": [2, 7],
     "tier": "B", "theme": "strain in married life", "variants": []},
    {"id": "rishtedar", "name": "Bhai / Rishtedar Rin (debt to brothers and relatives)", "planet": "Mars", "trigger": ["Mercury", "Ketu"], "houses": [1, 8],
     "tier": "V", "theme": "disputes with relatives, property quarrels",
     "variants": ["astrobix: Mercury or Ketu in 8 AND Mars in 2, 4, 5, 6, 9, 11 or 12."]},
    {"id": "behen", "name": "Behen / Putri Rin (debt to sisters and daughters)", "planet": "Mercury", "trigger": ["Moon"], "houses": [3, 6],
     "tier": "V", "theme": "strained ties, trouble through words and deals",
     "variants": ["instaastro: Mercury in 3 or 6.", "astrobix: Mercury in 1, 2, 4, 5, 8, 10 or 11 AND Moon in 3 or 6."]},
    {"id": "zalim", "name": "Zalimana / Nirdayi Rin (past harshness)", "planet": "Saturn", "trigger": ["Sun", "Moon", "Mars"], "houses": [10, 12],
     "tier": "V", "theme": "hardship through property, home, workers; affects the whole family",
     "variants": ["Some authors give houses 10 and 11 instead of 10 and 12.", "astrobix also requires Saturn in 1, 2, 5, 6, 8, 9 or 12."]},
    {"id": "ajanma", "name": "Ajanma Rin (debt of the unborn)", "planet": "Rahu", "trigger": ["Sun", "Venus", "Mars"], "houses": [12],
     "tier": "B", "theme": "sudden setbacks from an unseen side", "variants": []},
    {"id": "swa", "name": "Swa Rin (own / clan debt)", "planet": "Sun", "trigger": ["Venus", "Saturn", "Rahu", "Ketu"], "houses": [5],
     "tier": "B", "theme": "own effort held back, recognition late",
     "variants": ["Some lists omit Ketu (Venus, Rahu, Saturn only).", "astrobix adds: Sun in any house other than 1, 5 or 11."]},
    {"id": "daivi", "name": "Daivi Rin (debt to God / nature)", "planet": "Ketu", "trigger": ["Moon", "Mars"], "houses": [6],
     "tier": "V", "theme": "disturbed peace, worry about children",
     "variants": ["astrobix: only when Ketu is NOT in 2, 6 or 9."]},
]
RIN_REMEDY_NOTE = ("Traditional form: a debt belongs to the family, so the remedy is collective. Each blood relative concerned contributes an equal share of money or an item, "
                   "and everything is used together for ONE act tied to the debt's planet (a charity, feeding, or offering in flowing water). "
                   "Examples read: feeding fish at many places (zalim), coconuts floated in a flowing river (ajanma). Treat these as cultural practices, not treatment.")

# ------------------------------------------------------------------ masnui (artificial) planets, tier C (single modern source)
MASNUI = [
    {"pair": ["Jupiter", "Sun"], "makes": "Masnui Moon", "note": "peace of mind, respect, backing"},
    {"pair": ["Jupiter", "Venus"], "makes": "Masnui Saturn (Ketu nature)", "note": "combined effect said to last to age 32"},
    {"pair": ["Jupiter", "Rahu"], "makes": "Masnui Mercury", "note": "imagination, sudden shifts"},
    {"pair": ["Sun", "Venus"], "makes": "Masnui Jupiter (and Mercury)", "note": "combined effect said to last to age 21"},
    {"pair": ["Sun", "Mercury"], "makes": "Masnui Mars (benefic, 'Mangal Nek')", "note": "self-effort, courage"},
    {"pair": ["Sun", "Saturn"], "makes": "Masnui Mars (malefic, 'Mangal Bad') / weak Rahu", "note": "strain, sudden conflicts"},
    {"pair": ["Venus", "Mars"], "makes": "Masnui Moon", "note": "wealth and family comfort"},
    {"pair": ["Venus", "Saturn"], "makes": "Masnui exalted Ketu", "note": "hidden Saturn support said to last to age 52"},
    {"pair": ["Mars", "Mercury"], "makes": "Masnui Saturn (Rahu nature)", "note": "combined effect said to last to age 45"},
    {"pair": ["Moon", "Saturn"], "makes": "Masnui debilitated Ketu", "note": "combined effect said to last to age 44"},
]
MASNUI_NOTE = "Lesson 2 (one modern source). astrobix 'Banavati grah' describes a different, partial scheme; treat the table as one school's view."

# ------------------------------------------------------------------ 35-year cycle (tier B, two sources agree)
CYCLE_35 = [("Saturn", 6), ("Rahu", 6), ("Ketu", 3), ("Jupiter", 6), ("Sun", 2), ("Moon", 1), ("Venus", 3), ("Mars", 6), ("Mercury", 2)]
assert sum(y for _, y in CYCLE_35) == 35
CYCLE_NOTE = ("General cycle: starts with Saturn at age 1 and repeats at 36 and 71. Lal Kitab also describes a personal cycle anchored to a confirmed event "
              "or the planet of the birth hora; the order stays the same, only the starting planet moves.")
# Age at which a sleeping planet awakens on its own = first age of its slot in the cycle's second half (Lesson 6)
FRUITION_AGES = {"Jupiter": (16, 21), "Sun": (22, 23), "Moon": (24, 24), "Venus": (25, 27), "Mars": (28, 33), "Mercury": (34, 35),
                 "Saturn": (36, 41), "Rahu": (42, 47), "Ketu": (48, 50)}
FRUITION_NOTE = "Older lists give Mercury 32; Lesson 6 and the cycle arithmetic give 34. Ketu's end age is given as 50 or 51."

# ------------------------------------------------------------------ nature / karakas (tier B, traditional)
PLANET_INFO = {
    "Sun": {"nature": "king; soul, authority, father, government, vitality", "relations": ["father"], "pakka_note": "house 1 is exaltation and pakka ghar"},
    "Moon": {"nature": "mind, mother, milk, water, peace of mind", "relations": ["mother"], "pakka_note": "house 4 is pakka ghar; house 2 exalted"},
    "Mars": {"nature": "courage, brothers, property; 'Mangal Nek' (benefic) or 'Mangal Bad' (malefic) by company", "relations": ["brothers"], "pakka_note": "pakka in 3 and 8"},
    "Mercury": {"nature": "speech, trade, intellect; sisters, daughters, aunts", "relations": ["sisters", "daughters"], "pakka_note": "pakka in 7"},
    "Jupiter": {"nature": "wisdom, dharma, guru, elders, ancestral blessing", "relations": ["father", "grandfather", "guru"], "pakka_note": "pakka in 2, 5, 9, 11; exalted in 4"},
    "Venus": {"nature": "wife, comforts, arts, family life", "relations": ["wife"], "pakka_note": "pakka in 7; exalted in 12"},
    "Saturn": {"nature": "work, justice, discipline, longevity, property in hard form", "relations": [], "pakka_note": "pakka in 8 and 10; exalted in 7"},
    "Rahu": {"nature": "sudden events, politics, foreign matters, in-laws", "relations": ["in-laws"], "pakka_note": "pakka in 12"},
    "Ketu": {"nature": "spiritual detachment, children (sons), dogs, travel", "relations": ["sons"], "pakka_note": "pakka in 6"},
}
HOUSE_THEMES = {
    1: ["self", "body", "head", "reputation"], 2: ["family", "stored wealth", "speech", "cattle"], 3: ["brothers", "courage", "hands", "effort"],
    4: ["mother", "home", "land", "peace of mind"], 5: ["children", "education", "intellect"], 6: ["enemies", "disease", "maternal relatives", "service"],
    7: ["spouse", "partnerships", "trade"], 8: ["longevity", "secrets", "sudden events", "inheritance"], 9: ["fortune", "dharma", "father", "elders"],
    10: ["career", "authority", "government", "karma"], 11: ["gains", "income", "elder brother", "friends"], 12: ["expenses", "sleep", "bed comforts", "foreign lands", "losses"],
}
KENDRA = [1, 4, 7, 10]
