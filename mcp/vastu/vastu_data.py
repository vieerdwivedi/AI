"""Static knowledge tables for the Vastu (astrology of a person x Vastu Shastra) MCP server.

Pure data, no heavy imports. Sources (see vastu_knowledge.SOURCES): Brihat Samhita ch.53 (door effects by pada), Ayadi formulae
(Samarangana Sutradhara / Mayamata tradition), BPHS (sign directions, digbala, dignity), Muhurta Chintamani (griha pravesha),
plus modern-school (MahaVastu) zone usage labelled as such. Where traditions disagree the entry carries a `tradition` note.
"""

from __future__ import annotations

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGNS_SA = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrischika", "Dhanu", "Makara", "Kumbha", "Meena"]
SIGN_LORDS = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
SIGN_ELEMENT = ["Fire", "Earth", "Air", "Water"] * 3
SIGN_QUALITY = ["Movable", "Fixed", "Dual"] * 4
# BPHS: direction of the signs (Aries/Leo/Sagittarius East, Taurus/Virgo/Capricorn South, Gemini/Libra/Aquarius West, Cancer/Scorpio/Pisces North)
SIGN_DIR = ["E", "S", "W", "N", "E", "S", "W", "N", "E", "S", "W", "N"]

PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
SEVEN = PLANETS[:7]
PLANET_SA = {"Sun": "Surya", "Moon": "Chandra", "Mars": "Mangala", "Mercury": "Budha", "Jupiter": "Guru", "Venus": "Shukra",
             "Saturn": "Shani", "Rahu": "Rahu", "Ketu": "Ketu"}

EXALT_SIGN = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3, "Venus": 11, "Saturn": 6}
DEBIL_SIGN = {p: (s + 6) % 12 for p, s in EXALT_SIGN.items()}
OWN_SIGNS = {"Sun": [4], "Moon": [3], "Mars": [0, 7], "Mercury": [2, 5], "Jupiter": [8, 11], "Venus": [1, 6], "Saturn": [9, 10]}
COMBUST_ORB = {"Moon": 12.0, "Mars": 17.0, "Mercury": 14.0, "Jupiter": 11.0, "Venus": 10.0, "Saturn": 15.0}

# --------------------------------------------------------------------------------------------------------------------
# directions
# --------------------------------------------------------------------------------------------------------------------
DIRS8 = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
DIR_BEARING = {"N": 0.0, "NE": 45.0, "E": 90.0, "SE": 135.0, "S": 180.0, "SW": 225.0, "W": 270.0, "NW": 315.0}
DIR_NAME = {"N": "North (Uttara)", "NE": "North-East (Ishanya)", "E": "East (Purva)", "SE": "South-East (Agneya)", "S": "South (Dakshina)",
            "SW": "South-West (Nairritya)", "W": "West (Paschima)", "NW": "North-West (Vayavya)"}

# Ashta-dikpala: direction lord (deity), planet, element. Planet-direction pairing: BPHS / Jataka Parijata tradition.
DIKPALA = {
    "N": {"deity": "Kubera", "planet": "Mercury", "element": "Water", "themes": "wealth, opportunities, liquid assets, communication"},
    "NE": {"deity": "Ishana (Shiva)", "planet": "Jupiter", "element": "Water", "themes": "clarity, wisdom, prayer, health, water sources"},
    "E": {"deity": "Indra", "planet": "Sun", "element": "Air", "themes": "morning light, vitality, social standing, authority"},
    "SE": {"deity": "Agni", "planet": "Venus", "element": "Fire", "themes": "fire, cooking, energy, cash flow"},
    "S": {"deity": "Yama", "planet": "Mars", "element": "Earth", "themes": "stability, rest, endurance, discipline"},
    "SW": {"deity": "Nirriti", "planet": "Rahu", "element": "Earth", "themes": "weight, anchoring, relationships, skills, family head"},
    "W": {"deity": "Varuna", "planet": "Saturn", "element": "Space", "themes": "gains, structure, maturity, study"},
    "NW": {"deity": "Vayu", "planet": "Moon", "element": "Air", "themes": "movement, support, guests, change, storage for sale/outgoing"},
}
PLANET_DIR = {"Sun": "E", "Venus": "SE", "Mars": "S", "Rahu": "SW", "Saturn": "W", "Moon": "NW", "Mercury": "N", "Jupiter": "NE", "Ketu": "SW"}
PLANET_DIR_NOTE = {"Ketu": "Ketu has no independent Dikpala; tradition groups it with Rahu (SW). Some schools assign NW/N. Treat as low-confidence."}
# Digbala (directional strength by house): Jupiter/Mercury 1st (E), Sun/Mars 10th (S), Saturn 7th (W), Moon/Venus 4th (N). BPHS.
DIGBALA_HOUSE = {"Jupiter": 1, "Mercury": 1, "Sun": 10, "Mars": 10, "Saturn": 7, "Moon": 4, "Venus": 4}
DIGBALA_DIR = {"Jupiter": "E", "Mercury": "E", "Sun": "S", "Mars": "S", "Saturn": "W", "Moon": "N", "Venus": "N"}

