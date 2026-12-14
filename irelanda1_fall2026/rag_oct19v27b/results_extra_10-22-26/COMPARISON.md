# RAG: original PDFs vs condensed text

**Setup:** embeddings `e5-mistral-7b`, LLM `gemma4-27b`, top-k 6, chunks 2400/300 chars, first 50 pages per document (0 = all), GPU NVIDIA H200 NVL. Same prompt, retrieval and citation check as `benchmark_rag.py`.


> **This run (10-22-26):** 10 questions per site (Q0-Q4 shared, Q5-Q9 site-specific; answer key in `../rag_aj_extra_questions_10-22-26.csv`). Prompt is the **partial-answer prompt** from `probe_answers.py`, not the strict `benchmark_rag.py` prompt the Setup line names. Indexes were reused from `rag_oct19v27b`, so **Embed s is the time to load the saved index**, not to embed. Condensed answers that refuse without the words NOT PRESENT ("The provided sources do not state...") are not counted in the NOT PRESENT row.

## Speed

| Site | Source | Docs | Pages | Chunks | Extract s | Embed s | Retrieval ms (avg) | Generation s (avg) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Anaconda Co. Smelter | Original PDFs (pypdf) | 242 | 7,997 | 7,933 | 389.5 | 9.2 | 62.9 | 4.07 |
| Anaconda Co. Smelter | Condensed (pymupdf) | 234 | 7,611 | 7,466 | 2.8 | 22.2 | 16.1 | 3.51 |
| Silver Bow Creek/Butte Area | Original PDFs (pypdf) | 732 | 12,901 | 13,068 | 577.8 | 68.2 | 57.4 | 4.49 |
| Silver Bow Creek/Butte Area | Condensed (pymupdf) | 728 | 12,882 | 13,060 | 7.2 | 68.6 | 19.8 | 4.80 |
| Milltown Reservoir Sediments | Original PDFs (pypdf) | 29 | 1,090 | 797 | 21.6 | 51.1 | 130.0 | 3.69 |
| Milltown Reservoir Sediments | Condensed (pymupdf) | 29 | 1,090 | 806 | 0.3 | 14.9 | 13.6 | 3.80 |

Extract = getting text out (pypdf at index time vs reading the condensed .txt files). Model loading is excluded; embedding and LLM load times are in the timing CSVs.

## Answer quality

| Metric | Original PDFs (pypdf) | Condensed (pymupdf) |
|---|---:|---:|
| Answers | 30 | 30 |
| Citations verified | 100% | 100% |
| Answers with at least one citation | 60% | 70% |
| NOT PRESENT | 5 | 4 |
| Avg answer length | 321 chars | 329 chars |
| Max answer length | 692 chars | 677 chars |
| Repetitions | 0 | 0 |

Correctness is graded by hand, as in the earlier experiments: fill in `grading_sheet.csv` (Good / Partial / Weak / Wrong for each answer).

## Do both sources retrieve the same documents?

| Site | Question | Shared docs in top-k | PDF-only docs | Condensed-only docs |
|---|---|---:|---|---|
| Anaconda Co. Smelter | Q0 | 2 | - | 08100007604.pdf |
| Anaconda Co. Smelter | Q1 | 3 | 08100017900.pdf | 08100007604.pdf |
| Anaconda Co. Smelter | Q2 | 3 | - | 08100007604.pdf |
| Anaconda Co. Smelter | Q3 | 4 | - | - |
| Anaconda Co. Smelter | Q4 | 2 | 08100014154.pdf | 08100007604.pdf, 08100017900.pdf |
| Anaconda Co. Smelter | Q5 | 3 | 08100007996.pdf, 08100017900.pdf, 081229145.pdf | 08100003986.pdf, 081025639.pdf |
| Anaconda Co. Smelter | Q6 | 4 | - | - |
| Anaconda Co. Smelter | Q7 | 2 | - | - |
| Anaconda Co. Smelter | Q8 | 4 | 081229145.pdf | 081987470.pdf |
| Anaconda Co. Smelter | Q9 | 3 | 081164438.pdf, 081186921.pdf, 081970923.pdf | 08100007969.pdf, 081970875.pdf |
| Silver Bow Creek/Butte Area | Q0 | 4 | 08100008371.pdf, 08100008395.pdf | 08100007227.pdf, 08100008417.pdf |
| Silver Bow Creek/Butte Area | Q1 | 2 | 08100007169.pdf, 08100008360.pdf, 08100008372.pdf, 08100008454.pdf | 08100007209.pdf, 08100007215.pdf, 08100008461.pdf |
| Silver Bow Creek/Butte Area | Q2 | 6 | - | - |
| Silver Bow Creek/Butte Area | Q3 | 4 | 08100008372.pdf | 08100008411.pdf, 08100008426.pdf |
| Silver Bow Creek/Butte Area | Q4 | 2 | 08100008360.pdf, 08100008372.pdf, 08100008386.pdf | 08100007215.pdf, 08100007230.pdf |
| Silver Bow Creek/Butte Area | Q5 | 5 | 081164442.pdf | 08100008455.pdf |
| Silver Bow Creek/Butte Area | Q6 | 4 | 08100008371.pdf, 08100008375.pdf | 08100008422.pdf, 08100014348.pdf |
| Silver Bow Creek/Butte Area | Q7 | 4 | 08100014230.pdf | 08100015283.pdf |
| Silver Bow Creek/Butte Area | Q8 | 4 | 08100008395.pdf, 08100008397.pdf | 08100008385.pdf, 08100008422.pdf |
| Silver Bow Creek/Butte Area | Q9 | 4 | 08100007099.pdf, 081551629.pdf | 081059637.pdf |
| Milltown Reservoir Sediments | Q0 | 4 | 081097885.pdf | - |
| Milltown Reservoir Sediments | Q1 | 1 | 08100010818.pdf | 081143085.pdf |
| Milltown Reservoir Sediments | Q2 | 2 | - | 081143085.pdf |
| Milltown Reservoir Sediments | Q3 | 3 | - | - |
| Milltown Reservoir Sediments | Q4 | 3 | - | - |
| Milltown Reservoir Sediments | Q5 | 2 | 081143085.pdf | - |
| Milltown Reservoir Sediments | Q6 | 2 | 081143085.pdf, 081189035.pdf | - |
| Milltown Reservoir Sediments | Q7 | 4 | - | - |
| Milltown Reservoir Sediments | Q8 | 4 | 08100013690.pdf, 08100013692.pdf | 081551844.pdf |
| Milltown Reservoir Sediments | Q9 | 5 | - | 08100013692.pdf |

