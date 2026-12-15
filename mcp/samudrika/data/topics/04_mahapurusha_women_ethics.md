# Five great men, women's marks, bias

=== pancha_mahapurusha
title: The five great men (Hamsa, Shasha, Rucaka, Bhadra, Malavya)
category: mahapurusha
stance: text
tags: mahapurusha, hamsa, shasha, rucaka, bhadra, malavya, planets, jupiter, saturn, mars, mercury, venus
sources: bs_iyer
related: mahapurusha_attendants, samudrika_and_jyotisha, digit_measures, textual_contradictions

Brihat Samhita ch. 69 describes five types of eminent man by planet: Hamsa (Jupiter), Shasha (Saturn), Rucaka (Mars), Bhadra (Mercury) and Malavya (Venus). Each is born when its planet is strong, in its own or exaltation sign, in a kendra, and each is described by body, marks, realm, length of life and death.

- Hamsa (Jupiter): reddish face, raised nose, golden hue, honey-coloured eyes, swan's voice, fond of water sports; rules between the Ganga and Yamuna and neighbouring peoples; 90 years, dies in a forest.
- Shasha (Saturn): small teeth, thin nails, large eyeballs, brisk gait, plump cheeks, slender waist; lord of foresters or governor; 70 years, dies of colic or fistula.
- Rucaka (Mars): dark red complexion, conch-like neck, oblong face; ruler of the Vindhyas, Sahya and Ujjain; 70 years, dies by weapons or fire.
- Bhadra (Mercury): long, equal, round arms, height equal to arm-span, tiger-like face, gait of a lordly elephant; ruler of the middle country, an emperor if height and span are each 105 digits; 80 years, dies in a holy place.
- Malavya (Venus): arms like an elephant's trunk reaching the knees, symmetrical body, shining eyes, equal white teeth; ruler of Malava, Broach, Saurashtra and Sindhu; 70 years, dies in a sacred place by yoga or penance.

The tool mahapurusha_types returns each type with its marks, realm, life and attendant, and flags the places where the chapter contradicts itself on measurements.

=== mahapurusha_attendants
title: The attendants of the five great men
category: mahapurusha
stance: text
tags: attendant, servant, vamanaka, jaghanya, kubja, mandalaka, sacin, hunchback, dwarf
sources: bs_iyer
related: pancha_mahapurusha

After the five kings, Brihat Samhita 69.32-39 describes the kinds of person who serve each: Vamanaka (dwarfish) for the Bhadra king, Jaghanya (a servant of the lowest kind) for the Malavya king, Kubja (hunchbacked) for the Hamsa king, Mandalaka (a district officer) for the Rucaka king and Sacin for the Shasha man. The descriptions attach physical deformity (hunch, dwarfism) to service. They show that the texts treat looks as a ranking of people: another reason not to treat this as neutral observation (see bias_in_the_texts).

=== mahapurusha_jyotisha_link
title: Mahapurusha yogas in astrology
category: mahapurusha
stance: tradition
tags: mahapurusha yoga, panchamahapurusha, hamsa, bhadra, jyotisha
sources: bs_iyer, wiki_samudrika
related: pancha_mahapurusha, samudrika_and_jyotisha

The same five names (Hamsa, Bhadra, Malavya, Ruchaka, Shasha) are used in astrology for the five Pancha Mahapurusha yogas, chart combinations in which the planet Jupiter, Mercury, Venus, Mars or Saturn is strong in a kendra. The Brihat Samhita's chapter is the Samudrika face of the same idea: a chart condition at birth is expected to leave a recognisable body. This server does not cast charts or check charts; it only reports the body descriptions the text gives.

=== stri_lakshana
title: Marks of women (stri-lakshana)
category: women
stance: text
tags: women, stri, kanya, wife, queen, feet, palm, garuda
sources: bs_iyer, gp_dutt, gp_abridged
related: bias_in_the_texts, life_periods_scheme

Brihat Samhita ch. 70 and Garuda Purana ch. 64 give the marks of a woman as signs for a man choosing a wife: she is judged by what she will bring her husband (sons, prosperity, rank, longevity). Marks it calls good: toes with glossy red nails, close toes, lotus-coloured soles; hands soft as lotuses with invisible wrists and long finger joints (a queen); a navel deep and turning from left to right; a red lower lip and even teeth; a sweet voice like a cuckoo or swan; moon-arched brows and a half-moon forehead; soft, glossy black hair. A line from the wrist to the middle finger, or palm figures such as a pitcher, elephant, chariot or fish, mean she will be a queen or her husband a king. Lines below the thumb: big ones mean sons, small ones daughters.

