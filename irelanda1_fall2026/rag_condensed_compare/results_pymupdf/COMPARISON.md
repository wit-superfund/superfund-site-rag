# RAG: original PDFs vs condensed text

**Setup:** embeddings `e5-mistral-7b`, LLM `gemma4-12b`, top-k 6, chunks 2400/300 chars, first 50 pages per document (0 = all), GPU NVIDIA A100-SXM4-80GB. Same prompt, retrieval and citation check as `benchmark_rag.py`.

## Speed

| Site | Source | Docs | Pages | Chunks | Extract s | Embed s | Retrieval ms (avg) | Generation s (avg) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Anaconda Co. Smelter | Original PDFs (pypdf) | 242 | 7,997 | 7,933 | 464.8 | 574.8 | 53.6 | 3.59 |
| Anaconda Co. Smelter | Condensed (pymupdf) | 226 | 7,260 | 7,061 | 1.4 | 494.4 | 30.8 | 2.03 |
| Silver Bow Creek/Butte Area | Original PDFs (pypdf) | 732 | 12,901 | 13,068 | 644.3 | 1,221.0 | 42.5 | 4.79 |
| Silver Bow Creek/Butte Area | Condensed (pymupdf) | 673 | 11,300 | 10,912 | 3.8 | 827.4 | 35.9 | 3.45 |
| Milltown Reservoir Sediments | Original PDFs (pypdf) | 29 | 1,090 | 797 | 26.6 | 74.6 | 33.4 | 1.69 |
| Milltown Reservoir Sediments | Condensed (pymupdf) | 29 | 1,090 | 802 | 0.2 | 75.1 | 21.3 | 2.07 |

Extract = getting text out (pypdf at index time vs reading the condensed .txt files). Model loading is excluded; embedding and LLM load times are in the timing CSVs.

## Answer quality

| Metric | Original PDFs (pypdf) | Condensed (pymupdf) |
|---|---:|---:|
| Answers | 15 | 15 |
| Citations verified | 100% | 100% |
| Answers with at least one citation | 60% | 47% |
| NOT PRESENT | 5 | 7 |
| Avg answer length | 273 chars | 203 chars |
| Max answer length | 684 chars | 604 chars |
| Repetitions | 0 | 0 |

Correctness is graded by hand, as in the earlier experiments: fill in `grading_sheet.csv` (Good / Partial / Weak / Wrong for each answer).

## Do both sources retrieve the same documents?

| Site | Question | Shared docs in top-k | PDF-only docs | Condensed-only docs |
|---|---|---:|---|---|
| Anaconda Co. Smelter | Q0 | 2 | - | 08100007604.pdf |
| Anaconda Co. Smelter | Q1 | 4 | - | 08100007604.pdf |
| Anaconda Co. Smelter | Q2 | 2 | 08100017900.pdf | 08100007604.pdf |
| Anaconda Co. Smelter | Q3 | 4 | - | - |
| Anaconda Co. Smelter | Q4 | 3 | - | 08100017900.pdf |
| Silver Bow Creek/Butte Area | Q0 | 3 | 08100008371.pdf, 08100008388.pdf, 08100008395.pdf | 08100007209.pdf, 08100008417.pdf, 08100008456.pdf |
| Silver Bow Creek/Butte Area | Q1 | 2 | 08100007169.pdf, 08100008360.pdf, 08100008372.pdf, 08100008454.pdf | 08100007209.pdf, 08100008461.pdf |
| Silver Bow Creek/Butte Area | Q2 | 6 | - | - |
| Silver Bow Creek/Butte Area | Q3 | 3 | 08100007175.pdf, 08100008372.pdf | 08100007209.pdf, 08100008426.pdf, 081195605.pdf |
| Silver Bow Creek/Butte Area | Q4 | 2 | 08100008360.pdf, 08100008372.pdf, 08100008386.pdf | 08100007209.pdf, 08100007230.pdf |
| Milltown Reservoir Sediments | Q0 | 4 | 08100020231.pdf | - |
| Milltown Reservoir Sediments | Q1 | 1 | 08100010818.pdf | 08100020231.pdf, 08100020264.pdf, 081143085.pdf |
| Milltown Reservoir Sediments | Q2 | 2 | - | - |
| Milltown Reservoir Sediments | Q3 | 3 | - | 081143085.pdf |
| Milltown Reservoir Sediments | Q4 | 2 | 08100010818.pdf | - |

## Answers

