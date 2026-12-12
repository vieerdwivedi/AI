# Progress log: Tantra MCP

## Status: complete (2026-12-12)

731 entries | 51 tools | 173/173 checks | real-client smoke test passes (stdio and streamable-HTTP).

## What was built (order)

1. Research pass (web): mantra gender endings (Woodroffe's rule vs a Jain source that differs), purascharana ratios, the ten mantra samskaras (tenth is *Gupti*),
   Sri Yantra avarana names and yogini classes, tara-bala (nine taras; Vipat, Pratyak, Vadha avoided), nakshatra name-syllable table (108 padas).
2. Sanskrit engine: Devanagari / IAST / HK / ITRANS / informal, auto-detection, akshara splitting with laghu-guru weights.
3. Knowledge base modules, each reviewed for shaky specifics (see "Corrections").
4. Core: diacritic-insensitive search, resolver, renderer, validator.
5. Calculators, server, tests.
6. Gap analysis against "all topics related to Tantra and Mantra Shastra", then `more.py` and two extra tools.

## Corrections made during review (examples)

- Krama texts, Spanda commentaries, Kshemaraja's dates, Kinaram's dates, yogini temple sites, Dikshitar-vs-Sarvananda, Shiva Sutra numbering (2.1 "chittam mantrah"): rewritten or hedged.
- Removed unverifiable verse numbers, chapter lists and birth years; people with unknown dates are labelled "contemporary scholar".
- Chakra colour and yogini claims marked `traditional`/`variant`; modern rainbow-chakra scheme separated from the textual one.
- Bug fixes found by tests: short search tokens matching as substrings ("sq" in "squares"); fallback resolver accepting stop-words ("not-a-real-entry" returned an unrelated entry);
  `get_philosophy("spanda")` failed because Spanda is stored as a tradition (resolver now falls back across categories); an edit that renamed `_TATTVA_VARGA`.

## Gap analysis additions (`tdata/more.py`, `supplement.py`)

Vedic foundations (Atharvaveda, Purusha / Shri / Devi suktas, Rudram, meters, accent, recitation methods), Shakta Upanishads, Kunjika Stotram, Khadgamala, Shiva Stotravali,
Bardo Thodol, Vimalaprabha, Chod, three kayas, clear light, vajra body, rainbow body, Trika's three goddesses, Vyuha doctrine, Kriya Yoga, shabara and Kerala mantravada,
folk goddesses, Newar festivals, Buddhist art, pronunciation guide (IPA + respelling), bija decomposition.

## Verification

- `test/test_tantra.py`: 173 checks (integrity, search, transliteration round-trips, independent traditional counts, calculators, safety filter, every tool).
- `test/try_client.py`: real MCP client over stdio (16 calls incl. an expected error and a blocked request).
- HTTP: server started on 127.0.0.1:8070 and 51 tools listed and called through `streamablehttp_client`.

## Possible future work

Siddhadi / Akadama chakra computation, Krishna-paksha Nitya order once a primary source is checked, per-mantra audio references, Prakrit-aware syllable counting for Jain mantras.
