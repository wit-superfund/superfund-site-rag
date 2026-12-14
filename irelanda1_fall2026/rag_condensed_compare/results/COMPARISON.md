# RAG: original PDFs vs condensed text

**Setup:** embeddings `e5-mistral-7b`, LLM `gemma4-12b`, top-k 6, chunks 2400/300 chars, first 50 pages per document (0 = all), GPU NVIDIA A100-SXM4-80GB. Same prompt, retrieval and citation check as `benchmark_rag.py`.

## Speed

| Site | Source | Docs | Pages | Chunks | Extract s | Embed s | Retrieval ms (avg) | Generation s (avg) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Anaconda Co. Smelter | Original PDFs (pypdf) | 242 | 7,997 | 7,933 | 561.5 | 607.2 | 51.2 | 5.16 |
| Anaconda Co. Smelter | Condensed (pymupdf_smart) | 226 | 7,260 | 7,096 | 1.7 | 530.2 | 35.2 | 3.90 |
| Silver Bow Creek/Butte Area | Original PDFs (pypdf) | 732 | 12,901 | 13,068 | 807.6 | 1,323.9 | 48.5 | 7.14 |
| Silver Bow Creek/Butte Area | Condensed (pymupdf_smart) | 672 | 11,297 | 10,987 | 4.5 | 944.4 | 39.9 | 5.15 |
| Milltown Reservoir Sediments | Original PDFs (pypdf) | 29 | 1,090 | 797 | 26.6 | 75.0 | 32.6 | 1.64 |
| Milltown Reservoir Sediments | Condensed (pymupdf_smart) | 29 | 1,090 | 831 | 0.2 | 80.4 | 21.2 | 0.68 |

Extract = getting text out (pypdf at index time vs reading the condensed .txt files). Model loading is excluded; embedding and LLM load times are in the timing CSVs.

## Answer quality

| Metric | Original PDFs (pypdf) | Condensed (pymupdf_smart) |
|---|---:|---:|
| Answers | 15 | 15 |
| Citations verified | 100% | 100% |
| Answers with at least one citation | 60% | 40% |
| NOT PRESENT | 5 | 8 |
| Avg answer length | 273 chars | 186 chars |
| Max answer length | 684 chars | 551 chars |
| Repetitions | 0 | 0 |

Correctness is graded by hand, as in the earlier experiments: fill in `grading_sheet.csv` (Good / Partial / Weak / Wrong for each answer).

## Do both sources retrieve the same documents?

| Site | Question | Shared docs in top-k | PDF-only docs | Condensed-only docs |
|---|---|---:|---|---|
| Anaconda Co. Smelter | Q0 | 2 | - | 08100007604.pdf |
| Anaconda Co. Smelter | Q1 | 3 | 08100007622.pdf | 08100007604.pdf |
| Anaconda Co. Smelter | Q2 | 2 | 08100007622.pdf | 08100007604.pdf |
| Anaconda Co. Smelter | Q3 | 3 | 08100007622.pdf | - |
| Anaconda Co. Smelter | Q4 | 2 | 08100007622.pdf | 08100017900.pdf |
| Silver Bow Creek/Butte Area | Q0 | 3 | 08100007280.pdf, 08100008371.pdf, 08100008388.pdf | 08100008417.pdf, 08100008422.pdf, 08100008463.pdf |
| Silver Bow Creek/Butte Area | Q1 | 4 | 08100007169.pdf, 08100008372.pdf | 08100007209.pdf, 08100008463.pdf |
| Silver Bow Creek/Butte Area | Q2 | 5 | 08100007226.pdf | 08100008463.pdf |
| Silver Bow Creek/Butte Area | Q3 | 3 | 08100007175.pdf, 08100008372.pdf | 08100007209.pdf, 08100008411.pdf |
| Silver Bow Creek/Butte Area | Q4 | 3 | 08100008372.pdf, 08100008401.pdf | 08100007209.pdf, 08100008454.pdf |
| Milltown Reservoir Sediments | Q0 | 4 | 08100020231.pdf | - |
| Milltown Reservoir Sediments | Q1 | 2 | - | 081189035.pdf |
| Milltown Reservoir Sediments | Q2 | 2 | - | - |
| Milltown Reservoir Sediments | Q3 | 2 | 08100020231.pdf | 081143085.pdf |
| Milltown Reservoir Sediments | Q4 | 3 | - | - |