### Anaconda Co. Smelter (MTD093291656)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (3.54 s, citations verified): The Anaconda smelter was fired up in 1884 [Source 4]. The reduction works processed Butte ores into copper, zinc, manganese, lead, and other metals [Source 5].

<sub>Sources: 081970820.pdf:p17 | 081962507.pdf:p9 | 081970820.pdf:p32 | 081970820.pdf:p15 | 081970820.pdf:p13 | 081970820.pdf:p33</sub>

*Condensed (pymupdf)* (2.65 s, citations verified): The Anaconda smelter was fired up in 1884 [Source 2]. The reduction works processed Butte ores into supplies of copper, zinc, manganese, lead, and other metals [Source 6].

<sub>Sources: 081962507.pdf:p10 | 081970820.pdf:p15 | 08100007604.pdf:p1 | 081970820.pdf:p32 | 081962507.pdf:p8 | 081970820.pdf:p13</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (2.94 s, citations verified): ARCO and British Petroleum (BP) are identified as companies involved with the site [Source 5]. The documents mention that the company (the smelter) closed in 1980 [Source 4, Source 5].

<sub>Sources: 08100007622.pdf:p4 | 081962507.pdf:p9 | 08100014154.pdf:p28 | 081962507.pdf:p10 | 081962507.pdf:p8 | 08100017900.pdf:p40</sub>

*Condensed (pymupdf)* (0.59 s, citations verified): NOT PRESENT

<sub>Sources: 081962507.pdf:p9 | 08100007622.pdf:p4 | 08100014154.pdf:p27 | 08100007604.pdf:p1 | 08100017900.pdf:p39 | 081962507.pdf:p8</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (4.28 s, citations verified): A study has been requested to evaluate the toxic effects on workers at the smelter, their families, and others living in Anaconda from the start of the mine until 1980 and from 1980 to the present [Source 4]. Additionally, there are questions regarding the effect of toxic chemicals on the neurological and developmental abilities of children in Anaconda [Source 5].

<sub>Sources: 081962507.pdf:p9 | 08100007622.pdf:p4 | 081962507.pdf:p9 | 081962507.pdf:p10 | 081962507.pdf:p8 | 08100017900.pdf:p40</sub>

*Condensed (pymupdf)* (0.55 s, citations verified): NOT PRESENT

<sub>Sources: 081962507.pdf:p9 | 081962507.pdf:p9 | 08100007604.pdf:p1 | 081962507.pdf:p10 | 081962507.pdf:p8 | 08100007622.pdf:p4</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (6.53 s, citations verified): The public raised concerns regarding slag blowing across the highway, the potential for weather to disturb waste covered with clean soil, and the risk of cancer from high arsenic levels in remaining soil [Source 2, Source 4]. Residents also expressed concerns about the 2025 active cleanup goal being unrealistic, the lack of adequate funding for institutional controls, and the loss of institutional knowledge as key personnel retire [Source 4]. In response, the EPA has been described as successful in keeping the community informed through a new website and technical information presentation, though some residents noted communication challenges with workers [Source 2, Source 5].

<sub>Sources: 08100014154.pdf:p28 | 08100017900.pdf:p40 | 081962507.pdf:p10 | 08100014154.pdf:p26 | 08100017900.pdf:p39 | 08100007622.pdf:p4</sub>

*Condensed (pymupdf)* (5.78 s, citations verified): Public concerns regarding the cleanup plan included the potential for waste covered with clean soil to be disturbed by weather and climate, the remaining contaminated soil exceeding acceptable metals content, and the potential cancer risk from high arsenic levels [Source 2]. Residents also expressed concerns about the EPA's new lead guidance [Source 1] and suggested that the remediation solution prioritized cost over human health [Source 2]. In response, the EPA has been successful in keeping the community informed through a new website that presents technical information to the public [Source 1].

<sub>Sources: 08100017900.pdf:p39 | 08100014154.pdf:p27 | 081962507.pdf:p9 | 08100007622.pdf:p4 | 08100014154.pdf:p26 | 08100017900.pdf:p39</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (0.67 s, citations verified): NOT PRESENT

<sub>Sources: 081962507.pdf:p10 | 081962507.pdf:p9 | 08100007622.pdf:p4 | 081962507.pdf:p8 | 08100014154.pdf:p28 | 08100014154.pdf:p27</sub>

*Condensed (pymupdf)* (0.60 s, citations verified): NOT PRESENT

