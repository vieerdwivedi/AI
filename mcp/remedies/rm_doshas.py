"""Popular 'doshas' (afflictions) that remedies are prescribed for: how each is defined, where the definition is disputed, what cancels it,
what is traditionally prescribed, and how strong the classical basis is. The rules here are the ones the engine's `evaluate_dosha` can test
against positions the USER supplies; the server has no ephemeris and never computes a chart.
"""

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGN_ALIASES = {
    "mesha": 1, "vrishabha": 2, "vrsabha": 2, "mithuna": 3, "karka": 4, "karkata": 4, "simha": 5, "kanya": 6, "tula": 7, "vrishchika": 8, "vrscika": 8,
    "dhanu": 9, "makara": 10, "kumbha": 11, "meena": 12, "mina": 12,
}

# Mangal (Kuja) dosha: the house sets. The extended set (with the 2nd house) is the one popular sites use; the strict set is the older/regional one.
MANGAL_HOUSES_EXTENDED = {1, 2, 4, 7, 8, 12}
MANGAL_HOUSES_STRICT = {1, 4, 7, 8, 12}
MARS_OWN_OR_EXALTED_SIGNS = {1, 8, 10}  # Aries, Scorpio (own), Capricorn (exalted)

# Twelve named Kala-sarpa types, named by the house of Rahu (a modern convention).
KALA_SARPA_TYPES = {
    1: "Anantha", 2: "Kulika", 3: "Vasuki", 4: "Shankhapala", 5: "Padma", 6: "Mahapadma",
    7: "Takshaka", 8: "Karkotaka", 9: "Shankhachuda", 10: "Ghataka", 11: "Vishadhara", 12: "Sheshanaga",
}

