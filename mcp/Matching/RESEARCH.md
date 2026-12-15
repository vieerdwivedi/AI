# Research notes: Matching MCP

## Method
Rules were collected from web sources (list in `mt_knowledge.SOURCES`), cross-checked against each other and against PyJHora 's `Ashtakoota` class installed in this repo's venv,
then fixed in `mt_data.py` / `mt_core.py`. Where sources disagree the variants are kept and selected by an option; nothing is silently averaged.
Limit: sources are modern summaries (commercial sites, compiled notes). The classical verses (Muhurta Chintamani, Jyotirnibandha, BPHS, Prasna Marga) were not read directly.

## What the sources agree on
- Eight kootas, weights 1/2/3/4/5/6/7/8 = 36.
- Varna by Moon sign (Cancer/Scorpio/Pisces Brahmin; Aries/Leo/Sagittarius Kshatriya; Taurus/Virgo/Capricorn Vaishya; Gemini/Libra/Aquarius Shudra), 1 point when the groom's varna is equal or higher.
- Tara: count both ways, remainder mod 9, remainders 3, 5, 7 inauspicious, 1.5 per auspicious direction.
- Yoni: 14 animals and the seven enemy pairs; Nadi zig-zag (Aadi, Madhya, Antya, Antya, Madhya, Aadi); Gana lists; Bhakoot 2/12, 5/9, 6/8 = 0.
- Graha Maitri: the published 7x7 table equals the numbers derived from natural friendships (tested for all 49 cells).
- Rajju groups, vedha pairs, Tamil vasya table, Mahendra counts.

## Where sources disagree (kept as options or notes)
| Topic | Variants found | Choice |
|---|---|---|
| Vashya table | symmetric table (Astrotalk, onlinejyotish) vs table with 1.5 cells (Astroyogi); a third in PyJHora attributed to Saravali | `common` default, `astroyogi` option |
| Gana cross pairs | bride-row/groom-column (6/6/0, 5/6/0, 1/0/6) vs symmetric (Deva-Manushya 5, Deva-Rakshasa 1) | `classical` default (it reproduces the published worked example), `symmetric` option |
| Vashya, Sagittarius / Capricorn | split at 15 degrees; needs the Moon's longitude, otherwise a pada may straddle the line | ambiguity flagged with both scores |
| Tara and Janma | some treat remainder 1 as unfavourable; the stated 3/5/7 rule is applied | noted in `explain_koota` |
| Nadi cancellation | 4 rule families (same sign / star / pada, friendly lords); some classical sources forbid same-pada pairs | all four listed with tiers, none applied automatically |
| Bhakoot cancellation | same lord, friendly lords; some restrict 6/8 to mutual friends | listed with tier |
| Mangal dosha | houses 1,2,4,7,8,12 (some drop the 2nd); references Lagna / Moon / Venus; mitigation lists of 7-12 rules | houses and references are options; seven rules each tagged "widely cited" or "cited by some" |
| Stree Deergha | counts above 7, 13 or 15 | `stree_deergha_threshold` (default 13) |
| Dina | 2,4,6,8,9,11,13,15,18,20,24,26; some add 17,21,25 | `dina_extra_counts` |
| Papasamya weights | conflicting point values across sources | not implemented |

## PyJHora findings (why it is not used as an oracle)
- Tara (`nakshathra_porutham`): adds 1.5 when the remainder is in [3,5,7], i.e. scores the inauspicious remainders as favourable (inverted relative to every other source).
- Varna: indexes its varna table with `vasiya_raasi_list` (the Vashya sign-group list) instead of a varna-per-sign list, so signs get the wrong varna.
- Vedha (verified by running it): uses sums of star numbers (19, 28, 37), so it flags non-vedha pairs, e.g. Ardra-Hasta returns "vedha".
- Taken from it and then sanity-checked: the 14x14 Yoni matrix (symmetry, diagonal 4, zeros exactly the seven enemy pairs) and the Tamil vasya list (it agrees with the table in the sources). The Graha Maitri table is reproduced independently from natural friendships; Nadi, Rajju and Gana lists agree with the web sources.
Tests therefore use independent vectors: table-integrity checks (partitions, symmetry, involutions), a published worked example, and astronomical identities for the ephemeris.

## Test vectors
- Astrotalk worked example: bride Shravana (Capricorn, second half), groom Chitra (Virgo) = Varna 1, Vashya 0.5, Tara 3, Yoni 1, Graha Maitri 4, Gana 0, Bhakoot 0, Nadi 8 = 17.5 / 36.
  Note the source does not give a pada; Shravana pada 3 is used so the Vashya half-sign is unambiguous.
- Ephemeris: new moon 2000-01-06 18:14 UT (Moon = Sun), full moon 2000-01-21 04:40 UT (opposition), Moon at J2000.0 about 223.32 degrees tropical, Lahiri ayanamsa 23.857 at J2000,
  Mesha sankranti 2024-04-13/14, nodes exactly opposite.