<sub>Sources: 081962507.pdf:p9 | 08100007622.pdf:p4 | 081962507.pdf:p10 | 08100017900.pdf:p39 | 08100014154.pdf:p27 | 081962507.pdf:p9</sub>

### Silver Bow Creek/Butte Area (MTD980502777)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (3.87 s, citations verified): Mining in Butte has been occurring for hundreds of years [Source 1, Source 4, Source 6]. The ore mined was used to provide materials to defend the country during times of war and to electrify the country [Source 1, Source 2, Source 3, Source 4, Source 6].

<sub>Sources: 08100008388.pdf:p3 | 08100008406.pdf:p2 | 08100008360.pdf:p1 | 08100008371.pdf:p3 | 08100007280.pdf:p38 | 08100008395.pdf:p2</sub>

*Condensed (pymupdf)* (0.79 s, citations verified): NOT PRESENT

<sub>Sources: 08100008406.pdf:p2 | 08100007280.pdf:p38 | 08100008417.pdf:p5 | 08100008360.pdf:p1 | 08100008456.pdf:p2 | 08100007209.pdf:p6</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (3.22 s, citations verified): ARCO and BP are identified as responsible parties [Source 6]. The documents mention that ARCO paid $37 million for a cleanup buy-out [Source 2] and that the city's history involved mining ore from the Butte Hill to create electrical and communication systems [Source 6].

<sub>Sources: 08100008372.pdf:p3 | 08100008402.pdf:p2 | 08100008454.pdf:p6 | 08100007168.pdf:p5 | 08100007169.pdf:p4 | 08100008360.pdf:p1</sub>

*Condensed (pymupdf)* (3.42 s, citations verified): The Anaconda Company is identified as the entity that proposed the plan to establish the Berkeley pit [Source 1]. ARCO is identified as a Potentially Responsible Party involved in a $37 million cleanup buy-out and a Term Sheet Agreement to repair the storm sewer system and address health issues [Source 4].

<sub>Sources: 08100007209.pdf:p6 | 08100008461.pdf:p3 | 08100007168.pdf:p5 | 08100008402.pdf:p2 | 08100007209.pdf:p8 | 08100007209.pdf:p4</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (6.66 s, citations verified): The documents state that Butte's contaminants of concern, including Lead, Arsenic, Mercury, Cadmium, and Crystalline Silica, can cause health effects that often do not show up until later in life [Source 1, Source 4]. Specific concerns include the risk to children playing in water near lead deposits, the impact on the elderly and disabled, and the differential effects on low-income citizens who may live in substandard housing [Source 1, Source 5, Source 6]. Additionally, a contaminated groundwater plume from the Parrot Plume flows under homes and the Columbus Plaza, where elderly retirees and disabled residents live [Source 6].

<sub>Sources: 08100007167.pdf:p5 | 08100008461.pdf:p3 | 08100013420.pdf:p4 | 08100007226.pdf:p4 | 08100007218.pdf:p3 | 08100008451.pdf:p3</sub>

*Condensed (pymupdf)* (4.86 s, citations verified): The documents do not specifically document harm to human health for the Silver Bow Creek/Butte Area site; however, they mention a contaminated groundwater plume from the Parrot Plume flowing under homes and the Columbus Plaza, where elderly retirees and disabled residents live [Source 3]. Additionally, there are concerns regarding the health effects of contaminants of concern on children, the elderly, and low-income citizens [Source 1, Source 3, Source 5].

<sub>Sources: 08100007167.pdf:p5 | 08100008461.pdf:p3 | 08100008451.pdf:p3 | 08100013420.pdf:p4 | 08100007218.pdf:p3 | 08100007226.pdf:p4</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (6.28 s, citations verified): The public expressed concerns that the proposed solution is an "incompetent and inferior proposal" involving the use of "dirty fill" or "dirty dirt" instead of a science-based cleanup to ensure a clean creek [Source 5, Source 6]. Additionally, community members questioned if the cleanup is protective of human health, specifically for children, and criticized the high cleanup levels and the lack of progress over several years [Source 3, Source 5]. The EPA responded by stating that they are always evaluating the work, that data shows the cleanup has been effective, and that future steps will be transparent [Source 3].

<sub>Sources: 08100008454.pdf:p6 | 08100008372.pdf:p3 | 08100013420.pdf:p5 | 08100008389.pdf:p1 | 08100013420.pdf:p1 | 08100007175.pdf:p2</sub>