## Answers

### Anaconda Co. Smelter (MTD093291656)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (4.52 s, citations verified): The Anaconda smelter was fired up in 1884 [Source 4]. The reduction works processed Butte ores into copper, zinc, manganese, lead, and other metals [Source 5].

<sub>Sources: 081970820.pdf:p17 | 081962507.pdf:p9 | 081970820.pdf:p32 | 081970820.pdf:p15 | 081970820.pdf:p13 | 081970820.pdf:p33</sub>

*Condensed (pymupdf_smart)* (0.70 s, citations verified): NOT PRESENT

<sub>Sources: 081962507.pdf:p10 | 081970820.pdf:p15 | 081962507.pdf:p8 | 081970820.pdf:p32 | 081970820.pdf:p13 | 08100007604.pdf:p1</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (4.21 s, citations verified): ARCO and British Petroleum (BP) are identified as companies involved with the site [Source 5]. The documents mention that the company (the smelter) closed in 1980 [Source 4, Source 5].

<sub>Sources: 08100007622.pdf:p4 | 081962507.pdf:p9 | 08100014154.pdf:p28 | 081962507.pdf:p10 | 081962507.pdf:p8 | 08100017900.pdf:p40</sub>

*Condensed (pymupdf_smart)* (5.03 s, citations verified): Atlantic Richfield (ARCO) and BP are identified as responsible companies [Source 2, Source 5]. The documents mention that ARCO/BP are involved in the remediation and that the county should receive compensation from them for waste dumped on the county's land [Source 5].

<sub>Sources: 081962507.pdf:p9 | 08100014154.pdf:p28 | 08100007604.pdf:p1 | 081962507.pdf:p8 | 08100017900.pdf:p39 | 08100017900.pdf:p39</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (6.38 s, citations verified): A study has been requested to evaluate the toxic effects on workers at the smelter, their families, and others living in Anaconda from the start of the mine until 1980 and from 1980 to the present [Source 4]. Additionally, there are questions regarding the effect of toxic chemicals on the neurological and developmental abilities of children in Anaconda [Source 5].

<sub>Sources: 081962507.pdf:p9 | 08100007622.pdf:p4 | 081962507.pdf:p9 | 081962507.pdf:p10 | 081962507.pdf:p8 | 08100017900.pdf:p40</sub>

*Condensed (pymupdf_smart)* (6.45 s, citations verified): A study has been suggested to evaluate the toxic effects on workers at the smelter, their families, and others living in Anaconda from the start of the mine until its closure in 1980 and from 1980 to the present [Source 3]. Additionally, there are concerns regarding the potential cancer risk from relatively high arsenic levels in remaining contaminated soil [Source 6].

<sub>Sources: 081962507.pdf:p9 | 081962507.pdf:p9 | 081962507.pdf:p10 | 081962507.pdf:p8 | 08100007604.pdf:p1 | 08100017900.pdf:p39</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (9.96 s, citations verified): The public raised concerns regarding slag blowing across the highway, the potential for weather to disturb waste covered with clean soil, and the risk of cancer from high arsenic levels in remaining soil [Source 2, Source 4]. Residents also expressed concerns about the 2025 active cleanup goal being unrealistic, the lack of adequate funding for institutional controls, and the loss of institutional knowledge as key personnel retire [Source 4]. In response, the EPA has been described as successful in keeping the community informed through a new website and technical information presentation, though some residents noted communication challenges with workers [Source 2, Source 5].

<sub>Sources: 08100014154.pdf:p28 | 08100017900.pdf:p40 | 081962507.pdf:p10 | 08100014154.pdf:p26 | 08100017900.pdf:p39 | 08100007622.pdf:p4</sub>

*Condensed (pymupdf_smart)* (6.58 s, citations verified): Resident #2 expressed concern that waste covered with clean soil could be disturbed by weather and climate, and that remaining contaminated soil still exceeds acceptable metals content, potentially posing a cancer risk [Source 3]. They also contended that the remediation solution was chosen with cost in mind rather than protecting human health [Source 3]. The documents do not state how the EPA responded to these specific concerns [NOT PRESENT].

<sub>Sources: 08100017900.pdf:p39 | 081962507.pdf:p9 | 08100017900.pdf:p39 | 08100014154.pdf:p28 | 081962507.pdf:p10 | 08100014154.pdf:p25</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (0.74 s, citations verified): NOT PRESENT

