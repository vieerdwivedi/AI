"""The nine grahas and their remedy attributes.

Every attribute family carries a source id (see rm_sources.py) and a verification tag:
  verified_online   = text/figure seen on a page opened while building this server
  secondary_online  = seen on practitioner/commercial pages; consistent but not primary
  recalled_standard = widely attested standard tradition, not re-checked during the build
  modern_convention = modern or commercial convention with no classical anchor found
"""

VERIFICATION_LEVELS = ["verified_online", "secondary_online", "recalled_standard", "modern_convention"]

GRAHA_ORDER = ["surya", "candra", "mangala", "budha", "guru", "sukra", "sani", "rahu", "ketu"]

# Weekday table (the weekday-planet link is universal and uncontroversial). Rahu and Ketu have no weekday of their own: practice varies.
WEEKDAYS = {
    "Sunday": "surya", "Monday": "candra", "Tuesday": "mangala", "Wednesday": "budha", "Thursday": "guru", "Friday": "sukra", "Saturday": "sani",
}
NODE_DAY_NOTE = ("Rahu and Ketu have no weekday of their own in the planetary week. Popular practice assigns Rahu to Saturday (night) or Wednesday, and Ketu to Tuesday "
                 "or Saturday (night) or Thursday; sources disagree, so choose one and stay consistent rather than treating any as 'the' rule.")

# Japa-count tables from different sources. The sources disagree (esp. Mercury and Ketu), and that is reported, not hidden.
JAPA_TABLES = {
    "puranokta_japa": {
        "label": "Purāṇokta japa-count verse (sanskritdocuments.org)", "verification": "verified_online", "unit": "repetitions",
        "counts": {"surya": 7000, "candra": 11000, "mangala": 10000, "budha": 4000, "guru": 19000, "sukra": 16000, "sani": 23000, "rahu": 18000, "ketu": 7000},
        "note": "Mercury 4,000 and Ketu 7,000 differ from the popular manuals below.",
    },
    "kamalkapoor": {
        "label": "Popular manual table (kamalkapoor.com)", "verification": "secondary_online", "unit": "repetitions",
        "counts": {"surya": 7000, "candra": 11000, "mangala": 10000, "budha": 9000, "guru": 19000, "sukra": 16000, "sani": 23000, "rahu": 18000, "ketu": 17000},
        "kali_yuga_multiplier": 4,
        "note": "Same site gives the 'Kali-yuga' count as four times the base (e.g. Sun 28,000, Saturn 92,000).",
    },
    "grahaguru": {
        "label": "Another manual (grahaguru.in)", "verification": "secondary_online", "unit": "presumably thousands (unit not visible in the snippet seen)",
        "counts": {"surya": 7, "candra": 11, "mangala": 7, "budha": 17, "guru": 16, "sukra": 16, "sani": 23, "rahu": 18, "ketu": 7},
        "note": "Mars 7, Mercury 17, Jupiter 16 differ again; Mercury and Ketu look swapped relative to the table above.",
    },
}
DAILY_JAPA_CONVENTION = {
    "count": 108, "unit": "repetitions on the planet's weekday (sometimes daily), counted on a 108-bead mālā", "verification": "secondary_online",
    "sources": ["divinehindu", "vedicbirth"],
    "note": "The large counts (4,000-23,000) are fixed vows (puraścaraṇa-style) taken in total over days; the 108 convention is the modern household practice. "
            "A long vow is traditionally begun with a teacher (grahaguru.in).",
}

# Grains of the navadhānya: the Mars grain is genuinely disputed.
NAVADHANYA = {
    "surya": {"grain": "wheat", "variants": []},
    "candra": {"grain": "rice (paddy)", "variants": []},
    "mangala": {"grain": "red lentil / toor (pigeon pea) / chickpea", "variants": ["Wikipedia's table gives chickpea; Tamil-tradition pages give toor (pigeon pea); household dāna lists give masoor (red lentil)"]},
    "budha": {"grain": "mung bean (green gram)", "variants": []},
    "guru": {"grain": "Bengal gram (chana)", "variants": []},
    "sukra": {"grain": "white bean (lobia/mochai); white rice in some lists", "variants": ["some havan lists give white rice"]},
    "sani": {"grain": "black sesame", "variants": []},
    "rahu": {"grain": "black gram (urad)", "variants": ["a few lists give sesame for Rahu"]},
    "ketu": {"grain": "horse gram (kulthi/kollu)", "variants": []},
}

