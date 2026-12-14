# RAG: original PDFs vs condensed text

**Setup:** embeddings `e5-mistral-7b`, LLM `gemma4-27b`, top-k 6, chunks 2400/300 chars, first 50 pages per document (0 = all), GPU NVIDIA H200 NVL. Same prompt, retrieval and citation check as `benchmark_rag.py`.

## Speed

| Site | Source | Docs | Pages | Chunks | Extract s | Embed s | Retrieval ms (avg) | Generation s (avg) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Anaconda Co. Smelter | Original PDFs (pypdf) | 242 | 7,997 | 7,933 | 390.9 | 329.0 | 481.4 | 2.87 |
| Anaconda Co. Smelter | Condensed (pymupdf) | 234 | 7,611 | 7,466 | 1.3 | 266.6 | 16.2 | 2.60 |
| Silver Bow Creek/Butte Area | Original PDFs (pypdf) | 732 | 12,901 | 13,068 | 568.9 | 698.1 | 234.5 | 3.31 |
| Silver Bow Creek/Butte Area | Condensed (pymupdf) | 728 | 12,882 | 13,060 | 8.2 | 556.6 | 19.8 | 2.88 |
| Milltown Reservoir Sediments | Original PDFs (pypdf) | 29 | 1,090 | 797 | 21.3 | 42.5 | 182.5 | 1.89 |
| Milltown Reservoir Sediments | Condensed (pymupdf) | 29 | 1,090 | 806 | 1.5 | 46.3 | 13.0 | 2.17 |

Extract = getting text out (pypdf at index time vs reading the condensed .txt files). Model loading is excluded; embedding and LLM load times are in the timing CSVs.

## Answer quality

| Metric | Original PDFs (pypdf) | Condensed (pymupdf) |
|---|---:|---:|
| Answers | 15 | 15 |
| Citations verified | 100% | 100% |
| Answers with at least one citation | 27% | 40% |
| NOT PRESENT | 7 | 7 |
| Avg answer length | 174 chars | 203 chars |
| Max answer length | 576 chars | 587 chars |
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
| Silver Bow Creek/Butte Area | Q0 | 4 | 08100008371.pdf, 08100008395.pdf | 08100007227.pdf, 08100008417.pdf |
| Silver Bow Creek/Butte Area | Q1 | 2 | 08100007169.pdf, 08100008360.pdf, 08100008372.pdf, 08100008454.pdf | 08100007209.pdf, 08100007215.pdf, 08100008461.pdf |
| Silver Bow Creek/Butte Area | Q2 | 6 | - | - |
| Silver Bow Creek/Butte Area | Q3 | 4 | 08100008372.pdf | 08100008411.pdf, 08100008426.pdf |
| Silver Bow Creek/Butte Area | Q4 | 2 | 08100008360.pdf, 08100008372.pdf, 08100008386.pdf | 08100007215.pdf, 08100007230.pdf |
| Milltown Reservoir Sediments | Q0 | 4 | 081097885.pdf | - |
| Milltown Reservoir Sediments | Q1 | 1 | 08100010818.pdf | 081143085.pdf |
| Milltown Reservoir Sediments | Q2 | 2 | - | 081143085.pdf |
| Milltown Reservoir Sediments | Q3 | 3 | - | - |
| Milltown Reservoir Sediments | Q4 | 3 | - | - |

## Answers

### Anaconda Co. Smelter (MTD093291656)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (3.14 s, citations verified): NOT PRESENT

<sub>Sources: 081970820.pdf:p17 | 081962507.pdf:p9 | 081970820.pdf:p32 | 081970820.pdf:p15 | 081970820.pdf:p13 | 081970820.pdf:p33</sub>

*Condensed (pymupdf)* (0.92 s, citations verified): NOT PRESENT

<sub>Sources: 081970820.pdf:p15 | 081962507.pdf:p9 | 08100007604.pdf:p1 | 081970820.pdf:p33 | 081970820.pdf:p32 | 081970820.pdf:p39</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (3.58 s, citations verified): ARCO and BP are identified as responsible companies [Source 5, Source 6]. The provided sources do not state how these companies were connected to the mining [Source 1, Source 2, Source 3, Source 4, Source 5, Source 6].

<sub>Sources: 08100007622.pdf:p4 | 081962507.pdf:p9 | 08100014154.pdf:p28 | 081962507.pdf:p10 | 081962507.pdf:p8 | 08100017900.pdf:p40</sub>

*Condensed (pymupdf)* (2.46 s, citations verified): ARCO and Atlantic Richfield are identified as being involved in the site [Source 4, Source 5]. The provided sources do not state how these companies were connected to the mining [NOT PRESENT].

<sub>Sources: 08100007622.pdf:p4 | 081962507.pdf:p9 | 08100007604.pdf:p1 | 08100014154.pdf:p27 | 081962507.pdf:p10 | 081962507.pdf:p8</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (1.38 s, citations verified): NOT PRESENT

<sub>Sources: 081962507.pdf:p9 | 08100007622.pdf:p4 | 081962507.pdf:p9 | 081962507.pdf:p10 | 081962507.pdf:p8 | 08100017900.pdf:p40</sub>