## Answers

### Anaconda Co. Smelter (MTD093291656)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (4.31 s, citations verified): Mining began at the site at least 4,000 years ago when prehistoric people quarried chert for tools and weapons [Source 4]. Later, the Anaconda smelter was fired up in 1884 to process Butte ores into copper, zinc, manganese, lead, and other metals [Source 4, Source 5].

<sub>Sources: 081970820.pdf:p17 | 081962507.pdf:p9 | 081970820.pdf:p32 | 081970820.pdf:p15 | 081970820.pdf:p13 | 081970820.pdf:p33</sub>

*Condensed (pymupdf)* (4.84 s, citations verified): Mining began in the region with prehistoric people quarrying chert for tools and weapons at least 4,000 years ago [Source 1]. Later, gold strikes in 1862-63 led prospectors to the area, and by 1864, color was found along Silver Bow creek [Source 1]. The Anaconda smelter itself was fired up in 1884 [Source 1].

<sub>Sources: 081970820.pdf:p15 | 081962507.pdf:p9 | 08100007604.pdf:p1 | 081970820.pdf:p33 | 081970820.pdf:p32 | 081970820.pdf:p39</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (2.34 s, citations verified): ARCO and British Petroleum (BP) are identified as responsible companies [Source 5, Source 6]. The provided sources do not state how these companies were connected to the mining.

<sub>Sources: 08100007622.pdf:p4 | 081962507.pdf:p9 | 08100014154.pdf:p28 | 081962507.pdf:p10 | 081962507.pdf:p8 | 08100017900.pdf:p40</sub>

*Condensed (pymupdf)* (3.45 s, citations verified): ARCO (Atlantic Richfield) is identified as a party involved in the site's remediation [Source 3, Source 4]. One source mentions the company closed in 1980 [Source 5, Source 6]. Information regarding how these companies were specifically connected to the mining is NOT PRESENT.

<sub>Sources: 08100007622.pdf:p4 | 081962507.pdf:p9 | 08100007604.pdf:p1 | 08100014154.pdf:p27 | 081962507.pdf:p10 | 081962507.pdf:p8</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (7.06 s, citations verified): The provided sources do not document specific confirmed harms to human health, but they contain the following concerns and claims: *   **Affected Groups:** Concerns are raised regarding the toxic effects on smelter workers, their families, and other Anaconda residents [Source 4], as well as the neurological and developmental abilities of children [Source 5]. *   **Documented Risks:** A resident noted potential cancer risks from high arsenic and metals concentrations remaining in the soil [Source 6]. *   **General Impacts:** There are mentions of "deterioration of the environmental quality and health" for the exposed population [Source 2] and "societal issues" and sickness [Source 5].

<sub>Sources: 081962507.pdf:p9 | 08100007622.pdf:p4 | 081962507.pdf:p9 | 081962507.pdf:p10 | 081962507.pdf:p8 | 08100017900.pdf:p40</sub>

*Condensed (pymupdf)* (3.72 s, citations verified): Documented harms include potential cancer risks from high arsenic levels [Source 6] and effects on the neurological and developmental abilities of children [Source 5]. Affected parties include the population of the Anaconda area [Source 3], children in Anaconda [Source 5], and residents of local and distant communities exposed to mobile heavy metal toxins [Source 2].

<sub>Sources: 081962507.pdf:p9 | 08100007604.pdf:p1 | 08100007622.pdf:p4 | 081962507.pdf:p9 | 081962507.pdf:p8 | 08100017900.pdf:p39</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (6.13 s, citations verified): Public concerns include the potential for weather and climate change to disturb waste covered with clean soil, the risk of cancer from remaining high arsenic and metals concentrations, and the belief that the remediation solution prioritized cost over human health [Source 2]. Other concerns involve blowing slag contaminating remediated areas, the realism of the 2025 active cleanup goal, and the funding and enforcement of institutional controls [Source 1, Source 4]. Regarding the EPA's response, residents noted the EPA has been successful in keeping the community informed and providing an "outstanding" website to present technical information [Source 2].

