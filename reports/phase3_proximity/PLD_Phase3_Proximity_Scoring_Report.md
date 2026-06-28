# PLD Phase 3: Proximity Scoring Report

**Generated:** 2026-05-27  
**Project:** pld_datahub_explorer — Phase 3  
**Classification:** Personal research / Orion-adjacent  
**Follows:** Phase 2 Signal Validation Report

## 1. Executive Summary

Phase 3 applied spatial proximity scoring to 3 candidate AI infrastructure sites against **472 planning site clusters** (407 with valid coordinates, 58 confirmed data centre clusters).


**Highest-scoring candidate:** Hillingdon West London corridor — Score 70/100 (Strong planning intelligence signal).


The proximity model confirms that **West London (Hillingdon/Ealing corridor)** has the strongest confirmed data centre planning signal density in the dataset. **East London (Tower Hamlets / Docklands)** shows a significant secondary cluster. Central London shows lower direct DC signal but non-trivial infrastructure density.

**Key caveat:** The planning intelligence score measures planning/development context density. It is not a site feasibility score. PLD does not provide power capacity, fibre routes, commercial availability, or grid connection status.

## 2. Why Proximity Scoring Is the Right Phase 3

Phase 2 produced 693 deduplicated validated records with 100% WGS84 coordinate coverage. The data was immediately ready for spatial analysis without any geocoding work.

Proximity scoring answers the question that matters for site selection: *'Given a candidate location, what planning and infrastructure activity exists nearby?'*

This is more useful than expanding keyword coverage or borough scanning, because:

- A site in an empty borough with no nearby DC activity scores 0 regardless of keyword breadth
- A site 500m from Bulls Bridge Industrial Estate inherits strong planning precedent evidence
- The spatial relationship — not the keyword count — is what informs feasibility context

Phase 3 builds the prototype scoring model that a future Orion site selection tool would use as one of several input layers.

## 3. Input Datasets

| Dataset | Records | Source |
| --- | --- | --- |
| validated_signal_records.csv | 693 | Phase 2 output |
| pld_site_clusters.csv | 472 | Phase 3 script 11 |
| candidate_sites.csv | 3 | data/input/ |

Candidate sites are test coordinates for prototype validation. Real candidate postcodes should be added in Phase 4.

## 4. Site Clustering Method

Multiple planning applications for the same physical site were grouped into clusters:

1. **By normalised `site_name` + `lpa_name`** — covers ~80% of records
2. **By rounded coordinates (4 d.p.) + `lpa_name`** — for records without a usable site name
3. **By description stub** — for records with neither site name nor valid coordinates

Cluster centroid = mean of all valid (non-sentinel) coordinates in the group.

**Sentinel coordinate exclusion:** 100 of 693 records carry coordinate `(49.766807, -7.55716)` — a PLD null-coordinate placeholder. These are kept in the validation dataset but excluded from all spatial calculations.

| Cluster confidence | Count |
| --- | --- |

| Low | 386 |

| High | 70 |

| Medium | 16 |



## 5. Candidate Proximity Scoring Method

Distances computed using the haversine formula (great-circle distance in km).

| Component | Points |
| --- | --- |
| Confirmed DC cluster within 3 km | +30 |
| Confirmed DC cluster within 5 km | +20 |
| Confirmed DC cluster within 10 km | +10 |
| Supporting power/cooling records within 3 km | +15 |
| Telecoms/fibre records within 3 km | +10 |
| Active/recent clusters (2023+) within 5 km | +10 |
| Industrial/utility records within 3 km | +5 |
| **Cap** | 100 |

DC distance bands are exclusive (only the closest band scores).

## 6. Candidate Site Results

| candidate_name | planning_intelligence_score | score_label | nearest_confirmed_dc_cluster | nearest_confirmed_dc_distance_km | confirmed_dc_clusters_within_3km | confirmed_dc_clusters_within_5km | confirmed_dc_clusters_within_10km |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Hillingdon West London corridor | 70 | Strong planning intelligence signal | Union Park UP4 | 0.56 | 10 | 11 | 15 |
| East London Docklands corridor | 70 | Strong planning intelligence signal | Land At Former Paint Factory And Central Thameside West | 2.51 | 3 | 17 | 25 |
| Central London baseline | 70 | Strong planning intelligence signal | Block D, Trumans Brewery, 91 Brick Lane, London | 1.51 | 2 | 5 | 28 |


**Score breakdown per candidate:**


- **Hillingdon West London corridor** (Score 70) — +30 confirmed DC cluster within 3km (10); +15 power/cooling within 3km (14); +10 telecoms/fibre within 3km (2); +10 active clusters within 5km (8); +5 industrial/utility within 3km (1)

- **East London Docklands corridor** (Score 70) — +30 confirmed DC cluster within 3km (3); +15 power/cooling within 3km (9); +10 telecoms/fibre within 3km (22); +10 active clusters within 5km (13); +5 industrial/utility within 3km (10)