# --------------------------------------------------------------------------------------------------------------------
# 32 outer padas (Brihat Samhita 53.71-75, via Bhat). Order per side follows the commentary: counting starts at the NW corner
# for the North side, NE for East, SE for South, SW for West (clockwise round the plot). Corner padas count with the adjacent side.
# valence: A auspicious, I inauspicious, M mixed/judgment-laden.
# --------------------------------------------------------------------------------------------------------------------
PADA_SIDES = ["N", "E", "S", "W"]
PADAS = {
    "N": [("Roga", "death or imprisonment", "I"), ("Ahi (Naga)", "increase of enemies", "I"), ("Mukhya", "influx of wealth and birth of sons", "A"),
          ("Bhallata", "possession of all virtues", "A"), ("Soma", "getting children and wealth", "A"),
          ("Bhujaga", "enmity with one's own son", "I"), ("Aditi", "faults of wife", "I"), ("Diti", "poverty", "I")],
    "E": [("Shikhi", "danger (wind/fire)", "I"), ("Parjanya", "birth of daughters", "M"), ("Jayanta", "immense wealth", "A"),
          ("Indra (Mahendra)", "royal favour", "A"), ("Surya", "extreme wrath", "I"), ("Satya", "falsehood", "I"),
          ("Bhrisha", "cruelty", "I"), ("Antariksha", "theft", "I")],
    "S": [("Anila", "few children", "I"), ("Pushan", "servitude", "I"), ("Vitatha", "mean life", "I"),
          ("Grihakshata (Brihatkshata)", "increase of food, drink and children", "A"), ("Yama", "fierceness", "I"),
          ("Gandharva", "ingratitude", "I"), ("Bhringaraja", "penury", "I"), ("Mriga", "destruction of children and power", "I")],
    "W": [("Pitri", "trouble to sons", "I"), ("Dauvarika", "increase of enemies", "I"), ("Sugriva", "no acquisition of wealth or children", "I"),
          ("Pushpadanta (Kusumadanta)", "prosperity of sons, wealth and fruits", "A"), ("Varuna", "increase of wealth", "A"),
          ("Asura", "danger from the king", "I"), ("Shosha", "loss of wealth", "I"), ("Papayakshma", "ill health", "I")],
}
PADA_ORDER = [(s, i) for s in PADA_SIDES for i in range(8)]  # global order starting at the NW corner, going clockwise
PADA_TRADITION_NOTE = {
    "Vitatha": "Modern practice (e.g. several 16-zone schools) treats S3 Vitatha as usable; Brihat Samhita lists it as 'mean life'.",
    "Sugriva": "Many modern guides call W3 Sugriva good; Brihat Samhita says no wealth or children. Verify with your school.",
    "Pushan": "Some commentators read Pushan favourably; BS table (via Bhat) gives servitude.",
    "Shikhi": "NE-corner pada. Modern 'NE entrance is best' advice conflicts with the BS effect at the corner pada; prefer N5 Soma or E3 Jayanta near the NE.",
    "Diti": "NE-corner pada on the North side. See Shikhi note.",
}

# --------------------------------------------------------------------------------------------------------------------
# 16 zones: centred at k*22.5 degrees; each covers exactly two outer padas (derived from the 32-pada ring).
# --------------------------------------------------------------------------------------------------------------------
ZONES16 = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
ZONE_BEARING = {z: i * 22.5 for i, z in enumerate(ZONES16)}
ZONE_NEIGHBOURS = {"NNE": ("N", "NE"), "ENE": ("NE", "E"), "ESE": ("E", "SE"), "SSE": ("SE", "S"),
                   "SSW": ("S", "SW"), "WSW": ("SW", "W"), "WNW": ("W", "NW"), "NNW": ("NW", "N")}
# Modern-school (MahaVastu-style) usage labels for the 8 intermediate zones. Label: modern, not classical.
ZONE_MODERN_USE = {
    "N": "opportunities, career gateway, money in motion", "NNE": "health, immunity, medical corner", "NE": "clarity, spirituality, water",
    "ENE": "recreation, refreshment, play", "E": "social connections, morning light", "ESE": "analysis, churning of ideas",
    "SE": "cash flow, fire energy, kitchen", "SSE": "confidence, power, active work", "S": "rest, relaxation, fame (modern)",
    "SSW": "disposal, expenditure, toilets/discard", "SW": "relationships, skills, stability", "WSW": "study, concentration, education",
    "W": "gains, profits, maturity", "WNW": "detachment, release", "NW": "support, banking, guests, movement", "NNW": "attraction, detox",
}

