"""Lal Kitab knowledge entries: history, glossary, concepts, remedies philosophy, sources, limits. Pure data."""
from __future__ import annotations

HISTORY = {
    "summary": ("Lal Kitab ('Red Book') is a Punjabi/Urdu-language system of astrology and palmistry whose present text is attributed to Pt. Roop Chand Joshi "
                "(1898-1982) of Pharwala, Jalandhar district, an accounts officer in the Defence Accounts service. It is written in Urdu and "
                "is known for fixed-sign houses, its own friend/enemy table and cheap, practical remedies (upay/totke) instead of gemstones or long rituals."),
    "volumes": [
        {"year": 1939, "title": "Lal Kitab ke Farman", "pages": 383},
        {"year": 1940, "title": "Lal Kitab ke Armaan", "pages": 280},
        {"year": 1941, "title": "Gutka (Ilm-e Samudrik ki Lal Kitab, third part)", "pages": 428},
        {"year": 1942, "title": "Lal Kitab ke Farman (Tarmeem Shuda)", "pages": 384},
        {"year": 1952, "title": "Ilm-e Samudrik ki Buniyad par ki Lal Kitab (the 1952 edition, usually treated as the most complete)", "pages": 1173},
    ],
    "publication": "The first four volumes were issued through Girdhari Lal Sharma (described as a cousin of the author); a 1941 volume is on the Internet Archive.",
    "disputes": [
        "Authorship is debated: some credit Roop Chand Joshi only as author of the present version, and some traditions attribute the original verses to older or mythical figures.",
        "The five volumes differ in content and wording; modern books (e.g. U.C. Mahajan 2004, R.S. Chillar 2004) are interpretations and rearrangements, not the original.",
    ],
    "tier": "B",
}

# term -> definition (kept short; marked with where it was read)
GLOSSARY = {
    "teva": "The chart in Lal Kitab usage (also kundli). Houses carry fixed signs (house 1 = Aries ... house 12 = Pisces), so a planet's HOUSE matters, not its sign.",
    "kaal purush": "The fixed-sign template: Aries is always house 1, so the lord of house 1 is Mars, house 2 Venus, 3 Mercury, 4 Moon, 5 Sun, 6 Mercury, 7 Venus, 8 Mars, 9 Jupiter, 10 Saturn, 11 Saturn, 12 Jupiter.",
    "pakka ghar": "'Permanent house': the house where a planet is at home regardless of sign (Sun 1, Moon 4, Mars 3/8, Mercury 7, Jupiter 2/5/9/11, Venus 7, Saturn 8/10, Rahu 12, Ketu 6). Sources vary in places.",
    "rin": "'Debt'. A diagnostic pattern, in the book's view an obligation left in the family line, not a punishment; nine are listed and remedies are usually collective.",
    "soya hua grah": "Sleeping planet: a planet whose aspected house is empty and so does not deliver its full results until awakened by age, event or remedy.",
    "soya ghar": "Sleeping house: an empty house awakened by the planet assigned to it (1 Mars, 2 Moon, 3 Mercury, 4 Moon, 5 Sun, 6 Rahu, 7 Venus, 8 Moon, 9 Jupiter, 10 Saturn, 11 Jupiter, 12 Ketu).",
    "masnui grah": "'Artificial planet': two planets in one house are said to bring the nature of a third planet in addition to their own results.",
    "grahphal": "'Fruit of the planet': results taken as fixed by the planet's placement; remedies are said not to change these.",
    "rashiphal": "'Fruit of the sign': modifiable results. Lesson 6 states that Lal Kitab remedies work only on rashiphal planets.",
    "nabalig teva": "'Minor' chart: houses 1, 4, 7 and 10 all empty (a minor teva if they hold only Rahu, Ketu or Saturn), read as a late-developing chart.",
    "upay / totka": "A Lal Kitab remedy: low-cost act such as charity, feeding animals, floating an offering in flowing water, or keeping an item. Not a medical or financial treatment.",
    "nek / bad": "'Good' or 'bad' behaviour of a planet in a given chart (e.g. Mangal Nek vs Mangal Bad), decided by its house, company and friendship.",
    "varshphal": "Lal Kitab annual chart: not cast from the sky but made by moving the birth teva's planets by a fixed 120-row table, one arrangement per year of age (the table is NOT bundled here).",
    "35-year cycle": "Fixed order of planetary periods totalling 35 years (Saturn 6, Rahu 6, Ketu 3, Jupiter 6, Sun 2, Moon 1, Venus 3, Mars 6, Mercury 2) repeating through life.",
    "dhoka grah": "'Deceptive planet' in the annual chart: one that drops into a weak or enemy house in a given year (term seen in aggregator pages; rules not verified here).",
    "qayam grah": "Term for an established planet; per Lesson 9 an exalted, qayam or nek planet or a 'kismat grah' never runs a special mahadasha. Only mentioned in passing in the sources read.",
    "drishti": "Aspect. In Lal Kitab aspects belong to houses (e.g. 1 -> 7 full, 4 -> 10 full), not to planets; both houses must hold planets for it to act.",
}