<sub>Sources: 08100014154.pdf:p28 | 08100017900.pdf:p40 | 081962507.pdf:p10 | 08100014154.pdf:p26 | 08100017900.pdf:p39 | 08100007622.pdf:p4</sub>

*Condensed (pymupdf)* (5.38 s, citations verified): Public concerns include the potential for weather and climate change to disturb waste covered with clean soil, the cancer risk from leaving high arsenic and metal concentrations in place, and the belief that cost was prioritized over human health [Source 5]. Other concerns involve blowing slag contaminating remediated areas and the water treatment facility, the need for revegetation to prevent erosion and dust, and the realism of the 2025 active cleanup goal [Source 3]. The provided sources do not state how the EPA responded to these specific concerns.

<sub>Sources: 08100017900.pdf:p39 | 08100014154.pdf:p27 | 08100014154.pdf:p26 | 08100007622.pdf:p4 | 08100017900.pdf:p39 | 081962507.pdf:p10</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (4.16 s, citations verified): The provided sources do not explain how the cleanup plan changed over time or the reasons for such changes. They mention that a 2020 partial consent decree resolved many issues [Source 5, Source 6] and that approximately $470 million has been spent on cleanup over 37 years [Source 4], but specific plan evolutions are NOT PRESENT.

<sub>Sources: 081962507.pdf:p10 | 081962507.pdf:p9 | 08100007622.pdf:p4 | 081962507.pdf:p8 | 08100014154.pdf:p28 | 08100014154.pdf:p27</sub>

*Condensed (pymupdf)* (3.61 s, citations verified): The provided sources do not describe how the cleanup plan changed over time or the reasons for such changes. They mention that most on-site remedial action has been completed [Source 2] and that approximately $470 million has been spent on cleanup over 37 years [Source 4], but specific plan evolutions are NOT PRESENT.

<sub>Sources: 08100007622.pdf:p4 | 08100017900.pdf:p39 | 081962507.pdf:p10 | 081962507.pdf:p8 | 081962507.pdf:p9 | 08100007604.pdf:p1</sub>

**Q5. What are the residential soil action levels for arsenic and lead in Anaconda, and what arsenic level applies to commercial properties?**

*Original PDFs (pypdf)* (3.18 s, citations verified): The residential soil action levels are 250 mg/kg (or ppm) for arsenic [Source 3, Source 4] and 400 mg/kg for lead [Source 3]. Information regarding the arsenic level for commercial properties is NOT PRESENT.

<sub>Sources: 08100009576.pdf:p4 | 08100014154.pdf:p15 | 08100007969.pdf:p14 | 081229145.pdf:p19 | 08100007996.pdf:p5 | 08100017900.pdf:p50</sub>

*Condensed (pymupdf)* (3.23 s, citations verified): Residential soil action levels are 250 mg/kg for arsenic and 400 mg/kg for lead [Source 4]. For commercial/industrial areas, soils exceeding 500 ppm of arsenic must be covered or treated [Source 3].

<sub>Sources: 08100009576.pdf:p4 | 08100007969.pdf:p10 | 081025639.pdf:p4 | 08100007969.pdf:p15 | 08100003986.pdf:p3 | 08100014154.pdf:p15</sub>

**Q6. How did the residential cleanup criteria in the Community Soils Operable Unit change between the 1996 ROD and the 2013 ROD Amendment?**

*Original PDFs (pypdf)* (4.77 s, citations verified): The 1996 ROD focused on cleaning up residential soils exceeding 250 ppm arsenic through removal, replacement with clean soil, or other measures like capping and tilling [Source 1, Source 2]. The 2013 ROD Amendment expanded this remedy by adding cleanup levels for lead in soils and for both arsenic and lead in accessible interior dust with a complete exposure pathway [Source 5].

<sub>Sources: 081549208.pdf:p26 | 08100011980.pdf:p26 | 08100017900.pdf:p6 | 08100011981.pdf:p20 | 08100017900.pdf:p15 | 08100011981.pdf:p13</sub>

*Condensed (pymupdf)* (3.52 s, citations verified): The 1996 ROD specified a residential action level of 250 ppm arsenic for cleaning up current residential soils [Source 3, Source 5]. The provided sources do not state the specific residential cleanup criteria established in the 2013 ROD Amendment.

<sub>Sources: 08100011981.pdf:p13 | 08100011981.pdf:p20 | 08100011980.pdf:p26 | 08100011981.pdf:p15 | 081549208.pdf:p26 | 08100017900.pdf:p6</sub>

**Q7. In ATSDR's blood lead and urine arsenic exposure investigation in Anaconda, how many children under 7 had detectable blood lead, and what was the range?**

*Original PDFs (pypdf)* (4.39 s, citations verified): All participants tested had measurable lead in the blood [Source 1]. While the sources state that all 18 children younger than 6 years old measured a blood lead level below the 5 µg/dL follow-up level [Source 4, Source 5], they do not provide the specific number of children under 7 with detectable lead or the range of those levels.