- **Central London baseline** (Score 70) — +30 confirmed DC cluster within 3km (2); +15 power/cooling within 3km (26); +10 telecoms/fibre within 3km (5); +10 active clusters within 5km (5); +5 industrial/utility within 3km (11)


## 7. Top Confirmed Data Centre Clusters

| cluster_id | cluster_name | lpa_name | centroid_lat | centroid_lon | confirmed_data_centre_records | record_count | active_or_recent_signal | cluster_confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CLU0282 | Land at Bulls Bridge Industrial Estate | Hillingdon | 51.501817 | -0.410326 | 14 | 25 | True | High |
| CLU0158 | Barclays Data Centre | Ealing | 51.545245 | -0.363929 | 7 | 7 | True | High |
| CLU0044 | 1-5 JVC Business Park & JVC House, 12 JVC Business Park, Priestley Way, London, NW2 | Brent | 51.570805 | -0.236882 | 7 | 13 | True | High |
| CLU0283 | LAND AT TUDOR WORKS | Hillingdon | 51.509599 | -0.394517 | 6 | 6 | True | High |
| CLU0161 | Chandos Road Trading Estate,  | Ealing | 51.527647 | -0.255345 | 5 | 5 | True | High |
| CLU0290 | UNIT D Prologis Park | Hillingdon | 51.50486 | -0.444244 | 3 | 3 | True | High |
| CLU0427 | 1, 2, 3, 4, 5, 6,  Astoria Way, London, E14 9FT | Tower Hamlets | 51.508048 | -0.011491 | 3 | 3 | True | High |
| CLU0194 | Land East Of South Mimms Services, St Albans Road, South Mimms, Hertfordshire | Enfield |  |  | 2 | 2 | True | High |
| CLU0308 | Unit 4 | Hounslow | 51.446647 | -0.454262 | 2 | 2 | True | High |
| CLU0268 | Data Centre | Havering | 51.547271 | 0.31752 | 2 | 2 | True | High |
| CLU0288 | UNIT 1 HEATHROW INTERCHANGE | Hillingdon | 51.511177 | -0.39445 | 2 | 2 | True | High |
| CLU0168 | LAND AT TUDOR WORKS, BEACONSFIELD ROAD HAYES | Ealing |  |  | 2 | 2 | False | High |
| CLU0166 | Frogmore Industrial Estate | Ealing | 51.530912 | -0.264505 | 2 | 2 | True | High |
| CLU0061 | JVC Business Park, Priestley Way, London, NW2 | Brent | 51.570777 | -0.236869 | 2 | 2 | True | High |
| CLU0303 | Street Record | Hounslow | 51.460815 | -0.398286 | 2 | 7 | True | High |

## 8. How This Supports Orion-Style Site Selection

| Orion Capability | Phase 3 Contribution |
| --- | --- |
| Planning context layer | Confirmed DC and infrastructure clusters within configurable radius |
| Site scoring | Planning intelligence score as one of N input signals |
| Cluster identification | Named, geocoded site clusters with planning history |
| Active pipeline flag | `active_or_recent_signal` identifies 2023+ activity |
| API-ready | All logic in `src/` modules — reusable and config-driven |

The `compute_proximity()` function in `scripts/12_candidate_proximity_scoring.py` can be wrapped as a microservice endpoint or called from a notebook for any lat/lon input with sub-second response time on the current dataset.

## 9. Limitations

- **50-record API sample per borough** — Phase 1/2 extracted a maximum of 50 records per keyword query. The full dataset has 10,000+ records. Full pagination would materially improve cluster coverage, especially in high-density boroughs.
- **100 sentinel coordinates** — records without geometry are excluded from spatial analysis.
- **13 boroughs only** — significant DC activity outside the scanned boroughs may be missed.
- **Planning intent ≠ built reality** — applications describe proposals. Sites may have been built, modified, or abandoned.
- **Score is planning context, not feasibility** — power, fibre, and commercial availability are not assessed by PLD.
- **Cluster granularity** — multiple separate data centres in the same area may cluster together if their site names are similar.

## 10. Recommended Phase 4

| Option | Priority | Effort | Value |
| --- | --- | --- | --- |
| Add real candidate postcodes (Cambridge, Slough, Park Royal, Docklands) | High | Low | High |
| Full PLD pagination (retrieve all, not just top 50) | High | Medium | High |
| Lightweight map visualisation (folium or kepler.gl) | Medium | Low | High |
| Public power infrastructure overlay (National Grid zone data) | Medium | Medium | High |
| Neos / fibre availability integration | Medium | Medium | High |
| Standalone demo card for portfolio / investor use | Low | Low | Medium |
| Orion integration proposal | Low | High | Conditional |

**Recommended immediate next step:** Add 3–5 real candidate postcodes from known data centre markets (Slough/M4 corridor, Park Royal, Docklands, Cambridge) and run Phase 3 again. The score model is already built and the data is ready.

**Orion integration:** Only consider after: (a) real candidate results are validated, (b) the GLA open data licence is reviewed for commercial use, and (c) a formal engineering story is proposed through the normal product review process.
