# RAG: original PDFs vs condensed text

**Setup:** embeddings `e5-mistral-7b`, LLM `gemma4-12b`, top-k 6, chunks 2400/300 chars, first 50 pages per document (0 = all), GPU NVIDIA H200 NVL. Same prompt, retrieval and citation check as `benchmark_rag.py`.

## Speed

| Site | Source | Docs | Pages | Chunks | Extract s | Embed s | Retrieval ms (avg) | Generation s (avg) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Anaconda Co. Smelter | Original PDFs (pypdf) | 242 | 7,997 | 7,933 | 391.8 | 269.8 | 239.7 | 2.76 |
| Anaconda Co. Smelter | Condensed (pymupdf_tables) | 232 | 7,560 | 7,436 | 1.4 | 235.9 | 16.1 | 2.08 |
| Silver Bow Creek/Butte Area | Original PDFs (pypdf) | 732 | 12,901 | 13,068 | 637.9 | 1,241.6 | 52.7 | 4.64 |
| Silver Bow Creek/Butte Area | Condensed (pymupdf_tables) | 727 | 12,880 | 13,077 | 4.5 | 1,217.8 | 36.7 | 3.21 |
| Milltown Reservoir Sediments | Original PDFs (pypdf) | 29 | 1,090 | 797 | 35.5 | 76.8 | 60.7 | 2.36 |
| Milltown Reservoir Sediments | Condensed (pymupdf_tables) | 29 | 1,090 | 829 | 0.3 | 83.1 | 29.1 | 0.73 |

Extract = getting text out (pypdf at index time vs reading the condensed .txt files). Model loading is excluded; embedding and LLM load times are in the timing CSVs.

## Answer quality

| Metric | Original PDFs (pypdf) | Condensed (pymupdf_tables) |
|---|---:|---:|
| Answers | 15 | 15 |
| Citations verified | 100% | 100% |
| Answers with at least one citation | 60% | 40% |
| NOT PRESENT | 5 | 8 |
| Avg answer length | 281 chars | 195 chars |
| Max answer length | 815 chars | 611 chars |
| Repetitions | 0 | 0 |

Correctness is graded by hand, as in the earlier experiments: fill in `grading_sheet.csv` (Good / Partial / Weak / Wrong for each answer).

## Do both sources retrieve the same documents?

| Site | Question | Shared docs in top-k | PDF-only docs | Condensed-only docs |
|---|---|---:|---|---|
| Anaconda Co. Smelter | Q0 | 2 | - | - |
| Anaconda Co. Smelter | Q1 | 2 | 08100007622.pdf, 08100017900.pdf | 08100007604.pdf |
| Anaconda Co. Smelter | Q2 | 1 | 08100007622.pdf, 08100017900.pdf | 08100007604.pdf |
| Anaconda Co. Smelter | Q3 | 3 | 08100007622.pdf | - |
| Anaconda Co. Smelter | Q4 | 2 | 08100007622.pdf | - |
| Silver Bow Creek/Butte Area | Q0 | 4 | 08100008371.pdf, 08100008388.pdf | 08100007209.pdf, 08100008463.pdf |
| Silver Bow Creek/Butte Area | Q1 | 3 | 08100007168.pdf, 08100007169.pdf, 08100008372.pdf | 08100007209.pdf, 08100007280.pdf, 08100008463.pdf |
| Silver Bow Creek/Butte Area | Q2 | 4 | 08100007218.pdf, 08100007226.pdf | 08100008463.pdf, 08100008484.pdf |
| Silver Bow Creek/Butte Area | Q3 | 4 | 08100008372.pdf | 08100008426.pdf |
| Silver Bow Creek/Butte Area | Q4 | 4 | 08100008372.pdf | 08100008454.pdf |
| Milltown Reservoir Sediments | Q0 | 5 | - | - |
| Milltown Reservoir Sediments | Q1 | 1 | 08100010818.pdf | 081143085.pdf, 081189035.pdf |
| Milltown Reservoir Sediments | Q2 | 2 | - | - |
| Milltown Reservoir Sediments | Q3 | 2 | 08100010818.pdf | 081143085.pdf |
| Milltown Reservoir Sediments | Q4 | 2 | 08100010818.pdf | 081143085.pdf |

## Answers

