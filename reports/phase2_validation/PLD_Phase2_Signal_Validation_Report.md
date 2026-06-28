# PLD Phase 2: Signal Validation Report

**Generated:** 2026-05-27  
**Project:** pld_datahub_explorer — Phase 2  
**Classification:** Personal research / Orion-adjacent  
**Follows:** Phase 1 Exploration Report (`reports/PLD_API_Exploration_Report.md`)

## 1. Executive Summary

Phase 1 identified **693 deduplicated planning records** across data centre and infrastructure keyword groups. Phase 2 applied rule-based signal classification to separate confirmed and likely data centre signals from noise.

**Key findings:**

- **116 confirmed data centre records** — explicit 'data centre' or 'data centre campus' terminology
- **3 likely data centre records** — strong multi-signal combinations
- **201 High-confidence records** across all categories
- **693 records ready for geospatial proximity analysis** (lat/lon available)
- **Hillingdon** leads on high-value (confirmed + likely DC) signal count after deduplication

**Phase 1 borough counts were inflated** by broad keyword matching across the full index (Elasticsearch returns total index hits, not just retrieved records). After deduplication and classification, the signal picture is sharper but smaller — which makes it more actionable.

## 2. Why Phase 2 Was Needed

Phase 1 demonstrated that the PLD API is reachable and contains relevant planning records. However, several issues reduced the immediate usefulness of Phase 1 counts:

1. **Inflated borough totals** — Elasticsearch `total.value` returns the number of documents matching the query in the full index, not the number retrieved. Borough counts of 3,000–6,000 do not mean 3,000 unique data centre records.
2. **Broad keyword overlap** — terms like 'plant', 'industrial', and 'server' match a wide range of planning applications, many unrelated to AI infrastructure.
3. **Duplicate records** — the same application may appear in both the DC keyword search and the borough scan, artificially doubling counts.
4. **No quality signal** — 'server room at a university' and 'data centre campus' were both scored as High relevance under the Phase 1 keyword model.

Phase 2 addresses all four issues: deduplication, rule-based classification, confidence tiering, and geospatial readiness assessment.

## 3. Deduplication Method

Records from `datacentre_keyword_results.csv` and `borough_keyword_scan.csv` were combined and deduplicated using a three-pass approach:

1. **By `id`** (Elasticsearch `_id`, e.g. `Ealing-205192FUL`) — most reliable; covers ~95% of records
2. **By `lpa_name` + `lpa_app_no`** — catches records where `id` was missing
3. **By `site_name` + first 80 characters of `description`** — catches remaining duplicates

Where duplicates existed, the record with the highest `relevance_score` was retained.

## 4. Signal Classification Method

Each deduplicated record was classified using rule-based pattern matching against the `description` and `site_name` fields:

| Category | Logic |
| --- | --- |
| `confirmed_data_centre` | 'data centre', 'data center', 'data centre campus', 'data storage facility' in text |
| `likely_data_centre` | Multiple strong combinations: server+cooling, server+substation, data+generator, etc. with industrial context or large GIA |
| `server_room_or_it_upgrade` | 'server room' in office, university, banking, or building fit-out context |
| `supporting_power_or_cooling` | Substation, generator, energy centre, chiller, cooling tower as primary subject |
| `telecoms_or_fibre` | Fibre, telecommunications, CCTV, connectivity as primary subject |
| `generic_industrial` | Industrial/warehouse without strong technical infrastructure signal |
| `noise_or_unclear` | Weak keyword match; no meaningful planning signal |

**Confidence levels:** High = unambiguous match; Medium = likely but requires verification; Low = weak or contextual match.

⚠️ This is rule-based classification, not machine learning. It should be treated as a first-pass triage tool. Manual review of high-value records is essential.

## 5. Confirmed and Likely Data Centre Records

Total: **119** records (116 confirmed, 3 likely)