# --------------------------------------------------------------------------------------------------------------------
# nakshatras
# --------------------------------------------------------------------------------------------------------------------
NAKSHATRAS = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha",
              "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula",
              "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"]
VIMSHOTTARI_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
VIMSHOTTARI_YEARS = {"Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7, "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17}
NAK_LORD = [VIMSHOTTARI_ORDER[i % 9] for i in range(27)]
# nakshatra temperament groups (Muhurta tradition)
NAK_GROUP = {}
for _n in ("Rohini", "Uttara Phalguni", "Uttara Ashadha", "Uttara Bhadrapada"):
    NAK_GROUP[_n] = "Dhruva (fixed)"
for _n in ("Mrigashira", "Revati", "Chitra", "Anuradha"):
    NAK_GROUP[_n] = "Mridu (soft)"
for _n in ("Ashwini", "Pushya", "Hasta"):
    NAK_GROUP[_n] = "Kshipra (swift)"
for _n in ("Punarvasu", "Swati", "Shravana", "Dhanishta", "Shatabhisha"):
    NAK_GROUP[_n] = "Chara (movable)"
for _n in ("Bharani", "Magha", "Purva Phalguni", "Purva Ashadha", "Purva Bhadrapada"):
    NAK_GROUP[_n] = "Ugra (fierce)"
for _n in ("Ardra", "Ashlesha", "Jyeshtha", "Mula"):
    NAK_GROUP[_n] = "Tikshna (sharp)"
NAK_GROUP["Krittika"] = "Mishra (mixed)"
NAK_GROUP["Vishakha"] = "Mishra (mixed)"
NAK_TIER = {}
for _n in NAKSHATRAS:
    g = NAK_GROUP[_n]
    NAK_TIER[_n] = "preferred" if g.startswith(("Dhruva", "Mridu")) else "acceptable" if g.startswith(("Kshipra", "Chara")) else "avoid"
NAK_TIER["Vishakha"] = "acceptable"  # Mishra, but not on the usual prohibited lists (Krittika is)

TARA_NAMES = {1: "Janma", 2: "Sampat", 3: "Vipat", 4: "Kshema", 5: "Pratyak", 6: "Sadhaka", 7: "Vadha", 8: "Mitra", 9: "Ati-mitra"}
TARA_GOOD = {2, 4, 6, 8, 9}
TARA_BAD = {3, 5, 7}

# name syllables (Chudakarma / naam-nakshatra), (syllable, pada). Regional variants exist; marked low confidence in tools.
NAME_SYLLABLES = {
    "Ashwini": ["Chu", "Che", "Cho", "La"], "Bharani": ["Li", "Lu", "Le", "Lo"], "Krittika": ["A", "I", "U", "E"],
    "Rohini": ["O", "Va", "Vi", "Vu"], "Mrigashira": ["Ve", "Vo", "Ka", "Ki"], "Ardra": ["Ku", "Gha", "Nga", "Chha"],
    "Punarvasu": ["Ke", "Ko", "Ha", "Hi"], "Pushya": ["Hu", "He", "Ho", "Da"], "Ashlesha": ["Di", "Du", "De", "Do"],
    "Magha": ["Ma", "Mi", "Mu", "Me"], "Purva Phalguni": ["Mo", "Ta", "Ti", "Tu"], "Uttara Phalguni": ["Te", "To", "Pa", "Pi"],
    "Hasta": ["Pu", "Sha", "Na", "Tha"], "Chitra": ["Pe", "Po", "Ra", "Ri"], "Swati": ["Ru", "Re", "Ro", "Ta"],
    "Vishakha": ["Ti", "Tu", "Te", "To"], "Anuradha": ["Na", "Ni", "Nu", "Ne"], "Jyeshtha": ["No", "Ya", "Yi", "Yu"],
    "Mula": ["Ye", "Yo", "Bha", "Bhi"], "Purva Ashadha": ["Bhu", "Dha", "Pha", "Dha"], "Uttara Ashadha": ["Bhe", "Bho", "Ja", "Ji"],
    "Shravana": ["Ju", "Je", "Jo", "Gha"], "Dhanishta": ["Ga", "Gi", "Gu", "Ge"], "Shatabhisha": ["Go", "Sa", "Si", "Su"],
    "Purva Bhadrapada": ["Se", "So", "Da", "Di"], "Uttara Bhadrapada": ["Du", "Tha", "Jha", "Na"], "Revati": ["De", "Do", "Cha", "Chi"],
}
NAME_SYLLABLE_VARIANTS = {"Shravana": ["Khi", "Khu", "Khe", "Kho"]}

