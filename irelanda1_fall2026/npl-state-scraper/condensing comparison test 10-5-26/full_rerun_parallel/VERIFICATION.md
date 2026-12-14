# Parallel pipeline verification

**Result: PASS, nothing lost**

Baseline: `/scratch3/workspace/ergezerm_wit_edu-superfund/condensing comparison test 10-5-26`  
New run: `/scratch3/workspace/ergezerm_wit_edu-superfund/condensing comparison test 10-5-26/full_rerun_parallel`

Every output of the parallel run was compared with the original run. Only timing fields are allowed to differ.

| Check | Result | Detail |
|---|---|---|
| Same documents as baseline | ✅ pass | 123 new vs 123 baseline |
| pymupdf: condensed text identical | ✅ pass | 123 identical, 0 different, 0 missing |
| pypdf: condensed text identical | ✅ pass | 123 identical, 0 different, 0 missing |
| pymupdf_tables: condensed text identical | ✅ pass | 123 identical, 0 different, 0 missing |
| Every page present, in order | ✅ pass | 369 of 369 files complete |
| pymupdf: per-document metrics identical (excluding time) | ✅ pass | 123 documents, 19 columns, 0 differences |
| pypdf: per-document metrics identical (excluding time) | ✅ pass | 123 documents, 19 columns, 0 differences |
| pymupdf_tables: per-document metrics identical (excluding time) | ✅ pass | 123 documents, 19 columns, 0 differences |
| Original-PDF inventory identical (excluding time) | ✅ pass | 0 differences |
| pymupdf: page dataset identical | ✅ pass | 20,786 pages |
| pypdf: page dataset identical | ✅ pass | 20,756 pages |
| pymupdf_tables: page dataset identical | ✅ pass | 20,786 pages |
| Summary metrics identical (all sections except Speed) | ✅ pass | 12 metrics compared |

## Wall-clock time (same 32 cores)

| | Baseline | Parallel v2 |
|---|---:|---:|
| Condensing (SLURM array) | 34 min 37 s | 5 min 41 s |
| Merge + report | ~10 s (report only) | 0 min 14 s |
| **Total** | **34 min 47 s** | **5 min 55 s** |

**Speedup: 5.9x** with the same 8 tasks x 4 CPUs.

