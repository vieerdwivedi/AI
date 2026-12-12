"""Static tables for the Matching MCP (Ashtakoota / Dashakoota marriage matching).

Every table is a plain constant; mt_core / mt_south read them, tests check their internal consistency (partitions, symmetry, involutions).
Sources are in RESEARCH.md.  Where published tables disagree, the variants are kept side by side and selected by an option.
Numbering: nakshatra 1..27 (Ashwini = 1; Abhijit is not used), rasi 0..11 (Aries = 0), pada 1..4.
"""

from __future__ import annotations

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGNS_SA = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrishchika", "Dhanus", "Makara", "Kumbha", "Meena"]
SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]  # index order of the Graha Maitri table
NODES = ["Rahu", "Ketu"]

NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha",
    "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha",
    "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
]
NAK_ALIASES = {
    "aswini": 1, "ashvini": 1, "asvini": 1, "kartika": 3, "kritika": 3, "karthigai": 3, "mrigasira": 5, "mrigashirsha": 5, "mrigasirsha": 5,
    "mrigasheersha": 5, "mrigashirsa": 5, "arudra": 6, "thiruvathirai": 6, "aridra": 6, "punarpoosam": 7, "punarvasu": 7, "pushyami": 8,
    "poosam": 8, "pusya": 8, "aslesha": 9, "ayilyam": 9, "makha": 10, "maga": 10, "pubba": 11, "purvaphalguni": 11, "pooram": 11,
    "uttaraphalguni": 12, "uthiram": 12, "hastha": 13, "atham": 13, "chitrai": 14, "chithra": 14, "swathi": 15, "svati": 15, "visakha": 16,
    "vishaka": 16, "visakham": 16, "anuradha": 17, "anusham": 17, "jyeshta": 18, "jyestha": 18, "kettai": 18, "moola": 19, "moolam": 19,
    "mool": 19, "purvashadha": 20, "poorvashada": 20, "pooradam": 20, "purvashada": 20, "uttarashadha": 21, "uttarashada": 21,
    "uthiradam": 21, "sravana": 22, "shravan": 22, "thiruvonam": 22, "sravanam": 22, "dhanista": 23, "dhanishtha": 23, "avittam": 23,
    "satabhisha": 24, "shatabhishak": 24, "sadayam": 24, "satabhishak": 24, "purvabhadra": 25, "poorvabhadra": 25, "purvabhadrapada": 25,
    "pooratathi": 25, "uttarabhadra": 26, "uttarabhadrapada": 26, "uthirattathi": 26, "revathi": 27, "rewati": 27,
}

# Vimshottari order, lords repeat every 9 nakshatras
DASHA_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
DASHA_YEARS = {"Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7, "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17}

# ---------------------------------------------------------------- per-nakshatra classes (1-based -> value)
GANA = {"Deva": [1, 5, 7, 8, 13, 15, 17, 22, 27], "Manushya": [2, 4, 6, 11, 12, 20, 21, 25, 26], "Rakshasa": [3, 9, 10, 14, 16, 18, 19, 23, 24]}
GANA_ORDER = ["Deva", "Manushya", "Rakshasa"]
NADI = {"Aadi": [1, 6, 7, 12, 13, 18, 19, 24, 25], "Madhya": [2, 5, 8, 11, 14, 17, 20, 23, 26], "Antya": [3, 4, 9, 10, 15, 16, 21, 22, 27]}
NADI_ALT = {"Aadi": "Vata", "Madhya": "Pitta", "Antya": "Kapha"}
RAJJU = {"Pada (foot)": [1, 9, 10, 18, 19, 27], "Kati (waist)": [2, 8, 11, 17, 20, 26], "Nabhi (stomach)": [3, 7, 12, 16, 21, 25],
         "Kantha (neck)": [4, 6, 13, 15, 22, 24], "Siro (head)": [5, 14, 23]}