Garuda Purana 64 adds: curling locks, round face and deep navel increase the family; a gold-coloured woman with red hands is a "Padmini"; a face like the full moon with bimba lips means happiness; crimson or pink lines mean good health and prosperity; goad, circle or discus on the palm means a son and a king for husband; oily eyes mean good luck.

Important context in bias_in_the_texts. The tool lookup_feature with sex "f" returns the stored women's marks.

=== bias_in_the_texts
title: What the texts also say, and why it matters
category: critique
stance: critique
tags: bias, women, disability, caste, colour, sexual morality, misogyny, ethics
sources: bs_iyer, gp_dutt, nlm_physiognomy
related: responsible_use, stri_lakshana, mahapurusha_attendants
summary: The classical chapters judge women as wives, read moral worth and social rank from physical difference, and include sexual-morality claims; this is why the server labels every reading as what a text says and omits some of them.

Reading the original chapters shows more than a catalogue of curious marks.

- They judge women as wives. The women's chapter measures a woman by her husband's rank and her sons, and a maxim in the same chapter says that vice follows deformity and virtue follows beauty (70.23, paraphrased). In the Garuda Purana several women's marks are said to destroy a husband; some feet, lips or hair are read as a sign of unchastity.
- They read moral worth from physical difference. A man of a certain face is a cheat, a thief or wicked; a nose bent one way makes a thief, the other way a glutton. Dwarfism and hunchback mark servants (mahapurusha_attendants).
- They carry social rank. Kings, ministers, teachers and the poor appear again and again as the outcomes: the body is a map of the varna-like ranking of the world that wrote the text.
- They contain readings of intimate body parts and of sexual character which this server does not reproduce.

For these reasons the feature dictionary stores only readings that are not about sexual conduct or harm to others, and labels every reading as what a text says. The National Library of Medicine's exhibition on physiognomy and AI makes the wider point that the tradition's authority, whether in Greece or in 19th-century Europe, fed into scientific racism and criminology (see lavater_lombroso).

=== responsible_use
title: Using this server responsibly
category: ethics
stance: guidance
tags: ethics, responsible, hiring, marriage, medical, children, discrimination, consent
sources: nlm_physiognomy, todorov2015
related: bias_in_the_texts, privacy_and_images, health_and_samudrika
summary: Samudrika is useful as cultural history and as a lens on its authors' world, not as a valid way to judge people; do not use it for hiring, marriage vetting, medical or legal questions, children, or other people without consent.

Samudrika is useful as cultural history, as literature and as a lens on what the people who wrote the texts feared and wished for. It is not a valid method for judging a person. Please do not use any reading from this server:

- to judge a job candidate, a student, a tenant, a witness or a suspect;
- to vet a marriage partner, above all a woman, as the classical texts do;
- to decide a medical or reproductive question, or to tell anyone how long they will live;
- to tell a child that their body predicts a bad fate;
- to make claims about another person without their consent.

If you want to read your own marks for fun or interest, do so as a game: keep in mind that vague statements will feel accurate to almost anyone (see barnum_cold_reading).

=== privacy_and_images
title: Photos, images and other people
category: ethics
stance: guidance
tags: privacy, photos, images, face, biometrics, consent
sources: nlm_physiognomy, faceshastra_pr
related: ai_face_reading, responsible_use

This server takes written descriptions only. It does not receive or analyse images, and it does not store anything. Commercial services now market "AI face reading" from photographs (for example a service launched in October 2026 that says it measures 478 facial landmarks and maps them to the Brihat Samhita's chapters 68-70). Their claims were not tested for this server and there is no published evidence that facial geometry predicts character or destiny. Face images are also biometric data: uploading someone else's photograph for a reading is a privacy problem even when the reading is meant as a joke.

=== health_and_samudrika
title: Body marks and health: where the line is
category: ethics
stance: guidance
tags: health, medicine, diagnosis, simian crease, nails, moles, doctor
sources: aeon_palmistry, lucas2019
related: dermatoglyphics_medicine, responsible_use, moles_til

Some body marks are genuine medical signs and should be seen by a clinician, not read as fortune. A mole that changes should be checked. Nail changes, a yellowish skin tone (jaundice), a hand tremor, a new lump, a persistent change in a mole or a sore that does not heal are medical, not astrological, questions. A single palm crease is not a diagnosis of anything (see dermatoglyphics_medicine). The classical texts say some features predict early death or illness; no such prediction should change what you do about your health, and none should cause you to dread. If a reading has frightened you, it is the reading that is unreliable, not your body.