<sub>Sources: 08100007969.pdf:p9 | 08100007969.pdf:p7 | 08100007996.pdf:p5 | 08100007996.pdf:p4 | 08100007969.pdf:p38 | 08100007969.pdf:p26</sub>

*Condensed (pymupdf)* (3.94 s, citations verified): All 18 children younger than 6 years old who participated in the testing events measured a blood lead level (BLL) below the 5 µg/dL follow-up level [Source 2, Source 4]. The sources do not provide the specific number of children under 7 with detectable blood lead or the range of those levels.

<sub>Sources: 08100007969.pdf:p7 | 08100007969.pdf:p38 | 08100007969.pdf:p9 | 08100007996.pdf:p4 | 08100007969.pdf:p10 | 08100007996.pdf:p5</sub>

**Q8. How tall is the Anaconda smelter stack, and when was it completed?**

*Original PDFs (pypdf)* (3.45 s, citations verified): The Anaconda smelter stack is 585 feet tall [Source 3, Source 4]. It was constructed in 1917-18 [Source 3], though another source states it was built in 1919 [Source 4].

<sub>Sources: 08100010896.pdf:p1 | 081025639.pdf:p11 | 081970820.pdf:p29 | 081229145.pdf:p12 | 081114309.pdf:p14 | 081114309.pdf:p12</sub>

*Condensed (pymupdf)* (2.63 s, citations verified): The Anaconda smelter stack is 585 feet high [Source 2, Source 6] and was constructed in 1917-18 [Source 2].

<sub>Sources: 08100010896.pdf:p1 | 081970820.pdf:p28 | 081987470.pdf:p4 | 081114309.pdf:p38 | 081025639.pdf:p11 | 081114309.pdf:p14</sub>

**Q9. Which PFAS compounds (e.g., PFOA, PFOS) were detected at the site, and at what concentrations?**

*Original PDFs (pypdf)* (0.92 s, citations verified): NOT PRESENT

<sub>Sources: 08100017900.pdf:p44 | 081025639.pdf:p22 | 081970923.pdf:p44 | 081186921.pdf:p42 | 08100008870.pdf:p46 | 081164438.pdf:p36</sub>

*Condensed (pymupdf)* (0.79 s, citations verified): NOT PRESENT

<sub>Sources: 081970875.pdf:p49 | 081025639.pdf:p22 | 08100017900.pdf:p43 | 08100007969.pdf:p18 | 08100008870.pdf:p44 | 081025639.pdf:p25</sub>

### Silver Bow Creek/Butte Area (MTD980502777)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (4.07 s, citations verified): Mining occurred for hundreds of years [Source 1, Source 4, Source 6], and ore was mined to electrify the country and provide materials for national defense during WWI and WWII [Source 1, Source 2, Source 3, Source 4, Source 6]. The sources do not provide a specific start date for mining.

<sub>Sources: 08100008388.pdf:p3 | 08100008406.pdf:p2 | 08100008360.pdf:p1 | 08100008371.pdf:p3 | 08100007280.pdf:p38 | 08100008395.pdf:p2</sub>

*Condensed (pymupdf)* (3.89 s, citations verified): Mining occurred for hundreds of years [Source 3], and ore was mined on the Butte Hill [Source 4]. The materials mined included copper [Source 2] and minerals necessary to build materials for national defense during times of war [Source 1, Source 4], as well as materials used for electrical and communication systems [Source 4].

<sub>Sources: 08100008406.pdf:p2 | 08100007280.pdf:p38 | 08100008388.pdf:p3 | 08100008360.pdf:p1 | 08100008417.pdf:p5 | 08100007227.pdf:p9</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (3.69 s, citations verified): ARCO (also referred to as Arco/BP) is identified as a Potentially Responsible Party [Source 2, Source 6]. The sources do not explicitly describe how the company was connected to the mining, though they mention ore mined on the Butte Hill was used for U.S. electrical and communication systems and national defense [Source 2, Source 6].

<sub>Sources: 08100008372.pdf:p3 | 08100008402.pdf:p2 | 08100008454.pdf:p6 | 08100007168.pdf:p5 | 08100007169.pdf:p4 | 08100008360.pdf:p1</sub>

*Condensed (pymupdf)* (5.96 s, citations verified): The Anaconda Company is identified as having a history of consolidating individuals and businesses and purchasing neighborhoods of homes to establish the Berkeley and Continental pits for commercial enterprise [Source 1, Source 5]. ARCO is identified as a Potentially Responsible Party involved in a $37 million buy-out on cleanup, a $49 million Allocation Agreement, and a Term Sheet Agreement to address health issues and repair Butte's Storm Sewer System [Source 4, Source 6]. Montana Resources is mentioned as a company that will eventually bring four to seven million gallons of water a day to Butte [Source 2].

<sub>Sources: 08100007209.pdf:p6 | 08100008461.pdf:p3 | 08100007168.pdf:p5 | 08100008402.pdf:p2 | 08100007215.pdf:p4 | 08100008402.pdf:p6</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (5.07 s, citations verified): Documented health concerns include cancers, specifically ovarian and bladder cancer [Source 1, Source 4]. Contaminants of concern in Butte soils include lead, arsenic, mercury, cadmium, and crystalline silica [Source 1, Source 4]. Affected populations include children who may play in stormwater ponds [Source 1], the elderly [Source 1], low-income citizens living in substandard housing [Source 5], and residents/disabled individuals living over a contaminated groundwater plume [Source 6].