# --------------------------------------------------------------------------------------------------------------------
# Ayadi
# --------------------------------------------------------------------------------------------------------------------
YONI_NAMES = {1: "Dhvaja", 2: "Dhuma", 3: "Simha", 4: "Shvana", 5: "Vrishabha", 6: "Khara", 7: "Gaja", 8: "Kaka"}
YONI_DIR = {1: "E", 2: "SE", 3: "S", 4: "SW", 5: "W", 6: "NW", 7: "N", 8: "NE"}  # traditional pairing, compass order from East
YONI_GOOD = {1, 3, 5, 7}
WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
WEEKDAY_LORD = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
TITHI_NAMES = ["Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi", "Saptami", "Ashtami", "Navami", "Dashami",
               "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi", "Purnima/Amavasya"]
RIKTA_TITHIS = {4, 9, 14}
HASTA_IN_FEET = 1.5  # common convention: 1 hasta = 24 angula ~ 1.5 ft (18 in, 45.72 cm). Regional hasta lengths differ.
UNIT_TO_HASTA = {"hasta": 1.0, "feet": 1.0 / 1.5, "ft": 1.0 / 1.5, "inch": 1.0 / 18.0, "inches": 1.0 / 18.0, "m": 1.0 / 0.4572,
                 "meter": 1.0 / 0.4572, "metre": 1.0 / 0.4572, "cm": 1.0 / 45.72, "angula": 1.0 / 24.0}

# --------------------------------------------------------------------------------------------------------------------
# muhurta month tiers
# --------------------------------------------------------------------------------------------------------------------
LUNAR_MONTHS_BY_SUN_SIGN = {11: "Chaitra", 0: "Vaishakha", 1: "Jyeshtha", 2: "Ashadha", 3: "Shravana", 4: "Bhadrapada", 5: "Ashwin",
                            6: "Kartika", 7: "Margashirsha", 8: "Pausha", 9: "Magha", 10: "Phalguna"}
MONTH_TIERS = {
    # griha pravesha (house-entry): Narada / Muhurta Chintamani core four; the Chaturmasya months are set aside; Pausha = Kharmas (Sun in Dhanu).
    "entry": {"preferred": ["Magha", "Phalguna", "Vaishakha", "Jyeshtha"],
              "disputed": ["Chaitra", "Margashirsha", "Kartika"],
              "avoid": ["Ashadha", "Shravana", "Bhadrapada", "Ashwin", "Pausha"]},
    # starting construction / bhumi pujan / shilanyasa: sources disagree widely; tiers reflect overlap, flagged as tradition-dependent.
    "foundation": {"preferred": ["Vaishakha", "Phalguna", "Margashirsha", "Magha"],
                   "disputed": ["Chaitra", "Jyeshtha", "Shravana", "Kartika", "Pausha", "Bhadrapada"],
                   "avoid": ["Ashadha", "Ashwin"]},
}
GOOD_WEEKDAYS = {1, 3, 4, 5}      # Mon Wed Thu Fri (index 0=Sunday)
OK_WEEKDAYS = {0}
BAD_WEEKDAYS = {2, 6}             # Tue Sat
GOOD_TITHI_NUMBERS = {2, 3, 5, 7, 10, 11, 13}
BAD_TITHI_NUMBERS = {4, 8, 9, 14}  # Rikta + Ashtami
KARANA_REPEATING = ["Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti (Bhadra)"]
KARANA_FIXED = {0: "Kimstughna", 57: "Shakuni", 58: "Chatushpada", 59: "Naga"}
# Rahu Kala segment (1-based eighth of the day) by weekday index 0=Sunday
RAHU_KALA_SEGMENT = {0: 8, 1: 2, 2: 7, 3: 5, 4: 6, 5: 4, 6: 3}
# Rahu mukha (traditional, sources differ): corner where Rahu's head lies by the Sun's sidereal sign group; dig-start corner follows
RAHU_MUKHA = {
    "Simha-Kanya-Tula": {"signs": [4, 5, 6], "rahu_head": "NE", "start_dig": "SE"},
    "Vrischika-Dhanu-Makara": {"signs": [7, 8, 9], "rahu_head": "NW", "start_dig": "NE"},
    "Kumbha-Meena-Mesha": {"signs": [10, 11, 0], "rahu_head": "SW", "start_dig": "NW"},
    "Vrishabha-Mithuna-Karka": {"signs": [1, 2, 3], "rahu_head": "SE", "start_dig": "SW"},
}