RAJJU_DIRECTION = {  # Aroha (ascending) / Avaroha (descending) within each rajju, used only as a note
    "Pada (foot)": {1: "Aroha", 9: "Avaroha", 10: "Aroha", 18: "Avaroha", 19: "Aroha", 27: "Avaroha"},
    "Kati (waist)": {2: "Aroha", 8: "Avaroha", 11: "Aroha", 17: "Avaroha", 20: "Aroha", 26: "Avaroha"},
    "Nabhi (stomach)": {3: "Aroha", 7: "Avaroha", 12: "Aroha", 16: "Avaroha", 21: "Aroha", 25: "Avaroha"},
    "Kantha (neck)": {4: "Aroha", 6: "Avaroha", 13: "Aroha", 15: "Avaroha", 22: "Aroha", 24: "Avaroha"},
    "Siro (head)": {5: "Aroha", 14: "Aroha", 23: "Aroha"},
}
# Vedha (mutual obstruction) pairs; Mrigashira, Chitra and Dhanishta obstruct each other
VEDHA_PAIRS = [(1, 18), (2, 17), (3, 16), (4, 15), (6, 22), (7, 21), (8, 20), (9, 19), (10, 27), (11, 26), (12, 25), (13, 24), (5, 14), (5, 23), (14, 23)]

YONI_ANIMALS = ["Horse", "Elephant", "Sheep", "Serpent", "Dog", "Cat", "Rat", "Cow", "Buffalo", "Tiger", "Deer", "Monkey", "Mongoose", "Lion"]
# nakshatra 1..27 -> (animal index, sex)
YONI_OF = {
    1: (0, "M"), 2: (1, "M"), 3: (2, "F"), 4: (3, "M"), 5: (3, "F"), 6: (4, "F"), 7: (5, "F"), 8: (2, "M"), 9: (5, "M"), 10: (6, "M"),
    11: (6, "F"), 12: (7, "M"), 13: (8, "F"), 14: (9, "F"), 15: (8, "M"), 16: (9, "M"), 17: (10, "F"), 18: (10, "M"), 19: (4, "M"),
    20: (11, "M"), 21: (12, "M"), 22: (11, "F"), 23: (13, "F"), 24: (0, "F"), 25: (13, "M"), 26: (7, "F"), 27: (1, "F"),
}
YONI_ENEMY_PAIRS = [("Horse", "Buffalo"), ("Elephant", "Lion"), ("Sheep", "Monkey"), ("Serpent", "Mongoose"), ("Dog", "Deer"), ("Cat", "Rat"), ("Cow", "Tiger")]
# 14 x 14 matrix, 4 same, 3 friendly, 2 neutral, 1 inimical, 0 sworn enemy (symmetric)
YONI_MATRIX = [
    [4, 2, 2, 3, 2, 2, 2, 1, 0, 1, 1, 3, 2, 1],
    [2, 4, 3, 3, 2, 2, 2, 2, 3, 1, 2, 3, 2, 0],
    [2, 3, 4, 2, 1, 2, 1, 3, 3, 1, 2, 0, 3, 1],
    [3, 3, 2, 4, 2, 1, 1, 1, 1, 2, 2, 2, 0, 2],
    [2, 2, 1, 2, 4, 2, 1, 2, 2, 1, 0, 2, 1, 1],
    [2, 2, 2, 1, 2, 4, 0, 2, 2, 1, 3, 3, 2, 1],
    [2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 1, 2],
    [1, 2, 3, 1, 2, 2, 2, 4, 3, 0, 3, 2, 2, 1],
    [0, 3, 3, 1, 2, 2, 2, 3, 4, 1, 2, 2, 2, 1],
    [1, 1, 1, 2, 1, 1, 2, 0, 1, 4, 1, 1, 2, 1],
    [1, 2, 2, 2, 0, 3, 2, 3, 2, 1, 4, 2, 2, 1],
    [3, 3, 0, 2, 2, 3, 2, 2, 2, 1, 2, 4, 3, 2],
    [2, 2, 3, 0, 1, 2, 1, 2, 2, 2, 2, 3, 4, 2],
    [1, 0, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2, 2, 4],
]

# ---------------------------------------------------------------- per-rasi classes
VARNA_NAMES = ["Brahmin", "Kshatriya", "Vaishya", "Shudra"]  # rank 0 (highest) .. 3
VARNA_OF_SIGN = [1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0]  # Aries Kshatriya, Taurus Vaishya, Gemini Shudra, Cancer Brahmin ...