*Condensed (pymupdf)* (5.46 s, citations verified): The public raised concerns regarding the adequacy of action levels for protecting human health, the use of "dirty fill" instead of removing toxic dirt, the lack of progress on cleaning Silver Bow Creek, and a perceived lack of transparency and community buy-in [Source 1]. The EPA noted that while they have recorded comments regarding public opinion and transparency, there is nothing they can address directly other than the comment on transparency and community buy-in, which will be addressed in Section 3 Recommendations and Follow up Actions [Source 5].

<sub>Sources: 08100013420.pdf:p1 | 08100008454.pdf:p6 | 08100008389.pdf:p1 | 08100007209.pdf:p8 | 081195605.pdf:p50 | 08100008426.pdf:p3</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (3.90 s, citations verified): The cleanup plan for Silver Bow Creek was based on two premises—that the creek was a sewer and that restoration was technically impracticable—which have since been proven false [Source 5]. Additionally, the EPA operated under "bad assumptions" and "erroneous premises" for a long time, such as the claim that there was no smelting in Butte [Source 6].

<sub>Sources: 08100008372.pdf:p3 | 08100013420.pdf:p5 | 08100008401.pdf:p3 | 08100008386.pdf:p2 | 08100008360.pdf:p1 | 08100013420.pdf:p4</sub>

*Condensed (pymupdf)* (2.74 s, citations verified): The documents do not provide a specific history of how the cleanup plan changed over time or the reasons for those changes [Source 1, Source 2, Source 3, Source 4, Source 5, Source 6].

<sub>Sources: 08100007209.pdf:p8 | 08100007230.pdf:p12 | 08100013420.pdf:p1 | 08100013420.pdf:p4 | 08100008401.pdf:p3 | 08100007230.pdf:p9</sub>

### Milltown Reservoir Sediments (MTD980717565)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (1.25 s, citations verified): NOT PRESENT

<sub>Sources: 08100020231.pdf:p5 | 081097885.pdf:p24 | 081551844.pdf:p45 | 081143085.pdf:p29 | 081189035.pdf:p16 | 081551844.pdf:p45</sub>

*Condensed (pymupdf)* (3.89 s, citations verified): Placer mining began in the Butte-Silver Bow Creek area during the 1860s, followed by mining shallow underground deposits for gold, silver, copper, and other metals [Source 5]. Mining and milling of deeper copper and silver ores began in the late 1880s [Source 3, Source 5].

<sub>Sources: 081143085.pdf:p29 | 081551844.pdf:p13 | 081097885.pdf:p24 | 081189035.pdf:p16 | 081097885.pdf:p22 | 081551844.pdf:p44</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (0.68 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p46 | 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 08100010818.pdf:p27 | 081551844.pdf:p49</sub>

*Condensed (pymupdf)* (0.69 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p45 | 08100020231.pdf:p27 | 08100020264.pdf:p2 | 081143085.pdf:p33</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (0.69 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p49 | 081189035.pdf:p40 | 081551844.pdf:p46 | 081551844.pdf:p45</sub>

*Condensed (pymupdf)* (0.70 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081189035.pdf:p40 | 081551844.pdf:p46 | 081189035.pdf:p12 | 081189035.pdf:p45</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (5.13 s, citations verified): The public raised concerns regarding the removal of old bridge piers/piers in the confluence area, tidying up remnants from early work like plastic fencing and dilapidated signage, and strengthening floodplain revegetation to improve riparian function [Source 5]. Additionally, some expressed concerns about the inundation and congestion of the river from recreationists during summer months [Source 6]. The provided sources do not state how the EPA responded to these specific concerns [Source 5, Source 6].

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p46 | 081551844.pdf:p45 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

*Condensed (pymupdf)* (4.40 s, citations verified): The public raised concerns regarding "hot spots" of arsenic in the floodplain, which led the EPA to work with the Agency for Toxic Substances and Disease Registry (ATSDR) to issue an Addendum to the Human Health Risk Assessment [Source 5]. Additionally, stakeholders suggested improvements such as removing old bridge piers, tidying up remnants from early work, and strengthening floodplain revegetation [Source 4].

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p45 | 08100020231.pdf:p27 | 081143085.pdf:p33 | 08100010818.pdf:p27</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (0.69 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p46 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

*Condensed (pymupdf)* (0.69 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 08100020231.pdf:p27 | 08100020231.pdf:p16 | 081551844.pdf:p47</sub>

