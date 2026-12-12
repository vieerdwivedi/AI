# Samudrika MCP progress

- [x] Research pass 1 (primary texts read in full): Brihat Samhita ch. 68 (men), 69 (five great men), 70 (women) in Iyer's translation; Agni Purana ch. 243; Garuda Purana ch. LXIV and extracts of LXIII/LXV; Lakkhana Sutta (DN 30) opening
- [x] Research pass 2 (secondary and science): Wikipedia on Samudrika Shastra (Zysk 2016 data), Physiognomy and Physiognomonics; NLM exhibition; Jain Samudrika (Modi); Todorov et al. 2015, Olivola et al. 2014; Forer 1949; Lucas et al. 2019 (life line, 60 cadavers) with Wilson and Mather 1974; simian crease essay
- [x] Data files: features/*.txt (feature dictionary), parts.txt, mahapurusha.json, frameworks.json, sources.json
- [ ] Topics (data/topics/*.md)
- [ ] Engine: sm_core.py (copied from swapna, adapted), sm_features.py, sm_interpret.py, samudrika_server.py, main.py
- [ ] Tests, README, requirements.txt, Dockerfile

## Decisions
- Port 8090; env SAMUDRIKA_MCP_HOST / SAMUDRIKA_MCP_PORT. Folder is lowercase (`mcp/samudrika`) like the other servers.
- No image input, ever. The server takes written descriptions only.
- Verse numbers are Iyer's (ch. 68 men, 69 five great men, 70 women); other editions are one lower.
- Intimate-body readings (genital, semen) in the sources are not reproduced. Sexual-morality judgments, "kills her husband" claims and in-law-death claims are described in topic bias_in_the_texts, not stored as features.
- Moles (til): not traced to any text read; deliberately absent from the feature dictionary (topic moles_til).

## Open (to be read, not yet)
- Garuda Purana 1.65 in full; Agni Purana ch. 244 (women); Brihat Samhita Sanskrit verse-by-verse comparison with Iyer
- Zysk 2016 (Brill) itself, Samudrika-tilaka, Samudrika-chintamani; Hastasanjivani
- Brihat Samhita ch. 52 on pimples (piṭaka-lakṣaṇa), listed in the wisdomlib index but not read
- Newrick et al. 1990 original; Wang and Kosinski 2018; Lombroso and Lavater primary editions