<sub>Sources: 081962507.pdf:p10 | 081962507.pdf:p9 | 08100007622.pdf:p4 | 081962507.pdf:p8 | 08100014154.pdf:p28 | 08100014154.pdf:p27</sub>

*Condensed (pymupdf_smart)* (0.76 s, citations verified): NOT PRESENT

<sub>Sources: 081962507.pdf:p9 | 081962507.pdf:p10 | 08100017900.pdf:p39 | 081962507.pdf:p8 | 081962507.pdf:p9 | 08100014154.pdf:p27</sub>

### Silver Bow Creek/Butte Area (MTD980502777)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (5.51 s, citations verified): Mining in Butte has been occurring for hundreds of years [Source 1, Source 4, Source 6]. The ore mined was used to provide materials to defend the country during times of war and to electrify the country [Source 1, Source 2, Source 3, Source 4, Source 6].

<sub>Sources: 08100008388.pdf:p3 | 08100008406.pdf:p2 | 08100008360.pdf:p1 | 08100008371.pdf:p3 | 08100007280.pdf:p38 | 08100008395.pdf:p2</sub>

*Condensed (pymupdf_smart)* (0.60 s, citations verified): NOT PRESENT

<sub>Sources: 08100008406.pdf:p2 | 08100008395.pdf:p2 | 08100008422.pdf:p12 | 08100008360.pdf:p1 | 08100008463.pdf:p2 | 08100008417.pdf:p5</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (4.83 s, citations verified): ARCO and BP are identified as responsible parties [Source 6]. The documents mention that ARCO paid $37 million for a cleanup buy-out [Source 2] and that the city's history involved mining ore from the Butte Hill to create electrical and communication systems [Source 6].

<sub>Sources: 08100008372.pdf:p3 | 08100008402.pdf:p2 | 08100008454.pdf:p6 | 08100007168.pdf:p5 | 08100007169.pdf:p4 | 08100008360.pdf:p1</sub>

*Condensed (pymupdf_smart)* (4.75 s, citations verified): The Anaconda Company is identified as the entity that united individuals and businesses for the common good of the community and country [Source 1]. ARCO and BP are identified as entities that have spent millions of dollars in the Butte and Anaconda areas and are associated with the cleanup of Silver Bow Creek [Source 4].

<sub>Sources: 08100007209.pdf:p6 | 08100008402.pdf:p2 | 08100008463.pdf:p2 | 08100008360.pdf:p1 | 08100007168.pdf:p5 | 08100008454.pdf:p6</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (10.00 s, citations verified): The documents state that Butte's contaminants of concern, including Lead, Arsenic, Mercury, Cadmium, and Crystalline Silica, can cause health effects that often do not show up until later in life [Source 1, Source 4]. Specific concerns include the risk to children playing in water near lead deposits, the impact on the elderly and disabled, and the differential effects on low-income citizens who may live in substandard housing [Source 1, Source 5, Source 6]. Additionally, a contaminated groundwater plume from the Parrot Plume flows under homes and the Columbus Plaza, where elderly retirees and disabled residents live [Source 6].

<sub>Sources: 08100007167.pdf:p5 | 08100008461.pdf:p3 | 08100013420.pdf:p4 | 08100007226.pdf:p4 | 08100007218.pdf:p3 | 08100008451.pdf:p3</sub>

*Condensed (pymupdf_smart)* (5.19 s, citations verified): The documents do not specify documented harm to human health or identify specific individuals affected at the Silver Bow Creek/Butte Area site. They focus on concerns regarding potential risks to children, the elderly, and low-income citizens, as well as the need for more comprehensive health studies [Source 1, Source 2, Source 5].

<sub>Sources: 08100007167.pdf:p5 | 08100008451.pdf:p3 | 08100013420.pdf:p4 | 08100008461.pdf:p3 | 08100007218.pdf:p3 | 08100008463.pdf:p2</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (9.56 s, citations verified): The public expressed concerns that the proposed solution is an "incompetent and inferior proposal" involving the use of "dirty fill" or "dirty dirt" instead of a science-based cleanup to ensure a clean creek [Source 5, Source 6]. Additionally, community members questioned if the cleanup is protective of human health, specifically for children, and criticized the high cleanup levels and the lack of progress over several years [Source 3, Source 5]. The EPA responded by stating that they are always evaluating the work, that data shows the cleanup has been effective, and that future steps will be transparent [Source 3].