### Anaconda Co. Smelter (MTD093291656)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (3.78 s, citations verified): The Anaconda smelter was fired up in 1884 [Source 4]. The reduction works processed Butte ores into copper, zinc, manganese, lead, and other metals [Source 5].

<sub>Sources: 081970820.pdf:p17 | 081962507.pdf:p9 | 081970820.pdf:p32 | 081970820.pdf:p15 | 081970820.pdf:p13 | 081970820.pdf:p33</sub>

*Condensed (pymupdf_tables)* (1.80 s, citations verified): The Anaconda smelter was fired up in 1884 [Source 4]. While the documents do not specify the exact minerals mined at the smelter site, they note that the Anaconda mine's veins carried copper sulfides below rich silver deposits [Source 1].

<sub>Sources: 081970820.pdf:p18 | 081962507.pdf:p9 | 081970820.pdf:p32 | 081970820.pdf:p15 | 081970820.pdf:p33 | 081962507.pdf:p10</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (2.28 s, citations verified): ARCO and British Petroleum (BP) are identified as companies involved with the site [Source 5]. The documents mention that the company (the smelter) closed in 1980 [Source 4, Source 5].

<sub>Sources: 08100007622.pdf:p4 | 081962507.pdf:p9 | 08100014154.pdf:p28 | 081962507.pdf:p10 | 081962507.pdf:p8 | 08100017900.pdf:p40</sub>

*Condensed (pymupdf_tables)* (2.13 s, citations verified): Atlantic Richfield (ARCO) is identified as a company involved in the site [Source 3, Source 4]. The documents mention the company closed in 1980 [Source 1, Source 3].

<sub>Sources: 081962507.pdf:p10 | 081962507.pdf:p9 | 081962507.pdf:p8 | 08100014154.pdf:p26 | 08100014154.pdf:p28 | 08100007604.pdf:p1</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (3.13 s, citations verified): A study has been requested to evaluate the toxic effects on workers at the smelter, their families, and others living in Anaconda from the start of the mine until 1980 and from 1980 to the present [Source 4]. Additionally, there are concerns regarding the effect of toxic chemicals on the neurological and developmental abilities of children in Anaconda [Source 5].

<sub>Sources: 081962507.pdf:p9 | 08100007622.pdf:p4 | 081962507.pdf:p9 | 081962507.pdf:p10 | 081962507.pdf:p8 | 08100017900.pdf:p40</sub>

*Condensed (pymupdf_tables)* (2.39 s, citations verified): The documents mention that children in Anaconda may have neurological and developmental issues due to toxic chemicals [Source 5]. Additionally, there is a request for a study to evaluate the toxic effects on workers at the smelter, their families, and others living in Anaconda from the start of the mine until 1980 and from 1980 to the present [Source 4].

<sub>Sources: 081962507.pdf:p9 | 08100007604.pdf:p1 | 081962507.pdf:p9 | 081962507.pdf:p10 | 081962507.pdf:p8 | 081962507.pdf:p8</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (4.26 s, citations verified): The public raised concerns regarding blowing slag contaminating the water treatment facility and remediated areas [Source 4], the potential for weather to disturb waste covered with clean soil [Source 2], and the fact that remaining contaminated soil still exceeds acceptable metals content [Source 2]. Residents also expressed concerns about the potential cancer risk from high arsenic levels [Source 2], the lack of adequate funding for institutional controls [Source 4], and the lack of an easy source for up-to-date public information [Source 4]. The EPA has been described as successful in keeping the community informed through a new website and technical information presentation [Source 2], and it is noted that the EPA and Atlantic Richfield have been responsive to issues from potential buyers [Source 1].

<sub>Sources: 08100014154.pdf:p28 | 08100017900.pdf:p40 | 081962507.pdf:p10 | 08100014154.pdf:p26 | 08100017900.pdf:p39 | 08100007622.pdf:p4</sub>

*Condensed (pymupdf_tables)* (3.61 s, citations verified): Public concerns regarding the cleanup plan include the potential for blowing slag to contaminate water treatment facilities and remediated areas [Source 1, Source 4], the risk of waste being disturbed by weather or climate change [Source 6], and the potential cancer risk from remaining high arsenic levels [Source 6]. Additionally, residents expressed concerns about the removal of trees, the quality of backfill soil, and the difficulty of understanding complex science [Source 3, Source 4]. The documents do not state how the EPA responded to these specific concerns [Source 1, Source 3, Source 4, Source 6].