GRAHAS = [
    {
        "id": "surya", "name": "Sūrya", "devanagari": "सूर्य", "english": "Sun", "aliases": ["ravi", "aditya", "bhanu", "divakara", "arka", "sun"],
        "category": "luminary", "weekday": "Sunday", "colour": "red", "gem_id": "ruby",
        "matsya_form": "Two-armed, holding lotuses, seated on a lotus; drives a chariot of seven horses.",
        "adhidevata": "Śiva", "pratyadhidevata": "Agni", "vedi_position": "centre", "naivedya": "sweet rice-milk pudding (anna-pāyasa)",
        "samidha": {"plant": "arka (Calotropis gigantea)", "verification": "recalled_standard"},
        "vedic_mantra": {"opening": "ākṛṣṇena rajasā vartamāno", "location": "Ṛgveda 1.35.2 (recalled)", "verification": "verified_online"},
        "beej_mantra": {"text": "oṃ hrāṃ hrīṃ hrauṃ saḥ sūryāya namaḥ", "verification": "secondary_online"},
        "avatara": "Rāma (Rāmacandra)", "avatara_source": "bphs_sanskrit",
        "dana_classical": "a tawny (kapilā) cow", "dana_popular": ["wheat", "jaggery", "copper vessel", "red cloth"],
        "dana_verification": "verified_online", "stotras": ["Āditya-hṛdayam (Rāmāyaṇa, Yuddha-kāṇḍa; recalled)", "Navagraha stotra by Vyāsa, 'japākusuma-saṅkāśaṃ…' (recalled)"],
        "conduct": ["honour and serve one's father or father-figures", "rise early; some traditions add water offered to the rising Sun (arghya)"],
        "temple": "Sūriyanār Kōvil (Tamil Nadu)", "temple_verification": "recalled_standard",
        "caution": "Ruby is a strong stone in the tradition; see gem_guide before any purchase.",
    },
    {
        "id": "candra", "name": "Candra", "devanagari": "चन्द्र", "english": "Moon", "aliases": ["soma", "chandra", "indu", "moon", "shashi"],
        "category": "luminary", "weekday": "Monday", "colour": "white", "gem_id": "pearl",
        "matsya_form": "White body and garments, white horses and chariot, holding a mace, boon-giving gesture.",
        "adhidevata": "Pārvatī (Umā)", "pratyadhidevata": "Varuṇa", "vedi_position": "south-east", "naivedya": "preparation of ghee and milk",
        "samidha": {"plant": "palāśa (Butea monosperma)", "verification": "recalled_standard"},
        "vedic_mantra": {"opening": "āpyāyasva sametu te", "location": "Ṛgveda 1.91.16 (recalled)", "verification": "verified_online"},
        "beej_mantra": {"text": "oṃ śrāṃ śrīṃ śrauṃ saḥ candramase namaḥ", "verification": "secondary_online"},
        "avatara": "Kṛṣṇa", "avatara_source": "bphs_sanskrit",
        "dana_classical": "a conch (śaṅkha)", "dana_popular": ["rice", "milk", "white cloth", "sugar"],
        "dana_verification": "verified_online", "stotras": ["Navagraha stotra by Vyāsa (recalled)", "Śiva worship on Mondays (popular)"],
        "conduct": ["honour and serve one's mother or mother-figures", "regular sleep and calm routines (modern gloss on the Moon as mind)"],
        "temple": "Tingaḷūr (Tamil Nadu)", "temple_verification": "recalled_standard",
        "caution": "Pearl is organic and soft; many 'pearls' sold are cultured, dyed or imitation.",
    },
    {
        "id": "mangala", "name": "Maṅgala", "devanagari": "मङ्गल", "english": "Mars", "aliases": ["kuja", "bhauma", "angaraka", "mars", "mangal", "dharanisuta"],
        "category": "planet", "weekday": "Tuesday", "colour": "red", "gem_id": "red_coral",
        "matsya_form": "Red body, red garland and garments, four-armed with spear, trident, mace and boon gesture.",
        "adhidevata": "Skanda (Kārttikeya)", "pratyadhidevata": "Pṛthivī", "vedi_position": "south", "naivedya": "cow products (condensed translation; exact dish unclear)",
        "samidha": {"plant": "khadira (Acacia catechu)", "verification": "recalled_standard"},
        "vedic_mantra": {"opening": "agnir mūrdhā divaḥ kakut patiḥ pṛthivyā ayam", "location": "Ṛgveda 8.44.16 (recalled)", "verification": "verified_online"},
        "beej_mantra": {"text": "oṃ krāṃ krīṃ krauṃ saḥ bhaumāya namaḥ", "verification": "secondary_online"},
        "avatara": "Nṛsiṃha", "avatara_source": "bphs_sanskrit",
        "dana_classical": "a bull", "dana_popular": ["red lentils (masoor)", "red cloth", "sweets"],
        "dana_verification": "verified_online", "stotras": ["Hanumān Chālīsā on Tuesdays (popular)", "Maṅgala stotra / Ṛṇa-mocana stotra (recalled)"],
        "conduct": ["channel anger into exercise or constructive work (modern gloss)", "respect for brothers and land/property matters (popular)"],
        "temple": "Vaitheeswaran Kōvil (Tamil Nadu)", "temple_verification": "recalled_standard",
        "caution": "Red coral is a marine organism; ask about sourcing. Mars-related 'dosha' labels carry social weight in marriage matching; see get_dosha('mangala-dosha').",
    },
    {
        "id": "budha", "name": "Budha", "devanagari": "बुध", "english": "Mercury", "aliases": ["saumya", "mercury", "budh", "rauhineya"],
        "category": "planet", "weekday": "Wednesday", "colour": "green (Matsya: yellow-green garland and garments)", "gem_id": "emerald",
        "matsya_form": "Yellow garland and garments, four-armed with sword, shield, mace and boon gesture, seated on a lion.",
        "adhidevata": "Viṣṇu", "pratyadhidevata": "Viṣṇu", "vedi_position": "north-east", "naivedya": "cooked rice with milk",
        "samidha": {"plant": "apāmārga (Achyranthes aspera)", "verification": "recalled_standard"},
        "vedic_mantra": {"opening": "udbudhyasva agne prati jāgṛhi tvam", "location": "Vājasaneyi Saṃhitā 15.54 (recalled)", "verification": "verified_online"},
        "beej_mantra": {"text": "oṃ brāṃ brīṃ brauṃ saḥ budhāya namaḥ", "verification": "secondary_online"},
        "avatara": "Buddha", "avatara_source": "bphs_sanskrit",
        "dana_classical": "gold", "dana_popular": ["mung beans (green gram)", "green cloth"],
        "dana_verification": "verified_online", "stotras": ["Viṣṇu-sahasranāma (popular; Viṣṇu is Budha's presiding deity in the Matsya scheme)"],
        "conduct": ["keep promises and accounts in order; study and honest speech (popular gloss)"],
        "temple": "Tiruvenkāḍu (Tamil Nadu)", "temple_verification": "secondary_online",
        "caution": "Emerald is routinely oiled or resin-filled; see gem_buying_safety.",
    },
    {
        "id": "guru", "name": "Bṛhaspati (Guru)", "devanagari": "बृहस्पति", "english": "Jupiter", "aliases": ["brihaspati", "jiva", "guru", "jupiter", "devaguru", "surya-guru"],
        "category": "planet", "weekday": "Thursday", "colour": "yellow", "gem_id": "yellow_sapphire",
        "matsya_form": "Yellow body; four-armed with staff, rosary, water-pot and boon gesture.",
        "adhidevata": "Brahmā", "pratyadhidevata": "Indra", "vedi_position": "north", "naivedya": "curd rice",
        "samidha": {"plant": "pippala (Ficus religiosa)", "verification": "recalled_standard"},
        "vedic_mantra": {"opening": "bṛhaspate ati yad aryo arhāt", "location": "Ṛgveda 2.23.15 (recalled)", "verification": "verified_online"},
        "beej_mantra": {"text": "oṃ grāṃ grīṃ grauṃ saḥ gurave namaḥ", "verification": "secondary_online"},
        "avatara": "Vāmana", "avatara_source": "bphs_sanskrit",
        "dana_classical": "yellow cloth", "dana_popular": ["turmeric", "yellow cloth", "chana dal"],
        "dana_verification": "verified_online", "stotras": ["Guru stotras; Dakṣiṇāmūrti stotra (popular)"],
        "conduct": ["respect teachers and elders; support learning"],
        "temple": "Āluṅguḍi (Tamil Nadu)", "temple_verification": "secondary_online",
        "caution": "Yellow sapphire is corundum like ruby and blue sapphire: heat treatment is common.",
    },
    {
        "id": "sukra", "name": "Śukra", "devanagari": "शुक्र", "english": "Venus", "aliases": ["shukra", "bhrigu", "bhargava", "venus", "daityaguru", "kavi"],
        "category": "planet", "weekday": "Friday", "colour": "white", "gem_id": "diamond",
        "matsya_form": "White body; four-armed with staff, rosary, water-pot and boon gesture (like Bṛhaspati, but white).",
        "adhidevata": "Indra", "pratyadhidevata": "Indrāṇī (Aindrī)", "vedi_position": "east", "naivedya": "ghee mixed with cooked rice",
        "samidha": {"plant": "audumbara (Ficus racemosa)", "verification": "recalled_standard"},
        "vedic_mantra": {"opening": "śukraṃ te anyad yajataṃ te anyat", "location": None, "verification": "verified_online"},
        "beej_mantra": {"text": "oṃ drāṃ drīṃ drauṃ saḥ śukrāya namaḥ", "verification": "recalled_standard"},
        "avatara": "Paraśurāma", "avatara_source": "bphs_sanskrit",
        "dana_classical": "a white horse", "dana_popular": ["white rice", "white cloth"],
        "dana_verification": "verified_online", "stotras": ["Lakṣmī or Durgā worship (jyotish.ws attributes Durgā/Lakṣmī to BPHS for some Rahu-Venus periods)"],
        "conduct": ["respect for women and for the household's comforts; cleanliness (popular gloss)"],
        "temple": "Kañjanūr (Tamil Nadu)", "temple_verification": "secondary_online",
        "caution": "Diamonds are the most heavily marketed stone; a diamond is not required for any Venus remedy.",
    },
    {
        "id": "sani", "name": "Śani", "devanagari": "शनि", "english": "Saturn", "aliases": ["shani", "shanaishchara", "manda", "saturn", "sauri"],
        "category": "planet", "weekday": "Saturday", "colour": "black / dark blue (Matsya: deep sapphire-blue body, black in visualisation)", "gem_id": "blue_sapphire",
        "matsya_form": "Deep blue like indranīla, rides a vulture; carries bow and arrows, trident and boon gesture.",
        "adhidevata": "Yama", "pratyadhidevata": "Prajāpati", "vedi_position": "west", "naivedya": "khichdi (rice with lentils and ghee)",
        "samidha": {"plant": "śamī (Prosopis cineraria)", "verification": "recalled_standard"},
        "vedic_mantra": {"opening": "śaṃ no devīr abhiṣṭaye", "location": "Ṛgveda 10.9.4 (recalled)", "verification": "verified_online"},
        "beej_mantra": {"text": "oṃ prāṃ prīṃ prauṃ saḥ śanaye namaḥ", "verification": "recalled_standard"},
        "avatara": "Kūrma", "avatara_source": "bphs_sanskrit",
        "dana_classical": "a black cow", "dana_popular": ["black sesame", "mustard oil", "black cloth", "shoes", "urad dal"],
        "dana_verification": "verified_online", "stotras": ["Daśaratha-kṛta Śani stotra (popular)", "Hanumān Chālīsā (popular for Sade Sati)", "Mahāmṛtyuñjaya mantra (popular for severe periods)"],
        "conduct": ["serve elders, workers and the poor, keep promises, work honestly: the most consistently listed Saturn 'upay' on the sources seen"],
        "temple": "Tirunallāru (Tamil Nadu)", "temple_verification": "secondary_online",
        "caution": "Blue sapphire is the stone the tradition itself treats as most potent; sellers' pages advise chart analysis first. Never a purchase to make under pressure.",
    },
    {
        "id": "rahu", "name": "Rāhu", "devanagari": "राहु", "english": "Rahu (north lunar node)", "aliases": ["rahu", "tamas", "north node", "dragon's head"],
        "category": "shadow planet", "weekday": None, "colour": "black / smoky (Matsya: black in visualisation, blue throne)", "gem_id": "hessonite",
        "matsya_form": "Fierce-faced; four-armed with sword, shield, trident and boon gesture; seated on a blue throne.",
        "adhidevata": "Kāla", "pratyadhidevata": "Sarpa", "vedi_position": "south-west", "naivedya": "cooked grain (condensed translation says 'corn'; unclear)",
        "samidha": {"plant": "dūrvā (Cynodon dactylon)", "verification": "recalled_standard"},
        "vedic_mantra": {"opening": "kayā naś citra ā bhuvat", "location": "Ṛgveda 4.31.1 (recalled)", "verification": "verified_online"},
        "beej_mantra": {"text": "oṃ bhrāṃ bhrīṃ bhrauṃ saḥ rāhave namaḥ", "verification": "recalled_standard"},
        "avatara": "Varāha", "avatara_source": "bphs_sanskrit",
        "dana_classical": "a metal object (iron, per Yājñavalkya; recalled)", "dana_popular": ["black gram (urad)", "sesame", "blue or black cloth"],
        "dana_verification": "secondary_online", "stotras": ["Durgā worship (popular)", "Śiva worship (Śiva is regarded as lord of the serpent nodes in popular Kāla-sarpa practice)"],
        "conduct": ["reduce deception and obsessive habits (modern gloss on Rahu as illusion)", "Lal Kitab: float a coin in running water (see get_lal_kitab)"],
        "temple": "Tirunāgeśvaram (Tamil Nadu)", "temple_verification": "secondary_online",
        "caution": "Hessonite is a garnet and is often sold with colour enhancement or confused with other garnets.",
    },
    {
        "id": "ketu", "name": "Ketu", "devanagari": "केतु", "english": "Ketu (south lunar node)", "aliases": ["ketu", "shikhi", "south node", "dragon's tail"],
        "category": "shadow planet", "weekday": None, "colour": "grey / smoky", "gem_id": "cats_eye",
        "matsya_form": "Grey, fierce, two-armed with mace and boon gesture, seated on a vulture.",
        "adhidevata": "Citragupta", "pratyadhidevata": "Brahmā", "vedi_position": "north-west", "naivedya": "variegated rice (citrānna)",
        "samidha": {"plant": "kuśa (Desmostachya bipinnata)", "verification": "recalled_standard"},
        "vedic_mantra": {"opening": "ketuṃ kṛṇvann aketave", "location": "Ṛgveda 1.6.3 (recalled)", "verification": "verified_online"},
        "beej_mantra": {"text": "oṃ srāṃ srīṃ sraum saḥ ketave namaḥ", "verification": "secondary_online"},
        "avatara": "Matsya", "avatara_source": "bphs_sanskrit",
        "dana_classical": "a goat", "dana_popular": ["horse gram (kulthi)", "a blanket (popular)"],
        "dana_verification": "verified_online", "stotras": ["Gaṇeśa worship (popular)", "Mahāmṛtyuñjaya mantra (BPHS-attributed for some Moon-Ketu periods, per jyotish.ws)"],
        "conduct": ["detachment practices, quiet time, service without display (popular gloss)"],
        "temple": "Keezhperumpallam (Tamil Nadu)", "temple_verification": "secondary_online",
        "caution": "Cat's-eye (chrysoberyl) is often confused with quartz cat's-eye; ask for a lab report.",
    },
]