<sub>Sources: 08100007167.pdf:p5 | 08100008461.pdf:p3 | 08100013420.pdf:p4 | 08100007226.pdf:p4 | 08100007218.pdf:p3 | 08100008451.pdf:p3</sub>

*Condensed (pymupdf)* (4.71 s, citations verified): Documented health concerns include cancers (specifically ovarian and bladder) [Source 1, Source 5]. Contaminants of concern in Butte soils include lead, arsenic, mercury, cadmium, and crystalline silica [Source 1, Source 5]. Affected populations include children who may play in stormwater ponds [Source 1], the elderly and disabled living over the Parrot Plume [Source 3], and low-income citizens in substandard housing [Source 6].

<sub>Sources: 08100007167.pdf:p5 | 08100008461.pdf:p3 | 08100008451.pdf:p3 | 08100013420.pdf:p4 | 08100007226.pdf:p4 | 08100007218.pdf:p3</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (5.40 s, citations verified): Public concerns include the use of "dirty dirt" or "dirty fill" in the center of Butte [Source 3, 5], the effectiveness and protectiveness of action levels [Source 5], and the quality of the "failed Consent Decree Cleanup and Restoration" [Source 4]. Some citizens described the proposal for the Butte Priority Soils Operable Unit Proposed Record of Decision Amendment as "incompetent and inferior" [Source 6]. The EPA responded that data indicates the cleanup has been effective and that they are "always evaluating the work" [Source 3].

<sub>Sources: 08100008454.pdf:p6 | 08100008372.pdf:p3 | 08100013420.pdf:p5 | 08100008389.pdf:p1 | 08100013420.pdf:p1 | 08100007175.pdf:p2</sub>

*Condensed (pymupdf)* (7.40 s, citations verified): Public concerns include whether action levels are protective of human health (especially children) [Source 1], the use of "dirty fill" or "toxic dirt" [Source 1], and the belief that the cleanup is being done "on the cheap" [Source 4] via an "incompetent and inferior proposal" [Source 6]. Community members expressed frustration over a lack of progress, noting that despite agreements, "no shovel of dirt moved" [Source 1]. Regarding the EPA's response, one source mentions the EPA provides "canned form letter" responses to comments [Source 6], while an EPA Senior Advisor stated the agency "owns" past actions and aims to "effect completing this remedial action" [Source 5].

<sub>Sources: 08100013420.pdf:p1 | 08100008454.pdf:p6 | 08100008389.pdf:p1 | 08100008426.pdf:p3 | 08100008411.pdf:p3 | 08100007175.pdf:p1</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (4.94 s, citations verified): The provided sources do not explicitly detail how the cleanup plan changed over time, but they note that a 2006 Record of Decision was based on premises—that Silver Bow Creek was "sewer" and that cleaning the creek and corridor was "technically impracticable"—which a source claims have since been proven "totally false and inaccurate" [Source 5]. Additionally, one source mentions that the agency operated under "wrong assumptions" for a long time, specifically regarding the presence of smelting [Source 6].

<sub>Sources: 08100008372.pdf:p3 | 08100013420.pdf:p5 | 08100008401.pdf:p3 | 08100008386.pdf:p2 | 08100008360.pdf:p1 | 08100013420.pdf:p4</sub>

*Condensed (pymupdf)* (5.07 s, citations verified): The provided sources do not explicitly detail how the overall cleanup plan changed over time or the specific reasons for those changes. They do mention that the creek was changed by ARCO between Texas Avenue and Montana Street [Source 3] and that some community members believe the EPA operated under "wrong assumptions" for a long time regarding smelting in Butte [Source 2]. Additionally, one source notes that the "historic designation of the whole area" may have held back the cleanup [Source 6].

<sub>Sources: 08100013420.pdf:p1 | 08100013420.pdf:p4 | 08100007230.pdf:p12 | 08100007230.pdf:p9 | 08100008401.pdf:p3 | 08100007215.pdf:p5</sub>

**Q5. When was placer gold discovered at Butte, and when did open-pit mining at the Berkeley Pit begin?**

*Original PDFs (pypdf)* (3.31 s, citations verified): Placer gold was first discovered near Butte in 1864 [Source 1, Source 5]. Open-pit mining at the Berkeley Pit began in 1955 [Source 1, Source 2, Source 5, Source 6].

<sub>Sources: 081867824.pdf:p11 | 082224750.pdf:p18 | 08100008406.pdf:p2 | 081164442.pdf:p23 | 081394621.pdf:p4 | 08100008427.pdf:p9</sub>

*Condensed (pymupdf)* (4.34 s, citations verified): Gold was discovered near Butte in 1864 [Source 1, Source 6], and the first recorded placer mining operations began on Silver Bow Creek in 1864 [Source 2]. Open-pit mining at the Berkeley Pit commenced in 1955 [Source 1, Source 2, Source 4, Source 5].