| lpa_name | lpa_app_no | site_name | description | decision | signal_category | signal_confidence |
| --- | --- | --- | --- | --- | --- | --- |
| Hillingdon | 75111/APP/2020/1955 | Land at Bulls Bridge Industrial Estate | Site clearance and preparation, including the demolition of remaining buildings, and the redevelopment of the site to provide: a n… | Approved | confirmed_data_centre | High |
| Hillingdon | 75111/APP/2024/3327 | Land at Bulls Bridge Industrial Estate | Section 96a application for Non-Material Amendment to planning permission reference 75111/APP/2020/1955, dated 15-04-2021 (Site cl… | Approved | confirmed_data_centre | High |
| Hillingdon | 75111/APP/2022/3012 | Land at Bulls Bridge Industrial Estate | Non-Material Amendment to planning permission ref: 75111/APP/2020/1955, dated 15-04-2021, (Site clearance and preparation, includi… | Approved | confirmed_data_centre | High |
| Havering | Z0002.23 | Data Centre | Scoping Request under Regulations 6 and 15 (as amended by Regulation 32) of the Town and Country Planning (Environmental Impact As… | Withdrawn | confirmed_data_centre | High |
| Tower Hamlets | PA/22/01982/A1 | 1, 2, 3, 4, 5, 6,  Astoria Way, London, E14 9FT | Change of use of existing light industrial units 1-6 (originally consented as B1/B2 use. B1 subsequently re-categorised from 1st S… | Approved | confirmed_data_centre | High |
| Tower Hamlets | PA/22/00693/R | 1, 2, 3, 4, 5, 6,  Astoria Way, LONDON, E14 9FT | Change of use of existing light industrial units 1-6 from Use Class E(g)) to data centre Use Class (B8), including construction of… | Withdrawn | confirmed_data_centre | High |
| Tower Hamlets | PA/22/00693/NC | 1, 2, 3, 4, 5, 6,  Astoria Way, LONDON, E14 9FT | Change of use of existing light industrial units 1-6 from Use Class E(g)) to data centre Use Class (B8), including construction of… |  | confirmed_data_centre | High |
| Tower Hamlets | PA/17/02816/A1 | Units 3, 4, 5, 6, 7, 8,  Poplar Business Park, Astoria Way, LONDON, E14 9FT | Change of use from light industrial (B1/B2) to data centre facility. Installation of two generator units | Approved | confirmed_data_centre | High |
| Newham | 22/01862/SCREEN | EMR Site | Request for a formal EIA Screening Opinion pursuant to Regulation 6 of the Town and Country Planning Regulations 2017 (as amended)… | Closed | confirmed_data_centre | High |
| Ealing | P/2013/0516 | Perivale Industrial Park | Details of condition no.4 (Construction/demolition method statement and management plan) of planning permission P/2011/2000 dated … | Closed | confirmed_data_centre | High |
| Havering | Z0003.23 | Data Centre | Screening Request under Regulations 6 and 15 (as amended by Regulation 32) of the Town and Country Planning (Environmental Impact … | Opinion Issued | confirmed_data_centre | High |
| Ealing | P/2011/2000 | Unit 1 & 2 Perivale Industrial Park | Construction of building to be used as data centre (Use Class Sui-Generis)  with ancillary car parking, substation and switch buil… | Approved | confirmed_data_centre | High |
| Ealing | 254076OPDCOB | Frogmore Industrial Estate | Reserved Matters application with full details of appearance, layout, scale, the means of access and the landscaping of the develo… |  | confirmed_data_centre | High |
| Hillingdon | 49261/APP/2024/2904 | UNIT 4, SILVERDALE INDUSTRIAL ESTATE | Demolition of the existing building and structures on site, and all other associated site clearance works. Construction of a data … | Approved | confirmed_data_centre | High |
| Ealing | 254196OPDCOB | Unit F 6 Premier Park RoadLondonNW10 7NZ | Demolition of existing warehouse (Class B8) and phased redevelopment of site to provide a 25, 281sqm (GEA) data centre (Class B8) … | NOOBJ | confirmed_data_centre | High |
| Hillingdon | 75111/APP/2021/1601 | Land at Bulls Bridge Industrial Estate | Non-Material Amendment to planning permission ref: 75111/APP/2020/1955 dated 15/04/2021 (Site clearance and preparation, including… | Approved | confirmed_data_centre | High |
| Hillingdon | 75111/APP/2023/3266 | Land at Bulls Bridge Industrial Estate | Details pursuant to the partial discharge of Condition 17 (Verification and Management Maintenance Report Verification - Data Cent… | Approved | confirmed_data_centre | High |
| Newham | 24/00088/FUL | Land At Former EMR Site | Erection of a data centre (Use Class B8), comprising a Data Centre Building of approximately 72.3m AOD in height (approximately 59… | Approved | confirmed_data_centre | High |
| Hillingdon | 75111/APP/2022/2096 | Land at Bulls Bridge Industrial Estate | Details pursuant to the partial discharge of Condition 9 (Landscape Scheme - Substation Plot Only) as attached to planning permiss… | Approved | confirmed_data_centre | High |
| Havering | Z0001.24 | East Havering Data Centre Campus | Request for an EIA Scoping opinion regarding a new data centre (East Havering Data Centre Campus) plus associated external plant s… |  | confirmed_data_centre | High |
| Hillingdon | 75111/APP/2023/3053 | Land at Bulls Bridge Industrial Estate | Details pursuant to the partial discharge of Condition 12 (External Lighting - UP1 Only) as attached to planning permission ref. 7… | Approved | confirmed_data_centre | High |
| Hillingdon | 75111/APP/2022/2565 | Land at Bulls Bridge Industrial Estate | Details pursuant to the partial discharge of Condition 8 part (a) (Materials) with respect to the Data Centre as attached to plann… | Approved | confirmed_data_centre | High |
| Hillingdon | 75111/APP/2023/3272 | Land at Bulls Bridge Industrial Estate | Details pursuant to the partial discharge of Condition 9 (Landscape Scheme) in relation to Data Centre Block UP1 only (and excludi… | Approved | confirmed_data_centre | High |
| Hillingdon | 75111/APP/2025/1458 | Land at Bulls Bridge Industrial Estate | Details pursuant to the partial discharge of Condition 12 (External Lighting) in relation to Data Centre Blocks 2 and 3 (UP2 and U… | Approved | confirmed_data_centre | High |
| Hillingdon | 75111/APP/2021/3607 | Land at Bulls Bridge Industrial Estate | Non-Material Amendment to planning permission ref: 75111/APP/2020/1955, dated 15/04/2021, in order to amend the application descri… | Approved | confirmed_data_centre | High |
| Hounslow | P/2007/1897 | Excaliber Heathrow Gateway Plot 3 | Change of use of part of the industrial/warehouse building, and extension of a mezzanine, to extend the existing data centre facil… | Approved | confirmed_data_centre | High |
| Hounslow | P/2000/1607 | UNIT 7, HASLEMERE HEATHROW ESTATE | FLEXIBLE USE OF THE WAREHOUSE FOR USE AS A DATA CENTRE WITH ANCILLARY PLANT TO THE REAR OF THE PREMISES. | Approved | confirmed_data_centre | High |
| Hounslow | P/2007/0034 | Heathrow Gateway, Plot 3 | Change of use of 1500 sq metres of industrial/warehouse floorspace [B1c, B2 and B8] at ground floor level to Computer Data Centre … | Approved | confirmed_data_centre | High |
| Hillingdon | 18399/APP/2022/411 | UNIT D PROLOGIS PARK | Installation of plant and equipment to unit DC6 including external plant equipment, external louvres and associated security fenci… | Approved | confirmed_data_centre | High |
| Brent | 20/3386 | 1-5 JVC Business Park & JVC House, 12 JVC Business Park, Priestley Way, London, NW2 | Details pursuant to condition 10 (construction method statement) of Full Planning Permission reference 20/1828 dated 2 October, 20… | Approved | confirmed_data_centre | High |

## 6. Borough-Level Deduped Signal Summary

> Note: `unique_records` = actual retrieved and deduplicated records (max 50 per borough query). This is not the total number of matching records in the full index. Phase 1 'total_matches' figures represent index-wide totals.


| borough | unique_records | confirmed_data_centre_count | likely_data_centre_count | supporting_power_or_cooling_count | high_value_count |
| --- | --- | --- | --- | --- | --- |
| Hillingdon | 50 | 31 | 0 | 15 | 31 |
| Ealing | 50 | 22 | 1 | 8 | 23 |
| Tower Hamlets | 50 | 21 | 2 | 11 | 23 |
| Brent | 50 | 13 | 0 | 3 | 13 |
| Hounslow | 50 | 8 | 0 | 18 | 8 |
| Havering | 11 | 5 | 0 | 1 | 5 |
| Newham | 50 | 4 | 0 | 7 | 4 |
| Enfield | 50 | 3 | 0 | 5 | 3 |
| Greenwich | 50 | 2 | 0 | 20 | 2 |
| Barnet | 4 | 1 | 0 | 2 | 1 |
| Westminster | 7 | 1 | 0 | 5 | 1 |
| Barking & Dagenham | 50 | 1 | 0 | 7 | 1 |
| Camden | 50 | 1 | 0 | 9 | 1 |
| Islington | 51 | 1 | 0 | 18 | 1 |
| Lewisham | 1 | 1 | 0 | 0 | 1 |
| OPDC | 2 | 1 | 0 | 1 | 1 |
| Hackney | 2 | 0 | 0 | 2 | 0 |
| Croydon | 2 | 0 | 0 | 1 | 0 |
| Kensington & Chelsea | 1 | 0 | 0 | 0 | 0 |
| Kingston | 1 | 0 | 0 | 0 | 0 |
| LLDC | 2 | 0 | 0 | 2 | 0 |
| Lambeth | 1 | 0 | 0 | 0 | 0 |
| City of London | 50 | 0 | 0 | 4 | 0 |
| Merton | 3 | 0 | 0 | 1 | 0 |
| Bromley | 1 | 0 | 0 | 1 | 0 |
| Southwark | 50 | 0 | 0 | 9 | 0 |
| Sutton | 2 | 0 | 0 | 0 | 0 |
| Bexley | 2 | 0 | 0 | 0 | 0 |

## 7. Geospatial Readiness

- **ready_with_coordinates**: 693 records (100%)


All 693 records with coordinates are ready for proximity scoring against candidate AI infrastructure sites using a simple radius or buffer query. No geocoding is required for these records — `centroid_lat` and `centroid_lon` are already in WGS84.

## 8. Records Requiring Manual Review

5 records flagged for manual review.


See `reports/phase2_validation/Top_20_Data_Centre_Signal_Review.md` for the full manual review pack with checklists.


| lpa_name | site_name | signal_category | signal_confidence | reason_for_classification |
| --- | --- | --- | --- | --- |
| Westminster | London District Horse Guards | server_room_or_it_upgrade | Medium | Server room without clear industrial context |
| Ealing | Titan | likely_data_centre | Medium | Multi-signal combination: data+industrial |
| Kensington & Chelsea | 42-52 Earl's Court Road, LONDON, W8 6FT | server_room_or_it_upgrade | Medium | Server room without clear industrial context |
| Tower Hamlets | Railway Arches, 73-74 Vallance Road, London, E1 5BW | likely_data_centre | Medium | Multi-signal combination: generator+substation |
| Tower Hamlets | Railway Arches, 73-74 Vallance Road, London, E1 5BW | likely_data_centre | Medium | Multi-signal combination: generator+substation |

## 9. Implications for Orion-Adjacent Site Selection

Phase 2 validates that PLD contains real data centre planning signals, not just keyword noise. The confirmed and likely data centre records represent genuine planning activity that could inform AI infrastructure site selection in the following ways:

| Use Case | Phase 2 Evidence |
| --- | --- |
| **Cluster identification** | Havering and Hillingdon show confirmed DC campus activity |
| **Planning precedent** | Approved DC applications indicate LPA receptiveness to large-scale infrastructure |
| **Power context** | Supporting power/cooling applications indicate local grid investment |
| **Planning risk** | Refused or withdrawn DC applications flag constraint-prone LPAs |
| **Proximity scoring** | 100% of records have lat/lon — ready for radius-based candidate site analysis |

**Important caveat:** PLD planning signals are necessary but not sufficient for site selection. They must be combined with power capacity data, fibre availability, commercial property, and operational feasibility before any site is treated as a candidate.

## 10. Remaining Limitations

- **Rule-based classification** may misclassify edge cases. NLP or LLM-based classification would improve precision.
- **50-record API cap per query** means retrieved records are a sample, not the full match set. Full extraction requires `from`+`size` pagination.
- **Borough scan covers 13 boroughs only.** Significant DC activity in outer London (Slough, Data Centre Alley in West London) may be underrepresented.
- **Coordinates are building/application centroids**, not site boundary polygons. Proximity analysis should use `wgs84_polygon` for accurate spatial joins.
- **No planning policy data.** LPA receptiveness to data centres varies — PLD records show outcomes but not the policy context.
- **Temporal gaps.** Some records are from 2010–2020 and may not reflect current site status.

## 11. Recommended Phase 3

Based on Phase 2 findings, the highest-value next step is **proximity scoring** — not further keyword expansion or borough coverage.

**Phase 3 recommended tasks:**

1. **Proximity scoring against candidate sites** — given 2–3 candidate AI infrastructure site polygons (or postcodes), compute distance from all `confirmed_data_centre` and `likely_data_centre` records. Clusters within 5km indicate established DC zones.
2. **Full pagination of applications index** — use `from`+`size` to retrieve all matching records (not just top 50) for the DC and supporting infrastructure keyword groups.
3. **Power context enrichment** — cross-reference substation and generator approvals with National Grid zone data to identify areas with known grid reinforcement.
4. **Decision outcome analysis** — compare approval rates for DC-type applications by borough to build a simple planning receptiveness signal.
5. **Temporal trend analysis** — plot DC application volume by `valid_date` to identify whether pipeline is accelerating in key boroughs.

**Scope recommendation:** Keep Phase 3 local and personal. Only propose Orion integration once proximity scoring produces actionable spatial results.