*Condensed (pymupdf)* (3.09 s, citations verified): One resident believes the remediation solution prioritized cost over protecting human health [Source 6]. Another individual questioned what is being done to address the effects of toxic chemicals in Anaconda on the neurological and developmental abilities of children [Source 5].

<sub>Sources: 081962507.pdf:p9 | 08100007604.pdf:p1 | 08100007622.pdf:p4 | 081962507.pdf:p9 | 081962507.pdf:p8 | 08100017900.pdf:p39</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (5.48 s, citations verified): Public concerns include the potential for weather to disturb waste covered with clean soil, the risk of cancer from remaining high arsenic and metals concentrations, and the belief that the remediation solution prioritized cost over human health [Source 2]. Other concerns involve blowing slag contaminating remediated areas, the lack of an easy source of public information, and the realism of the 2025 active cleanup goal [Source 4]. The EPA has responded by keeping the community informed through a new website and presenting technical information to the public [Source 2].

<sub>Sources: 08100014154.pdf:p28 | 08100017900.pdf:p40 | 081962507.pdf:p10 | 08100014154.pdf:p26 | 08100017900.pdf:p39 | 08100007622.pdf:p4</sub>

*Condensed (pymupdf)* (5.55 s, citations verified): Public concerns include the potential for weather and climate to disturb waste covered with clean soil, the cancer risk from leaving high arsenic and metals concentrations in place, and the belief that the remediation solution prioritized cost over human health [Source 5]. Other concerns involve blowing slag contaminating remediated areas and the water treatment facility, the need for revegetation to prevent soil erosion and blowing dust, and the unrealistic 2025 goal for active cleanup [Source 3]. The provided sources do not state how the EPA responded to these specific concerns.

<sub>Sources: 08100017900.pdf:p39 | 08100014154.pdf:p27 | 08100014154.pdf:p26 | 08100007622.pdf:p4 | 08100017900.pdf:p39 | 081962507.pdf:p10</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (0.76 s, citations verified): NOT PRESENT

<sub>Sources: 081962507.pdf:p10 | 081962507.pdf:p9 | 08100007622.pdf:p4 | 081962507.pdf:p8 | 08100014154.pdf:p28 | 08100014154.pdf:p27</sub>

*Condensed (pymupdf)* (0.96 s, citations verified): NOT PRESENT

<sub>Sources: 08100007622.pdf:p4 | 08100017900.pdf:p39 | 081962507.pdf:p10 | 081962507.pdf:p8 | 081962507.pdf:p9 | 08100007604.pdf:p1</sub>

### Silver Bow Creek/Butte Area (MTD980502777)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (3.26 s, citations verified): Mining occurred for hundreds of years [Source 1, Source 4, Source 6] to mine ore [Source 1, Source 2, Source 3, Source 4, Source 6].

<sub>Sources: 08100008388.pdf:p3 | 08100008406.pdf:p2 | 08100008360.pdf:p1 | 08100008371.pdf:p3 | 08100007280.pdf:p38 | 08100008395.pdf:p2</sub>

*Condensed (pymupdf)* (0.86 s, citations verified): NOT PRESENT

<sub>Sources: 08100008406.pdf:p2 | 08100007280.pdf:p38 | 08100008388.pdf:p3 | 08100008360.pdf:p1 | 08100008417.pdf:p5 | 08100007227.pdf:p9</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (2.54 s, citations verified): ARCO and BP are identified as parties involved in the area [Source 2, Source 6]. The provided sources do not state how these companies were connected to the mining [Source 2, Source 6].

<sub>Sources: 08100008372.pdf:p3 | 08100008402.pdf:p2 | 08100008454.pdf:p6 | 08100007168.pdf:p5 | 08100007169.pdf:p4 | 08100008360.pdf:p1</sub>

*Condensed (pymupdf)* (3.87 s, citations verified): The Anaconda Company is mentioned as having purchased blocks and neighborhoods of homes to establish the Berkeley pit for commercial enterprise [Source 1, Source 5]. ARCO is identified as a Potentially Responsible Party involved in a $37 million buy-out on cleanup and a $49 million Allocation Agreement with Butte Silver Bow [Source 4, Source 6].

<sub>Sources: 08100007209.pdf:p6 | 08100008461.pdf:p3 | 08100007168.pdf:p5 | 08100008402.pdf:p2 | 08100007215.pdf:p4 | 08100008402.pdf:p6</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (3.41 s, citations verified): Documented health effects include two major cancers (ovarian and bladder) in a resident born and raised in Butte [Source 1, Source 4]. Additionally, there are concerns regarding the effects of contaminants of concern on the elderly, the poor, and children [Source 1, Source 5].

<sub>Sources: 08100007167.pdf:p5 | 08100008461.pdf:p3 | 08100013420.pdf:p4 | 08100007226.pdf:p4 | 08100007218.pdf:p3 | 08100008451.pdf:p3</sub>

*Condensed (pymupdf)* (3.33 s, citations verified): One individual born and raised in Butte had ovarian and bladder cancers, and her mother died of bladder cancer [Source 1, Source 5]. Additionally, a contaminated groundwater plume from the Parrot Plume flows under Butte homes and the Columbus Plaza, affecting elderly retirees and disabled residents [Source 3].

