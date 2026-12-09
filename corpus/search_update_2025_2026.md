# Literature search update, 2025-2026

Run on 2026-12-10 against OpenAlex (api.openalex.org), which indexes IEEE Xplore,
ACM, Elsevier, Springer, MDPI and arXiv records. Screening was done with Claude
(Anthropic) from titles and abstracts and checked by the authors.

## Query (title and abstract)

    (caching OR "cache placement" OR "content placement")
    AND (mobility OR "mobile users" OR "random waypoint" OR sojourn
         OR "contact duration" OR trajectory OR handover)
    AND (edge OR D2D OR "device-to-device" OR vehicular OR "small cell"
         OR "small base station" OR femtocaching OR UAV OR RSU OR "roadside unit")

OpenAlex filter: `title_and_abstract.search:<query>,publication_year:<years>`.

Records per year, 2013-2026 (1,725 in total): 2013: 11, 2014: 25, 2015: 33,
2016: 68, 2017: 99, 2018: 159, 2019: 177, 2020: 169, 2021: 150, 2022: 137,
2023: 151, 2024: 148, 2025: 162, 2026: 236. Records before 2025 were not
re-screened; the corpus for 2013-2024 is the one coded for the earlier versions.

## Funnel for 2025-2026

| Stage | Records |
|---|---|
| Identified (2025: 162, 2026: 236) | 398 |
| After removing duplicates (same normalized title; the published version kept over a preprint) | 390 |
| After removing non-research records (10 datasets, 7 software, 10 theses, 5 other, 2 reports, 2 conference abstracts, 1 book, 1 editorial) | 352 |
| Reviews and surveys, set aside for Table 1 | 17 |
| Primary studies screened | 335 |
| Criterion 1: a caching decision for moving users, from title and abstract (52 records without an abstract screened on the title; none qualified) | 292 |
| Criterion 2: the abstract reports an evaluation over speed, mobility models, dwell or travel time, or a mobility trace (keyword flag, then reading) | 7 |
| Included after reading the full text or, where not accessible, the abstract | 2 |

Excluded at the last stage: no caching decision evaluated (2: a D2D simulation
framework, COMSNETS 2025; an NDN publish-subscribe scheme for UAV swarms, ICET 2026),
mobility not varied in the evaluation (2: VTC 2026-Spring NDN caching; IEEE TWC
2025 EH/MEC service caching), not written in English (1: Chinese Journal on
Internet of Things 2026, RSU caching with network coding).

Included:
- K. Tantayakul, W. Panichpattanakul, A. Intana, P. Sornlertlamvanich, "Edge
  caching strategies for seamless handover in SDN-enabled connected cars,"
  Future Internet 17(11):525, 2025, doi:10.3390/fi17110525 (full text).
- L. Xu, K. Meng, D. Li, R. Wang, L. Cong, "Adaptive video segment pre-caching
  with varying travel duration for Internet of Vehicles," IEEE Internet of
  Things Journal, 2025, early access, doi:10.1109/JIOT.2025.3587768 (abstract).

## Surveys, 2025-2026

The 17 reviews above, plus a second query on titles,
`(caching OR "edge caching" OR "proactive caching") AND (survey OR review OR tutorial)`,
2025-2026 (39 records). Surveys of edge or wireless caching added to Table 1:
Akrami et al. (IEEE Access 2025), Shafaie et al. (Arch. Comput. Methods Eng. 2025),
Naeem et al. (Sensors 2025), Baidya and Moh (Comput. Sci. Rev. 2026),
Naeem et al. (IEEE COMST 2026), Rezki et al. (IC3IT 2026). The others cover
processor, KV-cache, LLM-serving, database or security caching.
