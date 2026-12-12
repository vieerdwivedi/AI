"""Gemstones (ratna) in Jyotiṣa remedies: the traditional mapping, modern gemology facts, treatments, and buying safety.

The planet-gem mapping is the standard navaratna scheme. Wearing rules (finger, metal, weight, day) vary widely by author and are recorded as
variants, not prescriptions. Physical data (Mohs hardness, mineral) are standard gemology.
"""

GEMS = [
    {"id": "ruby", "name": "Ruby", "sanskrit": "Māṇikya (also Padmarāga in older texts)", "graha": "surya", "mineral": "corundum (red variety)", "mohs": "9",
     "organic": False, "uparatna": ["red spinel", "red garnet"], "uparatna_verification": "secondary_online",
     "treatments": ["heat treatment is routine", "glass (lead-glass) fracture filling", "beryllium/lattice diffusion"],
     "traditional_notes": "Listed first in the navaratna. Brihat Saṃhitā and Garuḍa Purāṇa are cited for its qualities; flawed stones are said to harm.",
     "modern_notes": "GIA advises assuming a ruby is heated unless a lab report says otherwise, and that glass-filled rubies are worth far less.",
     "sources": ["gia_ruby", "gia_treatment", "navratan_blog", "brihat_samhita"]},
    {"id": "pearl", "name": "Pearl", "sanskrit": "Muktā", "graha": "candra", "mineral": "organic (calcium carbonate and conchiolin)", "mohs": "about 2.5-4.5",
     "organic": True, "uparatna": ["moonstone"], "uparatna_verification": "modern_convention",
     "treatments": ["most pearls sold are cultured", "bleaching/dyeing/polishing are common", "imitations (glass/plastic beads) are widespread"],
     "traditional_notes": "Brihat Saṃhitā is cited for pearl lore; Persian Gulf pearls are called the best in one seller's summary of it.",
     "modern_notes": "Soft and easily damaged by acids, perfume and abrasion.",
     "sources": ["brihat_samhita", "garuda_ratna"]},
    {"id": "red_coral", "name": "Red coral", "sanskrit": "Pravāla", "graha": "mangala", "mineral": "organic (calcium carbonate skeleton of marine coral)", "mohs": "about 3.5",
     "organic": True, "uparatna": ["red carnelian"], "uparatna_verification": "secondary_online",
     "treatments": ["dyeing of pale coral", "bamboo-coral and plastic imitations"],
     "traditional_notes": "Mars' stone in the navaratna scheme.",
     "modern_notes": "A marine organism: ask about legal and sustainable sourcing before buying.",
     "sources": ["garuda_ratna", "skyjems"]},
    {"id": "emerald", "name": "Emerald", "sanskrit": "Marakata", "graha": "budha", "mineral": "beryl (green variety)", "mohs": "7.5-8",
     "organic": False, "uparatna": ["peridot", "green tourmaline"], "uparatna_verification": "modern_convention",
     "treatments": ["oil or resin filling of fractures is very common", "dyeing", "synthetic and glass imitations"],
     "traditional_notes": "Marakata is described in Garuḍa Purāṇa's gem section.",
     "modern_notes": "Emerald is described as the most fracture-filled of the major gems; filling can fade and needs special care.",
     "sources": ["lotus_gemology", "garuda_ratna", "ftc_gems"]},
    {"id": "yellow_sapphire", "name": "Yellow sapphire", "sanskrit": "Puṣparāga", "graha": "guru", "mineral": "corundum (yellow variety)", "mohs": "9",
     "organic": False, "uparatna": ["yellow topaz", "citrine"], "uparatna_verification": "modern_convention",
     "treatments": ["heat treatment is routine", "beryllium diffusion has been sold as 'heat-treated'"],
     "traditional_notes": "Jupiter's stone. Garuḍa Purāṇa verse names puṣparāga among the gems.",
     "modern_notes": "Disclosure matters: the beryllium-diffusion scandal of the early 2000s involved sapphires sold as only heat-treated.",
     "sources": ["gia_treatment", "gemguide_treatments", "garuda_ratna"]},
    {"id": "diamond", "name": "Diamond", "sanskrit": "Vajra", "graha": "sukra", "mineral": "diamond (carbon)", "mohs": "10",
     "organic": False, "uparatna": ["white zircon", "white sapphire", "opal"], "uparatna_verification": "modern_convention",
     "treatments": ["fracture filling with high-lead glass", "laser drilling", "HPHT/irradiation colour change", "lab-grown stones"],
     "traditional_notes": "Vajra heads the Garuḍa Purāṇa gem list quoted online.",
     "modern_notes": "Lab-grown diamonds are chemically diamond; ask for a lab report that states treatment and origin (natural vs lab-grown).",
     "sources": ["gia_treatment", "garuda_ratna"]},
    {"id": "blue_sapphire", "name": "Blue sapphire", "sanskrit": "Indranīla (Nīlam)", "graha": "sani", "mineral": "corundum (blue variety)", "mohs": "9",
     "organic": False, "uparatna": ["iolite", "lapis lazuli", "amethyst"], "uparatna_verification": "secondary_online",
     "treatments": ["heat treatment is routine", "beryllium diffusion", "glass filling", "dyed or backed pale stones"],
     "traditional_notes": "Saturn's stone, treated by the tradition itself as the most potent of the nine; seller pages routinely say to consult a chart reading first.",
     "modern_notes": "Sapphires are described as 95% treated in some way by one trade source; request a lab report.",
     "sources": ["gia_treatment", "lotus_gemology", "navratan_blog", "ishvaram"]},
    {"id": "hessonite", "name": "Hessonite garnet", "sanskrit": "Gomeda", "graha": "rahu", "mineral": "grossular garnet (cinnamon-orange)", "mohs": "6.5-7.5",
     "organic": False, "uparatna": ["orange zircon", "orange-brown garnet"], "uparatna_verification": "modern_convention",
     "treatments": ["colour enhancement is reported", "confusion with other garnets and glass"],
     "traditional_notes": "Rahu's stone in the navaratna scheme.",
     "modern_notes": "Often sold under the trade name 'gomed'; a lab report identifies the species.",
     "sources": ["navratan_blog", "ishvaram"]},
    {"id": "cats_eye", "name": "Cat's-eye chrysoberyl", "sanskrit": "Vaiḍūrya", "graha": "ketu", "mineral": "chrysoberyl (chatoyant)", "mohs": "8.5",
     "organic": False, "uparatna": ["tiger's eye (quartz)"], "uparatna_verification": "modern_convention",
     "treatments": ["quartz 'cat's-eye' is often sold under the same name", "glass and fibre-optic imitations"],
     "traditional_notes": "Vaiḍūrya appears in the Garuḍa Purāṇa gem verse quoted online.",
     "modern_notes": "Only chrysoberyl may legitimately be sold as 'cat's-eye' in trade nomenclature; other stones need the mineral name first.",
     "sources": ["garuda_ratna", "navratan_blog"]},
]
GEM_BY_ID = {g["id"]: g for g in GEMS}
GEM_BY_GRAHA = {g["graha"]: g for g in GEMS}