<sub>Sources: 08100008454.pdf:p6 | 08100008372.pdf:p3 | 08100013420.pdf:p5 | 08100008389.pdf:p1 | 08100013420.pdf:p1 | 08100007175.pdf:p2</sub>

*Condensed (pymupdf_smart)* (8.58 s, citations verified): The public expressed concerns regarding the use of "dirty dirt" or "dirty fill" in the center of Butte, the high cleanup levels, and whether the action levels are protective of human health [Source 2, Source 3]. Residents also criticized the lack of progress on cleaning Silver Bow Creek and the failure to address the source of mine waste at Butte Hill [Source 3, Source 5]. The EPA responded by stating that they are always evaluating the work, that data suggests the cleanup has been effective, and that future steps will be transparent [Source 2].

<sub>Sources: 08100008454.pdf:p6 | 08100013420.pdf:p5 | 08100013420.pdf:p1 | 08100008389.pdf:p1 | 08100007209.pdf:p8 | 08100008411.pdf:p3</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (5.82 s, citations verified): The cleanup plan for Silver Bow Creek was based on two premises—that the creek was a sewer and that restoration was technically impracticable—which have since been proven false [Source 5]. Additionally, the EPA operated under "bad assumptions" and "erroneous premises" for a long time, such as the claim that there was no smelting in Butte [Source 6].

<sub>Sources: 08100008372.pdf:p3 | 08100013420.pdf:p5 | 08100008401.pdf:p3 | 08100008386.pdf:p2 | 08100008360.pdf:p1 | 08100013420.pdf:p4</sub>

*Condensed (pymupdf_smart)* (6.61 s, citations verified): The cleanup plan for Silver Bow Creek was based on two premises—that the creek was a sewer and that restoration was technically impracticable—which have since been proven false [Source 3]. Community members expressed frustration that despite the agreement being signed two years ago, no dirt has been moved, and they criticized the use of "dirty fill" or "grey dirt" in the creek corridor [Source 1, Source 5].

<sub>Sources: 08100013420.pdf:p5 | 08100007209.pdf:p8 | 08100008360.pdf:p1 | 08100008386.pdf:p2 | 08100013420.pdf:p1 | 08100008454.pdf:p6</sub>

### Milltown Reservoir Sediments (MTD980717565)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (1.24 s, citations verified): NOT PRESENT

<sub>Sources: 08100020231.pdf:p5 | 081097885.pdf:p24 | 081551844.pdf:p45 | 081143085.pdf:p29 | 081189035.pdf:p16 | 081551844.pdf:p45</sub>

*Condensed (pymupdf_smart)* (0.72 s, citations verified): NOT PRESENT

<sub>Sources: 081143085.pdf:p29 | 081097885.pdf:p24 | 081551844.pdf:p13 | 081189035.pdf:p16 | 081551844.pdf:p45 | 081097885.pdf:p22</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (0.67 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p46 | 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 08100010818.pdf:p27 | 081551844.pdf:p49</sub>

*Condensed (pymupdf_smart)* (0.69 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p47 | 081189035.pdf:p36 | 08100010818.pdf:p27</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (0.68 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p49 | 081189035.pdf:p40 | 081551844.pdf:p46 | 081551844.pdf:p45</sub>

*Condensed (pymupdf_smart)* (0.60 s, citations verified): NOT PRESENT

<sub>Sources: 081189035.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p47 | 081551844.pdf:p50 | 081551844.pdf:p46</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (4.92 s, citations verified): The public raised concerns regarding the removal of old bridge piers/piers in the confluence area, tidying up remnants from early work like plastic fencing and dilapidated signage, and strengthening floodplain revegetation to improve riparian function [Source 5]. Additionally, some expressed concerns about the inundation and congestion of the river from recreationists during summer months [Source 6]. The provided sources do not state how the EPA responded to these specific concerns [Source 5, Source 6].

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p46 | 081551844.pdf:p45 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

*Condensed (pymupdf_smart)* (0.69 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p45 | 081551844.pdf:p47 | 081143085.pdf:p33 | 08100010818.pdf:p27</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (0.68 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p46 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

*Condensed (pymupdf_smart)* (0.68 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p47 | 08100010818.pdf:p27 | 08100020231.pdf:p27</sub>