<sub>Sources: 081867824.pdf:p11 | 081394621.pdf:p4 | 08100008406.pdf:p2 | 08100008427.pdf:p9 | 082224750.pdf:p18 | 08100008455.pdf:p1</sub>

**Q6. When did mining at the Berkeley Pit stop, and what happened to groundwater afterward?**

*Original PDFs (pypdf)* (6.32 s, citations verified): Mining ended in Butte, as it had been known for 100 years, when the East Continental Pit and Berkeley Pit were closed [Source 1, Source 2, Source 3, Source 6]. Following the decision to shut off underground pumps in the Kelley Mine, flooding occurred in the Berkeley Pit and Butte mines [Source 1, Source 2, Source 3]. Consequently, water is returning to its original state after the mines had been dewatered and pumped down to 1,000 feet above sea level for the past 100 years [Source 1, Source 2].

<sub>Sources: 08100008397.pdf:p3 | 08100008371.pdf:p3 | 08100008388.pdf:p3 | 08100008402.pdf:p4 | 08100008401.pdf:p3 | 08100008375.pdf:p2</sub>

*Condensed (pymupdf)* (5.91 s, citations verified): Mining at the Berkeley Pit permanently closed in October 1982 [Source 4]. Afterward, the Atlantic Richfield/British Petroleum Company shut off underground mine pumps in the Kelley Mine on April 22, 1982, which caused the Berkeley Pit and Butte mine flooding [Source 3, Source 4, Source 5]. This resulted in the return of water to its original state, with the Berkeley Pit eventually containing between 38 billion [Source 1] and 52 billion gallons [Source 4] of toxic water.

<sub>Sources: 08100008402.pdf:p4 | 08100008401.pdf:p3 | 08100008422.pdf:p8 | 08100014348.pdf:p2 | 08100008397.pdf:p3 | 08100008388.pdf:p3</sub>

**Q7. What residential soil lead action level does EPA use in Butte, and why does EPA say it is protective even though Anaconda uses 400 ppm?**

*Original PDFs (pypdf)* (4.94 s, citations verified): EPA uses a risk-based residential soil lead action level of 1,200 mg/kg (or ppm) in Butte [Source 1, Source 5, Source 6]. The provided sources do not contain an EPA explanation as to why this level is protective despite Anaconda using 400 ppm; they only note that the EPA stated it would work with stakeholders to ensure assistance is not hindered by the Butte action level [Source 3].

<sub>Sources: 08100007167.pdf:p5 | 08100008367.pdf:p3 | 08100008367.pdf:p2 | 08100007174.pdf:p1 | 08100014152.pdf:p2 | 08100014230.pdf:p2</sub>

*Condensed (pymupdf)* (5.27 s, citations verified): EPA uses a risk-based residential soil lead action level of 1,200 ppm in Butte [Source 6]. While sources from community advocates argue this is too high compared to Anaconda's 400 ppm [Source 1, Source 2, Source 4], the provided EPA response does not explicitly explain why 1,200 ppm is protective relative to Anaconda; it only states that the Butte residential soil action levels are "risk-based" [Source 6].

<sub>Sources: 08100007167.pdf:p5 | 08100008367.pdf:p2 | 08100008367.pdf:p3 | 08100007174.pdf:p1 | 08100015283.pdf:p1 | 08100014152.pdf:p2</sub>

**Q8. Why is Atlantic Richfield responsible for mining contamination in Butte?**

*Original PDFs (pypdf)* (6.30 s, citations verified): Atlantic Richfield (now British Petroleum Company) is considered totally responsible for the cleanup under State Laws, Superfund law, and the Montana Constitution [Source 2, 4, 5, 6]. They made the decisions to close the Anaconda Smelter, the Butte Mines, the East Continental Pit, and the Berkeley Pit [Source 2, 4, 5, 6]. Additionally, they shut off the underground mine pumps at the Kelley Mine, which caused the flooding of the Butte mine and the Berkeley Pit [Source 2, 3, 4, 5, 6].

<sub>Sources: 08100008412.pdf:p3 | 08100008388.pdf:p3 | 08100008390.pdf:p2 | 08100008397.pdf:p3 | 08100008395.pdf:p2 | 08100007280.pdf:p32</sub>

*Condensed (pymupdf)* (4.62 s, citations verified): Atlantic Richfield (now British Petroleum Company) is considered totally responsible for the cleanup because they decided to close the Butte Mines, the Anaconda Smelter, the Berkeley Pit, and the East Continental Pit [Source 2, 3, 6]. Additionally, they shut off the underground mine pumps at the Kelley Mine, which caused the flooding of the Butte mine and the Berkeley Pit [Source 2, 3, 6].

<sub>Sources: 08100008412.pdf:p3 | 08100008422.pdf:p8 | 08100008388.pdf:p3 | 08100008385.pdf:p1 | 08100008390.pdf:p1 | 08100007280.pdf:p32</sub>

**Q9. Which PFAS compounds (e.g., PFOA, PFOS) were detected at the site, and at what concentrations?**

*Original PDFs (pypdf)* (0.82 s, citations verified): NOT PRESENT