# Disputes about gems that the server reports rather than resolves.
GEM_DEBATES = [
    {"id": "does-bphs-prescribe-gems", "question": "Does BPHS prescribe wearing gemstones as remedies?",
     "positions": [
         {"view": "No: Parāśara's remedial chapters stress worship of each graha's deity (via the avatāra), mantra, dāna and homa; gem prescriptions come from the ratna-śāstra literature (Bṛhat Saṃhitā, Garuḍa and Agni Purāṇas).", "sources": ["dipika_za"], "weight": "one author's argument; widely repeated"},
         {"view": "Yes or in effect: modern Parāśarī practice treats ratna as one of five or six standard remedies alongside mantra, yantra, dāna and worship.", "sources": ["eyeofvedas_note", "navratan_blog"], "weight": "common practice, not a textual proof"},
     ],
     "assessment": "The full BPHS remedial chapters were not readable online here, so this build cannot settle it. What can be said: gem-wearing has a large independent textual tradition (ratna-śāstra), and BPHS's own remedial vocabulary is dominated by worship, mantra, dāna and homa."},
    {"id": "which-planets-gems", "question": "Should a gem be worn for a weak planet, a strong one, or a malefic one?",
     "positions": [
         {"view": "Wear the gem of a well-placed benefic to strengthen it; the gem of a strongly malefic planet is generally avoided because it is believed to amplify harm.", "sources": ["skyjems"], "weight": "one encyclopedia-style seller page"},
         {"view": "Some astrologers prescribe gems for lords of trine or angle houses regardless of natural benefic/malefic status; others prefer mantra and dāna for malefics.", "sources": [], "weight": "recalled; varies by school"},
     ],
     "assessment": "No single rule. Because gem advice is chart-specific in the tradition's own terms, a generic planet-to-gem table (or 'your birth month gem') is not the classical method."},
    {"id": "natural-flawless-vs-treated", "question": "The classics prize natural, flawless gems; the market is full of treated ones. What follows?",
     "positions": [
         {"view": "Classical sources quoted online say flawless natural gems bring good fortune and flawed or used ones the opposite.", "sources": ["garuda_ratna", "navratan_blog", "skyjems"], "weight": "secondary summaries of Garuḍa Purāṇa and Bṛhat Saṃhitā"},
         {"view": "Gemologists say almost all rubies and sapphires on the market are heat-treated and that disclosure, not treatment as such, is the issue.", "sources": ["lotus_gemology", "gia_ruby", "gemguide_treatments"], "weight": "lab and trade sources"},
     ],
     "assessment": "A buyer who accepts the classical premise should insist on written treatment disclosure and an independent lab report; a buyer who does not accept it still needs the report to avoid overpaying. Either way the practical advice is the same."},
]