<sub>Sources: 08100014154.pdf:p26 | 081962507.pdf:p10 | 08100017900.pdf:p39 | 08100014154.pdf:p26 | 08100014154.pdf:p28 | 08100017900.pdf:p39</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (0.35 s, citations verified): NOT PRESENT

<sub>Sources: 081962507.pdf:p10 | 081962507.pdf:p9 | 08100007622.pdf:p4 | 081962507.pdf:p8 | 08100014154.pdf:p28 | 08100014154.pdf:p27</sub>

*Condensed (pymupdf_tables)* (0.45 s, citations verified): NOT PRESENT

<sub>Sources: 081962507.pdf:p10 | 08100014154.pdf:p26 | 081962507.pdf:p8 | 081962507.pdf:p9 | 08100014154.pdf:p26 | 081962507.pdf:p9</sub>

### Silver Bow Creek/Butte Area (MTD980502777)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (3.80 s, citations verified): Mining in Butte has been occurring for hundreds of years [Source 1, Source 4, Source 6]. The ore mined was used to provide materials to defend the country during times of war and to electrify the country [Source 1, Source 2, Source 3, Source 4, Source 6].

<sub>Sources: 08100008388.pdf:p3 | 08100008406.pdf:p2 | 08100008360.pdf:p1 | 08100008371.pdf:p3 | 08100007280.pdf:p38 | 08100008395.pdf:p2</sub>

*Condensed (pymupdf_tables)* (0.60 s, citations verified): NOT PRESENT

<sub>Sources: 08100008406.pdf:p2 | 08100008395.pdf:p2 | 08100007209.pdf:p6 | 08100008360.pdf:p1 | 08100008463.pdf:p2 | 08100007280.pdf:p38</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (3.11 s, citations verified): ARCO and BP are identified as responsible parties [Source 6]. The documents mention that ARCO paid $37 million for a cleanup buy-out [Source 2] and that the city's history involved mining ore from the Butte Hill to create electrical and communication systems [Source 6].

<sub>Sources: 08100008372.pdf:p3 | 08100008402.pdf:p2 | 08100008454.pdf:p6 | 08100007168.pdf:p5 | 08100007169.pdf:p4 | 08100008360.pdf:p1</sub>

*Condensed (pymupdf_tables)* (4.17 s, citations verified): The Anaconda Company is identified as having a history of consolidated individuals and businesses that united for the common good [Source 1]. ARCO is identified as a Potentially Responsible Party that entered into a Term Sheet Agreement and an Allocation Agreement to pay for repairs and address health issues [Source 3]. Additionally, Arco/BP is mentioned in relation to the cleanup and restoration of Silver Bow Creek [Source 5].

<sub>Sources: 08100007209.pdf:p6 | 08100008454.pdf:p6 | 08100008402.pdf:p2 | 08100008463.pdf:p2 | 08100008360.pdf:p1 | 08100007280.pdf:p21</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (6.45 s, citations verified): The documents state that Butte's contaminants of concern, including Lead, Arsenic, Mercury, Cadmium, and Crystalline Silica, can cause health effects that often do not show up until later in life [Source 1, Source 4]. Specific concerns include the risk to children playing in water near lead deposits, the impact on the elderly and disabled, and the differential effects on low-income citizens who may live in substandard housing [Source 1, Source 5, Source 6]. Additionally, a contaminated groundwater plume from the Parrot Plume flows under homes and the Columbus Plaza, where elderly retirees and disabled residents live [Source 6].

<sub>Sources: 08100007167.pdf:p5 | 08100008461.pdf:p3 | 08100013420.pdf:p4 | 08100007226.pdf:p4 | 08100007218.pdf:p3 | 08100008451.pdf:p3</sub>

*Condensed (pymupdf_tables)* (0.50 s, citations verified): NOT PRESENT

<sub>Sources: 08100007167.pdf:p5 | 08100008451.pdf:p3 | 08100013420.pdf:p4 | 08100008484.pdf:p4 | 08100008461.pdf:p3 | 08100008463.pdf:p2</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (6.06 s, citations verified): The public expressed concerns that the proposed solution is an "incompetent and inferior proposal" involving the use of "dirty fill" or "dirty dirt" instead of a science-based cleanup to ensure a clean creek [Source 5, Source 6]. Additionally, community members questioned if the cleanup is protective of human health, specifically for children, and criticized the high cleanup levels and the lack of progress over several years [Source 3, Source 5]. The EPA responded by stating that they are always evaluating the work, that data shows the cleanup has been effective, and that future steps will be transparent [Source 3].