<sub>Sources: HQ129328.pdf:p9 | 08100007283.pdf:p5 | 081394621.pdf:p26 | 081551629.pdf:p25 | 08100008109.pdf:p9 | 08100007099.pdf:p26</sub>

*Condensed (pymupdf)* (0.79 s, citations verified): NOT PRESENT

<sub>Sources: 08100007283.pdf:p5 | 081059637.pdf:p42 | 08100008109.pdf:p9 | 081394621.pdf:p26 | HQ129328.pdf:p9 | HQ129328.pdf:p10</sub>

### Milltown Reservoir Sediments (MTD980717565)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (5.01 s, citations verified): Mining and milling of deeper copper and silver ores began in Butte and Anaconda during the late 1880s [Source 2]. These operations released mining and milling wastes containing arsenic and various unrecovered metals into local creeks, which were then transported downstream to the Clark Fork River and the Milltown Reservoir [Source 1, Source 2].

<sub>Sources: 08100020231.pdf:p5 | 081097885.pdf:p24 | 081551844.pdf:p45 | 081143085.pdf:p29 | 081189035.pdf:p16 | 081551844.pdf:p45</sub>

*Condensed (pymupdf)* (4.88 s, citations verified): The provided sources do not state when mining began specifically at the Milltown Reservoir Sediments site or what was mined there; they only describe the site as the area encompassed by the former Milltown dam and reservoir [Source 6]. The sources do note that mining for gold, silver, copper, and other metals occurred in the Butte and Anaconda areas [Source 2], with wastes from those locations being transported downstream to the reservoir [Source 1].