<sub>Sources: 08100007167.pdf:p5 | 08100008461.pdf:p3 | 08100008451.pdf:p3 | 08100013420.pdf:p4 | 08100007226.pdf:p4 | 08100007218.pdf:p3</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (3.79 s, citations verified): Public concerns include the use of "dirty fill" or "dirty dirt" [Source 3, Source 5], the effectiveness of action levels [Source 5], and the quality of the proposed solution [Source 4, Source 6]. The EPA responded that data indicates the cleanup has been effective and that the work performed is what should be done [Source 3].

<sub>Sources: 08100008454.pdf:p6 | 08100008372.pdf:p3 | 08100013420.pdf:p5 | 08100008389.pdf:p1 | 08100013420.pdf:p1 | 08100007175.pdf:p2</sub>

*Condensed (pymupdf)* (5.39 s, citations verified): Public concerns include the lack of progress on cleaning Silver Bow Creek [Source 1], the use of "dirty fill" [Source 1], and whether action levels are protective of human health, particularly for children [Source 1]. Additionally, some community members described the proposal as "incompetent and inferior" [Source 6] and "failed" [Source 3]. The EPA's response is described by one individual as providing "canned form letter" replies to comments [Source 6].

<sub>Sources: 08100013420.pdf:p1 | 08100008454.pdf:p6 | 08100008389.pdf:p1 | 08100008426.pdf:p3 | 08100008411.pdf:p3 | 08100007175.pdf:p1</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (3.55 s, citations verified): The cleanup of Silver Bow Creek was based on the premises that the creek was "sewer" and that it was "technically impracticable" to restore the creek and corridor, leading to contaminated "waste in place" [Source 5]. These premises have since been "proven to be totally false and inaccurate" [Source 5].

<sub>Sources: 08100008372.pdf:p3 | 08100013420.pdf:p5 | 08100008401.pdf:p3 | 08100008386.pdf:p2 | 08100008360.pdf:p1 | 08100013420.pdf:p4</sub>

*Condensed (pymupdf)* (0.97 s, citations verified): NOT PRESENT

<sub>Sources: 08100013420.pdf:p1 | 08100013420.pdf:p4 | 08100007230.pdf:p12 | 08100007230.pdf:p9 | 08100008401.pdf:p3 | 08100007215.pdf:p5</sub>

### Milltown Reservoir Sediments (MTD980717565)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (1.36 s, citations verified): NOT PRESENT

<sub>Sources: 08100020231.pdf:p5 | 081097885.pdf:p24 | 081551844.pdf:p45 | 081143085.pdf:p29 | 081189035.pdf:p16 | 081551844.pdf:p45</sub>

*Condensed (pymupdf)* (1.00 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p13 | 081143085.pdf:p29 | 081189035.pdf:p16 | 081551844.pdf:p45 | 081551844.pdf:p45 | 08100020231.pdf:p5</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (0.87 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p46 | 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 08100010818.pdf:p27 | 081551844.pdf:p49</sub>

*Condensed (pymupdf)* (0.85 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081143085.pdf:p50 | 081551844.pdf:p35 | 081551844.pdf:p47</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (0.80 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p49 | 081189035.pdf:p40 | 081551844.pdf:p46 | 081551844.pdf:p45</sub>

*Condensed (pymupdf)* (3.13 s, citations verified): Human health risks are generally acceptable for recreators (children at parks, tubers, and fishermen) and ranch or farm workers [Source 1]. However, risks may be unacceptable on historically irrigated lands where residential development has occurred or may occur in the future [Source 1].

<sub>Sources: 081143085.pdf:p50 | 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081189035.pdf:p40 | 081551844.pdf:p47</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (5.43 s, citations verified): Public concerns included poor vegetation at the former bypass channel [Source 1, Source 4], arsenic exceedances in a waste monitoring well at an on-site repository [Source 1, Source 4], and the need for clearer signage and updated information on the groundwater plume [Source 5]. Other suggestions included removing old bridge piers in the confluence area and tidying up remnants like dilapidated signage and plastic fencing [Source 5, Source 6]. The provided sources do not state how the EPA responded to these concerns.

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p46 | 081551844.pdf:p45 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

*Condensed (pymupdf)* (5.06 s, citations verified): Public concerns included poor vegetation at the former bypass channel [Source 2], arsenic exceedances in a waste monitoring well at an on-site repository [Source 2], and the need for clearer signage and updated information on the groundwater arsenic plume [Source 5]. Other suggestions included removing old bridge piers in the confluence area and tidying up remnants like dilapidated signage and plastic fencing [Source 5]. The provided sources do not state how the EPA responded to these concerns.

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p47 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (0.99 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p46 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

*Condensed (pymupdf)* (0.81 s, citations verified): NOT PRESENT

<sub>Sources: 081551844.pdf:p45 | 081551844.pdf:p45 | 081551844.pdf:p46 | 081551844.pdf:p47 | 08100020231.pdf:p27 | 08100010818.pdf:p27</sub>

