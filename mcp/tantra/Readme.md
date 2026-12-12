# Tantra & Mantra Shastra MCP

A local, offline MCP server on **Tantra and Mantra Shastra**: Hindu (Shaiva, Shakta, Vaishnava), Buddhist (Vajrayana, Shingon), Jain, Nath-Siddha and
regional traditions, with a Sanskrit text engine and calculators. No web APIs at run time, no randomness, no stored sessions.

- **731 curated entries** in 15 categories, each with a **confidence label** (`established` / `traditional` / `variant` / `uncertain`) and **sources** (75-item bibliography)
- **51 tools**, 2 resources, 2 prompts; stdio and streamable-HTTP transports
- **173 automated checks** plus a real-MCP-client smoke test (stdio and HTTP)
- Folder: `/workspaces/AI/mcp/tantra/` | server name: `tantra` | default port **8070**

## Run

```bash
python mcp/tantra/main.py --http                 # http://127.0.0.1:8070/mcp
python mcp/tantra/main.py --http --port 9070     # another port
python mcp/tantra/main.py                        # stdio (client launches it)
```

Run it as a script, not `python -m`, so the folder name `mcp` does not shadow the MCP SDK. Needs only the `mcp` package (no PyJHora, no ephemeris).
Environment overrides: `TANTRA_MCP_HOST`, `TANTRA_MCP_PORT`.

## What it covers

| Category | Entries | Examples |
|---|---|---|
| tradition | 50 | Trika, Spanda, Krama, Kaula, Kubjika, Srividya, Shaiva Siddhanta, Pancharatra, Vajrayana, Shingon, Nath, Jain, Bengal/Kerala/Newar, folk |
| text | 86 | Agamas, Vijnana Bhairava, Tantraloka, Kularnava, Sharada Tilaka, Mantra Mahodadhi, Yoginihridaya, Hevajra, Guhyasamaja, Bardo Thodol, Vedic hymns |
| philosophy | 70 | 36 tattvas (one entry each), shakti, upayas, vak levels, nada-bindu-kala, matrika, three kayas, vajra body |
| deity | 54 | Ten Mahavidyas, Nava Durga, Nityas, Matrikas, Bhairavas, Ganapati, Narasimha, Tara, Vajrayogini, Chakrasamvara |
| mantra | 43 | Gayatri, Mahamrityunjaya, Panchakshari, Navarna, Panchadashi, Dakshinakali, Om Mani Padme Hum, 100-syllable, Komyo Shingon, Namokar |
| bija | 33 | Om, hrim, shrim, klim, krim, aim, hum, dum, gam, element bijas, terminals (namah, svaha, vashat, phat) |
| mantra-theory | 31 | anatomy (rishi/chandas/devata), classification, nyasa, japa, purascharana, ten samskaras, siddhi, faults, Vedic accent and metre, pronunciation |
| yantra | 20 | Sri Yantra and its nine avaranas (one entry each), mandalas, Two Mandalas |
| chakra | 20 | Six chakras + Sahasrara (petals, letters, bija), kundalini, nadis, granthis, bandhas, vayus, Buddhist and Kubjika schemes |
| ritual | 33 | diksha, puja, bhuta-shuddhi, homa, panchamakara (scholarly), chakra puja, abhisheka, ngondro, six yogas of Naropa, Chod |
| mudra | 15 | iconographic, puja, Sri Vidya's ten, Hatha |
| person | 52 | Abhinavagupta, Bhaskararaya, Woodroffe, Kukai, Naropa, Padmasambhava, modern teachers, scholars |
| glossary | 200 | Sanskrit, Tibetan, Japanese terms |
| calendar | 11 | tithis, Navaratri, nakshatras with name-syllables, navagraha table, Nitya-for-tithi |
| ethics | 13 | misconceptions, safety, authenticity, "do I need initiation", learning paths |

## Tools