CONCEPTS = {
    "teva": {"title": "How the Lal Kitab teva is read",
             "body": ["Cast the ordinary sidereal chart, count each planet's house from the ascendant (whole-sign), then relabel the houses with the fixed signs: house 1 = Aries ... house 12 = Pisces.",
                      "From then on a planet is judged by the HOUSE it occupies, by who else sits in that house, and by who owns the house in the Kaal Purush frame.",
                      "This server uses Lahiri (Chitrapaksha) sidereal and the mean node by default; Lal Kitab itself does not name an ayanamsa, so the choice is an option."],
             "tier": "B"},
    "dignity": {"title": "Planet dignity in a house",
                "body": ["Best: pakka ghar, then exaltation house, then own (Kaal Purush) house, then a friend's house.",
                         "Weak: house of debilitation, or a house owned by an enemy planet.",
                         "astrosage principle: a planet in an enemy house, or that is not in its pakka ghar while an enemy sits there, spoils what that house gives."],
                "tier": "B"},
    "sleeping": {"title": "Sleeping planets and houses",
                 "body": ["A planet sleeps if the house it aspects is empty. A house sleeps while empty and not awakened.",
                          "Planets wake by their own cycle age, by a transit/event, or by establishing the awakening planet's items (see soya ghar).",
                          "Coverage here is partial: only the aspect rows read in sources are evaluated, the rest are reported as unevaluated."],
                 "tier": "B"},
    "remedies": {"title": "Remedy philosophy",
                 "body": ["Remedies (upay) are cheap acts tied to a planet: charity, feeding animals, floating offerings in flowing water, keeping a metal piece, serving a relative linked to the planet.",
                          "Lesson 6: remedies act on rashiphal (modifiable) results only. Lal Kitab says to treat the planet that is weak or troubling in the teva, and a remedy for the wrong planet can backfire.",
                          "Many remedies are small symbolic acts; none are claimed here to change health, money or legal outcomes."],
                 "tier": "B"},
    "varshphal": {"title": "Annual chart and age cycles",
                  "body": ["The varshphal comes from the book's fixed 120-row table, so it depends only on the birth teva and age, not on the sky.",
                           "Pages that say every planet simply advances one house per year contradict their own worked examples and are not used.",
                           "This server therefore ships the 35-year cycle and fruition ages but NOT the annual chart."],
                  "tier": "B/V"},
}