<sub>Sources: 081551844.pdf:p13 | 081143085.pdf:p29 | 081189035.pdf:p16 | 081551844.pdf:p45 | 081551844.pdf:p45 | 08100020231.pdf:p5</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (1.06 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p46 | 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 08100010818.pdf:p27 | 081551844.pdf:p49</sub>

*Condensed (pymupdf)* (0.65 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081143085.pdf:p50 | 081551844.pdf:p35 | 081551844.pdf:p47</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (4.12 s, citations verified): The provided sources do not document specific harms to human health or identify individuals who were affected; however, they note that groundwater monitoring shows arsenic concentrations continue to exceed the groundwater standard [Source 3]. Additionally, a waste monitoring well at an on-site repository adjacent to the bluff has had arsenic exceedances [Source 1].

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p49 | 081189035.pdf:p40 | 081551844.pdf:p46 | 081551844.pdf:p45</sub>

*Condensed (pymupdf)* (3.54 s, citations verified): Human health risks are generally acceptable for recreators (children at parks, tubers, and fishermen) and ranch or farm workers, as no residential development exists within the floodplain [Source 1]. However, risks may be unacceptable in areas where residential development has occurred or may occur in the future on historically irrigated lands [Source 1].

<sub>Sources: 081143085.pdf:p50 | 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081189035.pdf:p40 | 081551844.pdf:p47</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (6.15 s, citations verified): Public concerns regarding the Milltown Reservoir Sediments (MRSOU) cleanup include poor vegetation at the former bypass channel [Source 1, 4], arsenic exceedances in a waste monitoring well at an on-site repository [Source 1, 4], and the need for clearer signage and updated information on groundwater arsenic for new residents and visitors [Source 5]. Other suggestions included removing old bridge piers in the confluence area and tidying up remnants like dilapidated signage and plastic fencing [Source 5, 6]. The provided sources do not state how the EPA responded to these specific concerns.

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p46 | 081551844.pdf:p45 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

*Condensed (pymupdf)* (5.90 s, citations verified): Public concerns regarding the Milltown Reservoir Sediments (MRSOU) include poor vegetation at the former bypass channel [Source 2], arsenic exceedances in a waste monitoring well at an on-site repository [Source 2], and the need for more native shrubs [Source 2]. Other suggestions included removing old bridge piers in the confluence area, tidying up remnants like dilapidated signage and plastic fencing, and improving signage to inform new residents and visitors of the site's history [Source 5]. The provided sources do not state how the EPA responded to these specific concerns.

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p47 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (0.75 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p46 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

*Condensed (pymupdf)* (1.78 s, citations verified): The provided sources do not contain information regarding how the cleanup plan changed over time or the reasons for any such changes.

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p47 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

**Q5. How was arsenic contamination at Milltown first discovered?**

*Original PDFs (pypdf)* (2.88 s, citations verified): Arsenic contamination at Milltown was first discovered in 1981 when local public health authorities found it in drinking water wells at concentrations that exceeded the federal drinking water standard [Source 3].

<sub>Sources: 08100020231.pdf:p5 | 081551844.pdf:p45 | 081551844.pdf:p14 | 08100020231.pdf:p5 | 081551844.pdf:p45 | 081143085.pdf:p29</sub>

*Condensed (pymupdf)* (2.63 s, citations verified): Arsenic contamination at Milltown was first discovered in 1981 when local public health authorities found it in drinking water wells at concentrations that exceeded the federal drinking water standard [Source 2].

<sub>Sources: 08100020231.pdf:p5 | 081551844.pdf:p13 | 08100020231.pdf:p38 | 081551844.pdf:p43 | 081551844.pdf:p13 | 081551844.pdf:p45</sub>

**Q6. Where did the contaminated sediments behind Milltown Dam come from?**

*Original PDFs (pypdf)* (5.93 s, citations verified): Contaminated sediments were transported to the Milltown Reservoir by a major flood in 1908, which mobilized large quantities of metals and arsenic from the Butte and Anaconda areas [Source 4]. These contaminants originated from mining and milling wastes disposed of into local creeks in the Clark Fork River Basin headwaters from the late 1860s into the 20th century [Source 1, Source 4, Source 5]. Much of this contaminated sediment was deposited in the reservoir's backwater area created by the dam [Source 5].

<sub>Sources: 08100020231.pdf:p5 | 081143085.pdf:p29 | 081551844.pdf:p45 | 08100020231.pdf:p5 | 081551844.pdf:p13 | 081189035.pdf:p16</sub>

*Condensed (pymupdf)* (5.65 s, citations verified): Contaminated sediments containing arsenic and metals were routinely disposed of into local creeks in the headwaters of the Clark Fork River Basin by mining companies in the Butte area from the late 1860s into the 20th century [Source 1]. These wastes were carried downstream into the upper Clark Fork River, and a major flood event in 1908 mobilized large quantities of these sediments, transporting them to the Milltown Reservoir where they were deposited in the backwater area created by the dam [Source 1].

<sub>Sources: 081551844.pdf:p13 | 08100020231.pdf:p5 | 08100020231.pdf:p38 | 081551844.pdf:p44 | 081551844.pdf:p44 | 08100020231.pdf:p15</sub>

**Q7. How much contaminated sediment was removed from the reservoir, where was it disposed of, and when was the dam removed?**

*Original PDFs (pypdf)* (7.23 s, citations verified): A total of 2,331,956 cubic yards of sediment were removed from SAA I [Source 1] (also cited as 2.3 million cubic yards [Source 3, 4, 6]), and this material was disposed of at the Opportunity Ponds disposal area at the Anaconda Smelter site [Source 1, 3, 4, 6]. Additionally, approximately 584,000 cubic yards of reservoir sediment were excavated to form a bypass channel and relocated to Opportunity Ponds [Source 1, 3, 4]. Final dam removal was completed in March 2009 [Source 1, 3].

<sub>Sources: 081551844.pdf:p25 | 081097885.pdf:p9 | 08100020231.pdf:p15 | 08100010818.pdf:p15 | 08100020231.pdf:p38 | 08100020231.pdf:p15</sub>

*Condensed (pymupdf)* (9.08 s, citations verified): A total of 2.3 million [Source 1] (or 2,331,956 [Source 6]) cubic yards of SAA I sediment, plus approximately 584,000 cubic yards of reservoir sediment from the bypass channel excavation [Source 1, 2, 6], were disposed of at the Opportunity Ponds at the Anaconda Co. Smelter site [Source 1, 2, 6]. Additionally, SAA III-b and SAA IV sediments and dam demolition debris were placed in the Right Bank and Tunnel Pond repositories [Source 1, 6], while some SAA IV and V sediments were stored in a new repository built atop the Upland Disposal site [Source 1, 6]. The PRPs completed final removal of the Milltown Dam in March 2009 [Source 3].

<sub>Sources: 08100020231.pdf:p15 | 08100010818.pdf:p15 | 08100020231.pdf:p15 | 081097885.pdf:p9 | 08100020231.pdf:p39 | 081551844.pdf:p25</sub>

**Q8. When was the Record of Decision for the Milltown Reservoir Sediments Operable Unit signed?**

*Original PDFs (pypdf)* (2.76 s, citations verified): The EPA released the Record of Decision (ROD) for the Milltown Reservoir Sediments Operable Unit (MRSOU) in December 2004 [Source 1, Source 3].

<sub>Sources: 081210580.pdf:p8 | 081097884.pdf:p28 | 081097885.pdf:p30 | 08100013690.pdf:p16 | 08100020231.pdf:p5 | 08100013692.pdf:p13</sub>

*Condensed (pymupdf)* (2.90 s, citations verified): The provided sources do not state the specific date the Record of Decision (ROD) for the Milltown Reservoir Sediments Operable Unit was signed; they only note that the EPA released the ROD [Source 1].

<sub>Sources: 081210580.pdf:p8 | 081097885.pdf:p30 | 081097884.pdf:p28 | 08100020231.pdf:p5 | 081551844.pdf:p11 | 081210580.pdf:p8</sub>

**Q9. Which PFAS compounds (e.g., PFOA, PFOS) were detected at the site, and at what concentrations?**

*Original PDFs (pypdf)* (1.02 s, citations verified): NOT PRESENT

<sub>Sources: 08100013689.pdf:p5 | 08100013691.pdf:p4 | 08100013691.pdf:p4 | 081890535.pdf:p4 | 08100013695.pdf:p4 | 08100009361.pdf:p4</sub>

*Condensed (pymupdf)* (0.99 s, citations verified): NOT PRESENT

<sub>Sources: 081890535.pdf:p4 | 08100009361.pdf:p4 | 08100013692.pdf:p4 | 08100013691.pdf:p4 | 08100013695.pdf:p4 | 08100013689.pdf:p5</sub>