GRAHA_BY_ID = {g["id"]: g for g in GRAHAS}

# Matsya Purana says (as translated) that 100 offerings, or at least 28, are made to each graha; the Agni Purana says 108.
HOMA_COUNTS = {
    "agni_graha_homa": "108 offerings of the samidhā twig mixed with honey, ghee and curd",
    "matsya_93": "100 offerings to each graha, or at least 28 (condensed translation)",
}

# The Matsya havan then also honours a set of deities (not only the nine grahas).
MATSYA_HAVAN_DEITIES = [
    "Rudra (with Sūrya)", "Umā (with Candra)", "Skanda (with Maṅgala)", "Viṣṇu (with Budha)", "Brahmā (with Bṛhaspati)", "Indra (with Śukra)",
    "Yama (with Śani)", "Citragupta (with Ketu)", "Agni", "Varuṇa", "Pṛthivī", "Durgā", "Prajāpati", "Vināyaka", "Vāyu", "the Aśvins",
]

# BPHS chapter 2: the avatara born from each graha (Parashara list); the Bengal (Jayadeva) list differs.
AVATARA_VARIANTS = (
    "Parāśara (BPHS ch. 2): Sun-Rāma, Moon-Kṛṣṇa, Mars-Nṛsiṃha, Mercury-Buddha, Jupiter-Vāmana, Venus-Paraśurāma, Saturn-Kūrma, Rahu-Varāha, Ketu-Matsya. "
    "A Bengal (Jayadeva) list puts Buddha under the Moon and Balarāma under Mercury; some Vaiṣṇava lists drop Buddha."
)