<sub>Sources: 08100008454.pdf:p6 | 08100008372.pdf:p3 | 08100013420.pdf:p5 | 08100008389.pdf:p1 | 08100013420.pdf:p1 | 08100007175.pdf:p2</sub>

*Condensed (pymupdf_tables)* (6.37 s, citations verified): Public concerns included the use of "dirty fill" or "grey dirt" in the corridor, the high cleanup levels for Butte, and the belief that the proposed solution is an "incompetent and inferior proposal" that will require future costs to rectify [Source 2, Source 3, Source 6]. Additionally, community members expressed frustration over the lack of progress, specifically noting that no "shovel of dirt" had moved in years [Source 3]. The EPA responded by stating that the data shows the cleanup has been effective, that they are "always evaluating" the work, and that future steps will be transparent [Source 2].

<sub>Sources: 08100008454.pdf:p6 | 08100013420.pdf:p5 | 08100013420.pdf:p1 | 08100008389.pdf:p1 | 08100008426.pdf:p3 | 08100007175.pdf:p1</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (3.78 s, citations verified): The cleanup plan for Silver Bow Creek was based on two premises—that the creek was a sewer and that restoration was technically impracticable—which have since been proven false [Source 5]. Additionally, the EPA operated under "bad assumptions" and "erroneous premises" for a long time, such as the claim that there was no smelting in Butte [Source 6].

<sub>Sources: 08100008372.pdf:p3 | 08100013420.pdf:p5 | 08100008401.pdf:p3 | 08100008386.pdf:p2 | 08100008360.pdf:p1 | 08100013420.pdf:p4</sub>

*Condensed (pymupdf_tables)* (4.41 s, citations verified): The cleanup plan for Silver Bow Creek was based on two premises—that the creek was a sewer and that restoration was technically impracticable—which have since been proven false [Source 2]. Community members expressed frustration that despite the signing of a Consent Decree two years ago, no dirt has been moved, and they criticized the decision to potentially use "dirty fill" or "dirty dirt" in the corridor [Source 1, Source 5].

<sub>Sources: 08100013420.pdf:p5 | 08100008360.pdf:p1 | 08100008454.pdf:p6 | 08100008386.pdf:p2 | 08100013420.pdf:p1 | 08100008401.pdf:p3</sub>

### Milltown Reservoir Sediments (MTD980717565)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (1.84 s, citations verified): NOT PRESENT

<sub>Sources: 08100020231.pdf:p5 | 081097885.pdf:p24 | 081551844.pdf:p45 | 081143085.pdf:p29 | 081189035.pdf:p16 | 081551844.pdf:p45</sub>

*Condensed (pymupdf_tables)* (0.79 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p13 | 081551844.pdf:p45 | 081189035.pdf:p16 | 08100020231.pdf:p38 | 081143085.pdf:p29 | 081097885.pdf:p24</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (0.74 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p46 | 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 08100010818.pdf:p27 | 081551844.pdf:p49</sub>

*Condensed (pymupdf_tables)* (0.74 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081189035.pdf:p36 | 081143085.pdf:p33 | 081551844.pdf:p47</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (0.75 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p49 | 081189035.pdf:p40 | 081551844.pdf:p46 | 081551844.pdf:p45</sub>

*Condensed (pymupdf_tables)* (0.66 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p50 | 081189035.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p47 | 081551844.pdf:p46</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (7.71 s, citations verified): The public raised concerns regarding the removal of old bridge piers/piers in the confluence area, tidying up remnants from early work like plastic fencing and dilapidated signage, and strengthening floodplain revegetation to improve riparian function [Source 5]. Additionally, some expressed concerns about the inundation and congestion of the river from recreationists during summer months [Source 6]. The provided sources do not state how the EPA responded to these specific concerns [Source 5, Source 6].

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p46 | 081551844.pdf:p45 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

*Condensed (pymupdf_tables)* (0.74 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p45 | 081143085.pdf:p33 | 081551844.pdf:p47 | 08100020231.pdf:p27</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (0.75 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p46 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

*Condensed (pymupdf_tables)* (0.74 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p47 | 08100020231.pdf:p27 | 081143085.pdf:p33</sub>