**Discovery:** `tantra_overview`, `list_categories`, `list_entries`, `search_tantra`, `get_entry`, `related_entries`, `explain_term`, `compare_entries`, `learning_path`, `list_sources`, `topic_of_the_day`, `kb_health`

**Domain getters:** `get_tradition`, `list_traditions`, `get_text`, `list_texts`, `get_deity`, `list_deities`, `list_mahavidyas`, `get_mahavidya`, `get_mantra`, `list_mantras`, `get_bija`, `list_bijas`, `get_yantra`, `get_sri_yantra_avarana`, `navavarana_walk`, `get_chakra`, `list_chakras`, `get_tattva`, `get_philosophy`, `get_mantra_theory`, `get_mudra`, `get_ritual`, `get_person`, `list_people`, `get_sacred_time`, `get_ethics_note`

**Calculators:** `transliterate` (Devanagari / IAST / Harvard-Kyoto / ITRANS / informal Roman), `analyze_mantra`, `pronunciation_guide`, `decompose_bija`, `japa_calculator`, `purascharana_plan`, `tara_bala`, `nakshatra_for_syllable`, `list_nakshatras`, `nitya_for_tithi`, `get_varna`, `matrika_chart`, `find_mantras_for_purpose`

`search_tantra` ignores diacritics and spelling variants (`shakti` = `sakti` = `śakti`; `hreem` = `hrīṃ`) and accepts Devanagari.

## How the numbers are checked

`analyze_mantra` splits text into aksharas and is verified against traditional names that can be counted independently: Navarna = 9, Panchadashi = 15, Shodashi = 16,
Gopala = 18, Dakshinakali = 22, Ashtakshara = 8, Dvadashakshara = 12, Vajra Guru = 12. Purascharana arithmetic follows the rule of one lakh per syllable with homa, tarpana, marjana and
bhojana at one-tenth each. The six chakra petal counts sum to 50 (the matrika); the 36 tattvas split 5 / 7 / 24; the 27 nakshatras carry 108 padas.

## Design rules

1. **Every entry is labelled.** Dating, authorship and attribution are disputed in this field, so `variant` and `uncertain` are used openly (111 and 6 entries).
2. **Sources are real.** The bibliography holds scholarly editions and studies (Sanderson, Padoux, Flood, White, Brooks, Kinsley, Davidson, Snellgrove, Woodroffe...) and online libraries.
3. **It documents, it does not authorise.** Tantric mantras are traditionally received from a guru; the server says so wherever relevant (`Initiation status` on each mantra).
4. **No harm procedures.** Coercive or harmful rites (vashikarana, marana, etc.) appear only as historical categories. `find_mantras_for_purpose` declines such requests and redirects.
5. **Safety notes** for kundalini, breath retention, fire and cremation-ground practices; not medical, legal or financial advice.

## Layout

```
tantra/
  main.py             entry point (stdio or --http)
  tantra_server.py    51 tools, resources, prompts
  tantra_core.py      loader, accent-insensitive search, renderer, validator
  tantra_calc.py      mantra analysis, japa/purascharana, tara-bala, pronunciation, purposes
  tantra_sanskrit.py  transliteration, syllabification, varnamala
  tdata/              the knowledge base (one module per category + sources.py)
  test/test_tantra.py 173 checks;  test/try_client.py  real MCP client smoke test
```

## Tests

```bash
python mcp/tantra/test/test_tantra.py      # 173/173 checks passed
python mcp/tantra/test/try_client.py       # starts the server over stdio and calls tools through a real client
```

## Known limits

- Informal Roman input cannot tell s / sh / ṣ or t / ṭ apart; a lexicon handles common mantra words, and IAST or Devanagari is exact.
- Tara-bala is one traditional heuristic (the Siddhadi and Akadama chakras are described but not computed).
- The Krishna-paksha Nitya order is flagged `uncertain` because sources differ.
- Deity, planet and colour correspondences vary between texts; entries say so rather than choosing one.