# Remedy themes per planet. origin: 'read' = seen in a source opened for this build; 'recalled' = standard folk theme not re-read
REMEDY_THEMES = {
    "Sun": [("Do not accept free gifts / charity from others", "read"), ("Float a copper coin in flowing water", "read"), ("Offer wheat or jaggery to monkeys", "read")],
    "Moon": [("Serve and respect the mother", "recalled"), ("Keep water/milk charity out of the problem window the sources warn about (Moon in 6: no milk charity)", "read"), ("Silver item kept with you", "recalled")],
    "Mars": [("Fast on Tuesdays", "read"), ("Float red lentils (masoor dal) in flowing water", "read"), ("Help brothers and siblings", "read")],
    "Mercury": [("Gift green bangles or clothes", "read"), ("Float a holed copper coin in flowing water", "read"), ("Respect sisters, daughters, aunts", "recalled")],
    "Jupiter": [("Serve elders, teachers, priests", "recalled"), ("Saffron tilak", "recalled"), ("Do not build a temple/idol room inside the house if Jupiter is in 7 (a cautionary rule)", "read")],
    "Venus": [("Worship Lakshmi", "read"), ("Use perfume", "read"), ("Cow-related charity (fodder)", "read")],
    "Saturn": [("Serve labourers and the poor", "recalled"), ("Mustard-oil charity", "recalled"), ("Feed crows", "recalled")],
    "Rahu": [("Donate radish", "read"), ("Keep a small square piece of silver", "read"), ("Bathe in a holy river", "read")],
    "Ketu": [("Feed dogs", "read"), ("Respect sons/nephews", "recalled"), ("Blanket charity", "recalled")],
}
REMEDY_DISCLAIMER = ("Traditional cultural practices. No evidence that they change health, money, legal or relationship outcomes. Never replace medical, financial or legal advice, "
                     "and never harm or distress an animal or a person as part of a remedy.")

SOURCES = [
    {"id": "wiki-lk", "title": "Wikipedia: Lal Kitab / Roop Chand Joshi", "tier": "B", "used_for": "volumes, dates, author"},
    {"id": "saptarishi-mrb", "title": "Saptarishis: The Mystic Red Book (editions)", "tier": "C", "used_for": "edition history, authorship note"},
    {"id": "astrosage-lk", "title": "AstroSage Lal Kitab e-book: general principles, twelve houses, debts", "tier": "B", "used_for": "principles, Pitru rin, pakka/own-house rules"},
    {"id": "astrobix", "title": "Astrobix Lal Kitab blog + debts article", "tier": "C", "used_for": "pakka ghar, planet relations, banavati grah, rin variants"},
    {"id": "onlinejyotish-l2", "title": "OnlineJyotish Lal Kitab Lesson 2 (friendship, masnui)", "tier": "B", "used_for": "friend/enemy table, masnui table"},
    {"id": "onlinejyotish-l4", "title": "OnlineJyotish Lesson 4 (drishti)", "tier": "B", "used_for": "house-based aspects (partial)"},
    {"id": "onlinejyotish-l6", "title": "OnlineJyotish Lesson 6 (sleeping planets, grahphal vs rashiphal)", "tier": "B", "used_for": "sleeping rules, awakening planets, fruition ages"},
    {"id": "onlinejyotish-l9", "title": "OnlineJyotish Lesson 9 (varshphal, 35-year cycle)", "tier": "B", "used_for": "35-year cycle, 120-row varshphal note"},
    {"id": "onlinejyotish-l10", "title": "OnlineJyotish Lesson 10 (planets in houses)", "tier": "B", "used_for": "debilitated/exalted houses incl. Rahu/Ketu"},
    {"id": "astromitra", "title": "Astromitra Lal Kitab pages (rin, varshphal, dasha)", "tier": "C", "used_for": "nine-debt list and mechanism; cycle cross-check"},
    {"id": "instaastro-astropush", "title": "InstaAstro and AstroPush debt pages", "tier": "C", "used_for": "rin conditions cross-check, nabalig teva, example remedies"},
    {"id": "books", "title": "Book listings (U.C. Mahajan 2004; R.S. Chillar 2004; Sarajit Poddar, Introduction to Lalkitab)", "tier": "B", "used_for": "bibliography and chapter structure only; the books were not read"},
]

LIMITS = [
    "None of the rules were checked against the Urdu originals; they come from modern compilations that sometimes disagree (variants are listed).",
    "The annual chart (varshphal) is NOT implemented: it needs the book's 120-row table, which could not be obtained.",
    "The house-to-house drishti table is only partial; sleeping-planet checks cover only documented rows.",
    "Rin and masnui results are pattern matches, not findings about anyone's family, past or future. No predictions, no medical/legal/financial advice.",
    "Lal Kitab does not state an ayanamsa; Lahiri is the default here and the Ascendant depends on exact birth time.",
]