VASHYA_GROUPS = ["Chatushpada", "Manava", "Jalachara", "Vanachara", "Keeta"]
# sign -> group index; Sagittarius (8) and Capricorn (9) are split at 15 degrees and handled in mt_core.vashya_group
VASHYA_OF_SIGN = {0: 0, 1: 0, 2: 1, 3: 2, 4: 3, 5: 1, 6: 1, 7: 4, 10: 1, 11: 2}
VASHYA_TABLES = {  # [bride group][groom group]
    "common": [[2, 1, 1, 0, 1], [1, 2, 0.5, 0, 1], [1, 0.5, 2, 0, 1], [0, 0, 0, 2, 0], [1, 1, 1, 0, 2]],
    "astroyogi": [[2, 1, 1, 1.5, 1], [1, 2, 1.5, 0, 1], [1, 1.5, 2, 1, 1], [0, 0, 0, 2, 0], [1, 1, 1, 0, 2]],
}
GANA_TABLES = {  # [bride gana][groom gana], order Deva, Manushya, Rakshasa
    "classical": [[6, 6, 0], [5, 6, 0], [1, 0, 6]],
    "symmetric": [[6, 5, 1], [5, 6, 0], [1, 0, 6]],
}

# ---------------------------------------------------------------- planetary friendship (naisargika)
FRIENDS = {
    "Sun": {"friend": ["Moon", "Mars", "Jupiter"], "neutral": ["Mercury"], "enemy": ["Venus", "Saturn"]},
    "Moon": {"friend": ["Sun", "Mercury"], "neutral": ["Mars", "Jupiter", "Venus", "Saturn"], "enemy": []},
    "Mars": {"friend": ["Sun", "Moon", "Jupiter"], "neutral": ["Venus", "Saturn"], "enemy": ["Mercury"]},
    "Mercury": {"friend": ["Sun", "Venus"], "neutral": ["Mars", "Jupiter", "Saturn"], "enemy": ["Moon"]},
    "Jupiter": {"friend": ["Sun", "Moon", "Mars"], "neutral": ["Saturn"], "enemy": ["Mercury", "Venus"]},
    "Venus": {"friend": ["Mercury", "Saturn"], "neutral": ["Mars", "Jupiter"], "enemy": ["Sun", "Moon"]},
    "Saturn": {"friend": ["Mercury", "Venus"], "neutral": ["Jupiter"], "enemy": ["Sun", "Moon", "Mars"]},
}
# The published 7x7 Graha Maitri table (rows = bride's sign lord, columns = groom's), order PLANETS.  mt_core derives the same numbers from FRIENDS
# (a test asserts equality); the literal table is kept as the cross-check.
GRAHA_MAITRI_PUBLISHED = [
    [5, 5, 5, 4, 5, 0, 0],
    [5, 5, 4, 1, 4, 0.5, 0.5],
    [5, 4, 5, 0.5, 5, 3, 0.5],
    [4, 1, 0.5, 5, 0.5, 5, 4],
    [5, 4, 5, 0.5, 5, 0.5, 3],
    [0, 0.5, 3, 5, 0.5, 5, 5],
    [0, 0.5, 0.5, 4, 3, 5, 5],
]

# ---------------------------------------------------------------- Dashakoota (South Indian) lookups
VASYA_SOUTH = {  # bride rasi -> groom rasi list (Tamil vasya table)
    0: [4, 7], 1: [3, 6], 2: [5], 3: [7, 8], 4: [6], 5: [2, 11], 6: [5, 9], 7: [3], 8: [11], 9: [0, 10], 10: [0], 11: [9],
}
DINA_GOOD_COUNTS = [2, 4, 6, 8, 9, 11, 13, 15, 18, 20, 24, 26]
DINA_EXTRA_COUNTS = [17, 21, 25]  # added by some Tamil panchangams
MAHENDRA_COUNTS = [4, 7, 10, 13, 16, 19, 22, 25]

# ---------------------------------------------------------------- Mangal dosha
KUJA_HOUSES = {"standard": [1, 2, 4, 7, 8, 12], "without_second": [1, 4, 7, 8, 12]}
KUJA_SIGN_EXCEPTIONS = {2: [2, 5], 4: [0, 7, 1, 6], 7: [3, 9], 8: [8, 11, 3, 9], 12: [1, 6, 2, 5]}  # house -> signs (0-based)
EXALT = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3, "Venus": 11, "Saturn": 6}
DEBIL = {p: (s + 6) % 12 for p, s in EXALT.items()}
OWN = {"Sun": [4], "Moon": [3], "Mars": [0, 7], "Mercury": [2, 5], "Jupiter": [8, 11], "Venus": [1, 6], "Saturn": [9, 10]}
ASPECTS = {"Sun": [7], "Moon": [7], "Mars": [4, 7, 8], "Mercury": [7], "Jupiter": [5, 7, 9], "Venus": [7], "Saturn": [3, 7, 10], "Rahu": [5, 7, 9], "Ketu": [5, 7, 9]}