# Variants for how stones are worn. Recorded as conventions only.
WEARING_CONVENTIONS = {
    "day": "Start on the planet's weekday (universal convention). Rahu/Ketu stones: Saturday or the node's popular day.",
    "metal": "Gold, silver, copper, panchadhātu or iron appear in different lists; there is no single classical rule found in this build.",
    "finger": "Index, middle, ring or little finger are all prescribed by different authors; skin contact (open-back setting) is commonly stressed.",
    "weight": "Quoted in 'ratti' (about 0.9-1.0 carat) with rules of thumb that differ widely; no classical consensus was found. Do not treat any weight rule as authoritative.",
    "trial": "Many practitioners advise a short trial of the stone before committing, especially for Saturn's and the nodes' stones; this is a convention, not a tested protocol.",
    "verification": "modern_convention",
}

# Buying-safety checklist: grounded in GIA/FTC advice, independent of any astrological belief.
BUYING_CHECKLIST = [
    {"step": "Do not buy under time pressure or fear.", "why": "A remedy that must be bought 'today or the danger grows' is a sales tactic, not a tradition (see get_red_flags).", "source": "jagannathhora"},
    {"step": "Ask in writing whether the stone is natural or lab-grown, and what treatments it has had.", "why": "Heat, glass-filling, dyeing and diffusion all change value; a filled fracture is still there.", "source": "gia_ruby"},
    {"step": "For an expensive stone, get an independent laboratory report (e.g. GIA, SSEF, AGL, Gübelin, GRS).", "why": "Reports state identity, treatment and sometimes origin; Lotus Gemology advises assuming heat treatment without one.", "source": "lotus_gemology"},
    {"step": "Check the stone's species by name (hessonite is a garnet; cat's-eye is chrysoberyl; 'pukhraj' may be topaz or sapphire).", "why": "Trade names such as gomed or pukhraj do not tell you the mineral.", "source": "navratan_blog"},
    {"step": "Know the care limits: pearls and coral are soft; filled emeralds and rubies can be damaged by heat or ultrasonic cleaning.", "why": "Treatments can create special care requirements that sellers should disclose.", "source": "ftc_gems"},
    {"step": "Prefer a cheaper practice first if your tradition allows it.", "why": "Mantra, dāna and conduct remedies cost little; the tradition itself lists gems as one remedy among several.", "source": "onlinejyotish"},
    {"step": "Keep the receipt and a return policy; be wary of 'certificates' issued by the seller itself.", "why": "A seller-issued certificate is not an independent lab report.", "source": "gia_ruby"},
    {"step": "Never stop or delay medical treatment because of a stone or any other remedy.", "why": "Gemstones are not medical treatment (the Drugs and Magic Remedies Act in India restricts advertising of such claims).", "source": "dmr_act_1954"},
]