DOSHAS = [
    {
        "id": "mangala-dosha", "name": "Maṅgala (Kuja) doṣa / Maṅglik", "devanagari": "मंगल दोष", "aliases": ["manglik", "kuja dosha", "mangal dosh", "bhauma dosha", "kuja"],
        "graha": "mangala", "evaluable": True,
        "rule": "Mars occupies the 1st, 2nd, 4th, 7th, 8th or 12th house counted from the Lagna, from the Moon or from Venus (the common popular rule).",
        "rule_variants": ["Older or regional lists omit the 2nd house (1, 4, 7, 8, 12). [recalled_standard]",
                          "Some authorities count from the Lagna only; others add the Moon, and a further group Venus. The more references used, the more charts qualify."],
        "classical_basis": "Described by practitioner sources as having clear Parāśarī references (unlike Kāla-sarpa). The verses themselves were not checked here.",
        "classical_basis_confidence": "medium",
        "cancellations": ["Both partners have the dosha (listed as a recognised cancellation by the sources seen).",
                          "Mars in its own sign (Aries, Scorpio) or exalted sign (Capricorn). [recalled_standard; evaluate_dosha tests this one]",
                          "Aspect or conjunction of benefics such as Jupiter, and several house/sign-specific exceptions. [recalled_standard]",
                          "One source counts more than thirteen documented cancellation rules, so a finding of 'dosha' without testing them is incomplete."],
        "remedies": {"mantra_stotra": ["Mars bīja mantra 108 times on Tuesdays, popularly in a 40-day cycle before marriage (ishvaram.com calls this 'classical'; it is a popular prescription, not one traced to a verse here)",
                                       "Hanumān Chālīsā on Tuesdays (108 times in one popular list)"],
                     "dana": ["red lentils (masoor dal) on Tuesday"], "gem": ["red coral, 'after chart analysis' (the same sources add this caveat)"],
                     "temple": ["Vaitheeswaran Kōvil; Maṅgalanātha temple at Ujjain (recalled, popular)"]},
        "cautions": ["The label can affect a person's marriage prospects in some communities, and the people most affected are often women. A rule-based finding is not a reason to end or delay a relationship or marriage.",
                     "Check the rule, the cancellations and the chart-wide picture before doing anything costly, and do not accept a diagnosis made from a name or a phone call."],
        "sources": ["ishvaram", "vedicbirth", "jagannathhora"], "verification": "secondary_online",
    },
    {
        "id": "kala-sarpa-dosha", "name": "Kāla-sarpa doṣa (yoga)", "devanagari": "काल सर्प दोष", "aliases": ["kaal sarp", "kalsarp", "kalasarpa", "kala sarpa yoga"],
        "graha": "rahu", "evaluable": True,
        "rule": "All seven classical planets (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn) lie within the half of the zodiac between Rahu and Ketu.",
        "rule_variants": ["Direction: some count only planets lying from Rahu forward to Ketu, others either half. [recalled_standard]",
                          "Strictness: some accept a planet just outside the axis or the Lagna outside the span as 'partial'; others require a clean containment.",
                          "Twelve named types by the house of Rahu (Anantha, Kulika, Vāsuki, Śaṅkhapāla, Padma, Mahāpadma, Takṣaka, Karkoṭaka, Śaṅkhacūḍa, Ghātaka, Viṣadhara, Śeṣanāga). [modern_convention]"],
        "classical_basis": "Weak: sources seen say its classical scriptural basis differs from, and is weaker than, doshas such as Maṅgala that have clear Parāśarī references. BPHS has no obvious rule under this name in the lists seen here. It is widely taught in modern practice.",
        "classical_basis_confidence": "low",
        "cancellations": ["A strong Jupiter or a well-placed dosha lord is cited as cancelling it.", "At least seven cancellation conditions are said to be documented; a finding without testing them is incomplete."],
        "remedies": {"mantra_stotra": ["Mahāmṛtyuñjaya mantra", "Śiva worship (Śiva is the lord of the serpents in the popular rite)"],
                     "puja": ["Kāla-sarpa pūjā at Trimbakeshwar (the most commonly named site)", "Nāga-pañcamī observance"],
                     "dana": ["donations on Saturday or Nāga-pañcamī; varies by lineage"]},
        "cautions": ["One source tells practitioners to do the puja only after confirming that all seven planets sit within the axis; many people are told they have it when they do not.",
                     "This dosha is a frequent vehicle for expensive pūjā packages. See get_red_flags."],
        "sources": ["ishvaram", "vedicbirth", "jagannathhora"], "verification": "secondary_online",
    },
    {
        "id": "sade-sati", "name": "Sāḍhe-sātī and Dhaiyā (Kaṇṭaka Śani)", "devanagari": "साढ़े साती", "aliases": ["sadesati", "sade sati", "saadhe saati", "dhaiya", "kantaka shani", "ashtama shani", "small panoti"],
        "graha": "sani", "evaluable": True,
        "rule": "Sāḍhe-sātī: Saturn transits the 12th, 1st and 2nd signs from the natal Moon sign, about seven and a half years in all (roughly two and a half years per sign). Dhaiyā: Saturn in the 4th or 8th sign from the Moon, about two and a half years each.",
        "rule_variants": ["Saturn can retrograde back into a sign, so the period can be split in two stretches. [recalled_standard]",
                          "Some authorities start the count from the degree of the Moon rather than the sign."],
        "classical_basis": "A transit (gocara) rule measured from the Moon; the label 'Sāḍhe-sātī' is a popular term. The transit principle is classical; the fixed 7.5-year packaging is the popular formulation.",
        "classical_basis_confidence": "medium",
        "context": "Saturn's cycle takes roughly 29.5 years, so any given Moon sign is under Sāḍhe-sātī about one-quarter of the time. It happens to everyone once or twice in a lifetime; it is not a rare omen.",
        "cancellations": ["Strength of the natal Saturn and the Moon, and the running dasha, are said to modify the result; no single cancellation rule was found."],
        "remedies": {"mantra_stotra": ["Hanumān Chālīsā on Tuesdays and Saturdays (the best known; the Hanumān-Śani link is Purāṇic/folk)", "Śani bīja mantra", "Daśaratha's Śani stotra on Saturdays", "Mahāmṛtyuñjaya mantra in severe periods (popular)"],
                     "dana": ["black sesame, mustard oil and urad dal on Saturdays"], "conduct": ["service to elders, workers and the poor; honest dealings: the most consistently listed Saturn remedy"],
                     "gem": ["blue sapphire only after chart analysis (the tradition's own caution; do not buy under pressure)"]},
        "cautions": ["The period is long and the label is frightening; avoid attributing every setback to it.", "If fear, low mood or anxiety become strong, speak to a doctor or counsellor; a remedy is not a substitute."],
        "sources": ["ishvaram", "outlook_hanuman", "astroyogi"], "verification": "secondary_online",
    },
    {
        "id": "pitra-dosha", "name": "Pitṛ doṣa", "devanagari": "पितृ दोष", "aliases": ["pitra dosh", "pitru dosha", "ancestral dosha", "pitr shapa"],
        "graha": "surya", "evaluable": False,
        "rule": "Defined variously: the Sun (or Moon) conjunct Rahu or Ketu, or an affliction to the 9th house or its lord, read as 'ancestral karmic debt via the Sun'. There is no single agreed rule.",
        "rule_variants": ["Different practitioners use different house/planet combinations. [recalled_standard]"],
        "classical_basis": "BPHS's chapter on curses of past births lists a father's curse (pitṛ-śāpa) among causes of obstruction to children; the modern 'Pitra dosha' formulations are broader. The verses were not read here.",
        "classical_basis_confidence": "low",
        "cancellations": ["No standard list found in the sources seen."],
        "remedies": {"pitru_karma": ["śrāddha and tarpaṇa during Pitṛ-pakṣa and on Amāvasyā", "Nārāyaṇa-bali / Nāgabali at Trimbakeshwar or Gayā (recalled, popular)"],
                     "mantra_stotra": ["Sun mantra and specific Pitra-dosha mantras on Amāvasyā (popular lists)"]},
        "cautions": ["Do not take on debt for a ritual. Memorial rites are meaningful to many families for their own sake; they need no astrological label."],
        "sources": ["ishvaram", "yajnavalkya", "bphs"], "verification": "secondary_online",
    },
    {
        "id": "guru-chandala", "name": "Guru-Cāṇḍāla yoga", "devanagari": "गुरु चांडाल योग", "aliases": ["guru chandal", "jupiter rahu conjunction"],
        "graha": "guru", "evaluable": True,
        "rule": "Jupiter conjunct Rahu (same sign in the simple version; some authorities require a closer orb).",
        "rule_variants": ["Orb requirement varies; some also count Jupiter-Ketu or mutual aspect. [recalled_standard]"],
        "classical_basis": "Listed among the six commonly evaluated doshas in popular sources; no BPHS verse was verified here.",
        "classical_basis_confidence": "low",
        "cancellations": ["Not found in the sources seen."],
        "remedies": {"mantra_stotra": ["Jupiter mantra together with Rahu mantra (popular)", "Bṛhaspati yantra worship on Thursdays (popular)"], "dana": ["turmeric, chana dal, yellow cloth on Thursday"]},
        "cautions": ["The name sounds severe; it describes a planetary combination, not a judgement on a person's character or teachers."],
        "sources": ["ishvaram", "vedicbirth"], "verification": "secondary_online",
    },
    {
        "id": "grahan-dosha", "name": "Grahaṇa doṣa (eclipse combination)", "devanagari": "ग्रहण दोष", "aliases": ["grahan dosh", "eclipse dosha", "surya grahan yoga", "chandra grahan yoga"],
        "graha": "rahu", "evaluable": True,
        "rule": "The Sun or the Moon conjunct Rahu or Ketu (same sign in the simple version).",
        "rule_variants": ["Orb requirement varies. [recalled_standard]"],
        "classical_basis": "Listed among the six commonly evaluated doshas in popular sources; no BPHS verse was verified here.",
        "classical_basis_confidence": "low",
        "cancellations": ["Not found in the sources seen."],
        "remedies": {"mantra_stotra": ["Sun or Moon mantras as relevant", "Śiva worship (popular)"], "dana": ["as for the luminary involved"]},
        "cautions": ["Birth during an actual eclipse is a separate BPHS category (see get_birth_shanti); this label is about a chart combination."],
        "sources": ["vedicbirth", "ishvaram"], "verification": "secondary_online",
    },
]
DOSHA_BY_ID = {d["id"]: d for d in DOSHAS}
