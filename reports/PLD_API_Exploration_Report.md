# Planning London Datahub API Exploration Report

**Generated:** 2026-05-27  
**Project:** pld_datahub_explorer  
**Classification:** Personal research / Orion-adjacent  
**Status:** Exploratory — not production work

## 1. Executive Summary

The Planning London Datahub (PLD) API was tested across **7 indices**, of which **6** were reachable. The `applications` index contains 10,000+ records (API window cap).

A keyword search for data centre and infrastructure planning signals returned **147 unique records**, of which **50** scored High relevance (direct data centre terminology). Borough-level scanning identified **Ealing** as the borough with the highest total signal count.

**Key finding:** PLD provides a publicly accessible, programmatically explorable planning layer that can usefully complement AI infrastructure site selection by providing planning activity context, development pipeline signals, and infrastructure-adjacent planning applications. It is **not** a dedicated data centre database and does not directly provide power, fibre, or commercial property data.

## 2. Research Context

This project explores the Planning London Datahub API following the NLA AI in the Built Environment event (May 2026), where Simon Long recommended it as a publicly available planning data source worth investigating for AI infrastructure site selection.

The goal is to assess whether PLD can provide:
- Planning activity context around candidate AI infrastructure sites
- Development pipeline signals (what is being approved nearby)
- Infrastructure investment signals (substations, generators, energy centres)
- Borough-level planning appetite for large-scale industrial/technical development

This is exploratory personal research. No company data is used. Integration decisions should follow a separate, deliberate review process.

## 3. API Documentation and Reproducibility

All API connection details are centralised to avoid hardcoding across scripts.

| Asset | Path |
| --- | --- |
| Official PDF | `docs/source/planninglondondatahub_api_connection_technical_documentation_v1.pdf` |
| Machine-readable config | `config/pld_api_connection.yaml` |
| Query templates | `config/pld_query_templates.json` |
| Human-readable quickstart | `docs/API_QUICKSTART.md` |

Scripts read API settings via `src/config.py`, which loads YAML first and allows `.env` overrides. The `PLDClient` in `src/pld_client.py` uses shared config and does not hardcode credentials. This structure supports reproducible exploration and straightforward migration to a VM if needed.

## 4. API Connectivity Status

| index | reachable | hit_count_sample | error_message |
| --- | --- | --- | --- |
| applications | True | 10000.0 |  |
| existing_proposed_floorspace_details | True | 10000.0 |  |
| non-permanent_dwellings_details | False |  | no response or HTTP error |
| residential_units | True | 10000.0 |  |
| other_resi_accommodation_unit_details | True | 10000.0 |  |
| open_spaces_details | True | 7041.0 |  |
| protected_spaces_details | True | 2521.0 |  |

## 5. Available Indices Tested

| index | reachable | hit_count_sample | fields_found |
| --- | --- | --- | --- |
| applications | True | 10000.0 | decision_conditions, actual_commencement_date, decision_target_date, lpa_name, centroid_northing, last_updated, developm… |
| existing_proposed_floorspace_details | True | 10000.0 | existing_proposed_floorspace_details, application_details |
| non-permanent_dwellings_details | False |  |  |
| residential_units | True | 10000.0 | residential_unit, application_details |
| other_resi_accommodation_unit_details | True | 10000.0 | application_details, other_resi_accommodation_unit_details |
| open_spaces_details | True | 7041.0 | application_details, open_spaces_details |
| protected_spaces_details | True | 2521.0 | application_details, protected_spaces_details |

## 6. Key Fields Found in Applications

The `applications` index exposes **62 columns** after flattening (from 52 raw fields in `_source`).

### Confirmed useful fields

| Field | Description | Site Selection Use |
| --- | --- | --- |
| `description` | Free-text project description | Primary keyword / NLP signal |
| `lpa_name` / `borough` | Planning authority / borough | Geographic filtering |
| `application_type` / `application_type_full` | Application category | Filter type of approval |
| `decision` / `status` | Outcome and current state | Planning risk signal |
| `site_name` / `street_name` / `postcode` | Site identification | Geocoding / proximity |
| `valid_date` / `decision_date` | Application timeline | Pipeline timing |
| `centroid_lat` / `centroid_lon` | WGS84 centroid | Spatial joins |
| `wgs84_polygon` | Site boundary polygon | Spatial analysis |
| `total_gia_gained` (in `application_details`) | GIA gained | Floorspace growth signal |
| `url_planning_app` | Link to LPA record | Source verification |


## 7. Data Centre and Infrastructure Keyword Findings

Total unique records: **147**  
High relevance: **50** | Medium: **49** | Low: **24**


**By keyword group:**


| group | total_matches | high_relevance_count | medium_relevance_count | low_relevance_count |
| --- | --- | --- | --- | --- |
| direct_data_centre | 50 | 48 | 0 | 0 |
| industrial_utility_context | 47 | 0 | 3 | 24 |
| supporting_infrastructure | 50 | 2 | 46 | 0 |


**Sample high-relevance records:**


| lpa_name | lpa_app_no | site_name | description | decision | relevance_label |
| --- | --- | --- | --- | --- | --- |
| Islington | P071546 | London Metropolitan University | Refurbishment of office & installation of server room including platform lift & enclosure | Approved | High |
| Westminster | 24/03592/LBC | London District Horse Guards | Installation of a proposed 28 new cameras, replacing existing cameras; installation of new fibre link from the KLG Guard… |  | High |
| Camden | 2024/1958/L | 55-59 Gordon Square  | Excavation of trench within basement level to enable to enable installation of new internal drain run, located between s… |  | High |
| Camden | 2024/1710/P | Institute Of Education  | Excavation of trench within basement level to enable to enable installation of new internal drain run, located between s… | Approved | High |
| Lambeth | 25/01380/LB | County Hall Riverside Building | The upgrading of existing doors within the Shrek's Adventure attraction to ensure their fire resistance, with minor inte… | Approved | High |
| Kensington & Chelsea | PP/21/07862 | 42-52 Earl's Court Road, LONDON, W8 6FT | Erection of roof structure on the flat roof above 44-46 Earl's Court Road to protect HVAC equipment and server room whil… | Refused | High |
| Ealing | PP/2013/5206 | 85 | Use of existing office space (use class B1) as Banking facility consisting of office space, meetings rooms, server room,… | Approved | High |
| Havering | Z0002.23 | Data Centre | Scoping Request under Regulations 6 and 15 (as amended by Regulation 32) of the Town and Country Planning (Environmental… | Withdrawn | High |
| Havering | Z0003.23 | Data Centre | Screening Request under Regulations 6 and 15 (as amended by Regulation 32) of the Town and Country Planning (Environment… | Opinion Issued | High |
| Ealing | 215935FUL | Phase 6 (Copley Castle Bar) | Change of use of retail space (use class E) to Sui Generis (Office) use for a combination of LB Ealing Council Services … | Approved | High |

## 8. Borough-Level Signal Summary

| borough | total_matches | high_relevance_count | medium_relevance_count | low_relevance_count | direct_data_centre_count | supporting_infrastructure_count | industrial_utility_context_count |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ealing | 5894 | 25 | 9 | 16 | 25 | 25 | 23 |
| Hounslow | 5891 | 8 | 29 | 10 | 8 | 36 | 19 |
| Southwark | 4748 | 0 | 32 | 6 | 0 | 32 | 9 |
| Islington | 4740 | 4 | 26 | 4 | 4 | 27 | 6 |
| Camden | 3190 | 3 | 31 | 11 | 3 | 32 | 14 |
| Hillingdon | 2377 | 32 | 8 | 9 | 32 | 34 | 27 |
| Brent | 1640 | 15 | 10 | 22 | 15 | 19 | 27 |
| Tower Hamlets | 1581 | 21 | 21 | 8 | 21 | 32 | 18 |
| City of London | 1564 | 0 | 27 | 0 | 0 | 27 | 0 |
| Enfield | 1280 | 3 | 17 | 26 | 3 | 19 | 36 |
| Newham | 973 | 6 | 36 | 8 | 6 | 38 | 15 |
| Barking and Dagenham | 852 | 1 | 12 | 37 | 1 | 13 | 42 |
| Greenwich | 802 | 2 | 34 | 14 | 2 | 34 | 28 |

## 9. Top Relevant Records for Manual Review

| lpa_name | lpa_app_no | site_name | description | decision | relevance_score | relevance_label |
| --- | --- | --- | --- | --- | --- | --- |
| Hillingdon | 75111/APP/2023/3053 | Land at Bulls Bridge Industrial Estate | Details pursuant to the partial discharge of Condition 12 (External Lighting - UP1 Only) as attached to planning permiss… | Approved | 9 | High |
| Hillingdon | 75111/APP/2022/2565 | Land at Bulls Bridge Industrial Estate | Details pursuant to the partial discharge of Condition 8 part (a) (Materials) with respect to the Data Centre as attache… | Approved | 9 | High |
| Hillingdon | 75111/APP/2023/3272 | Land at Bulls Bridge Industrial Estate | Details pursuant to the partial discharge of Condition 9 (Landscape Scheme) in relation to Data Centre Block UP1 only (a… | Approved | 9 | High |
| Havering | Z0001.24 | East Havering Data Centre Campus | Request for an EIA Scoping opinion regarding a new data centre (East Havering Data Centre Campus) plus associated extern… |  | 9 | High |
| Havering | Z0002.23 | Data Centre | Scoping Request under Regulations 6 and 15 (as amended by Regulation 32) of the Town and Country Planning (Environmental… | Withdrawn | 9 | High |
| Havering | Z0003.23 | Data Centre | Screening Request under Regulations 6 and 15 (as amended by Regulation 32) of the Town and Country Planning (Environment… | Opinion Issued | 9 | High |
| Tower Hamlets | PA/13/00803 | Archway House, 1 and 47 | Change of use from business (Use Class B1) to data centre (Use Class B8) extensions to and refurbishment of Archway Hous… | Approved | 8 | High |
| Ealing | 215145CND | Barclays Data Centre | Details of the landscape management plan pursuant to condition 4 and planting maintenance pursuant to condition 5 of pla… | Approved | 8 | High |
| Westminster | 24/03592/LBC | London District Horse Guards | Installation of a proposed 28 new cameras, replacing existing cameras; installation of new fibre link from the KLG Guard… |  | 8 | High |
| Hillingdon | 38421/APP/2025/1019 | LAND AT TUDOR WORKS | Details pursuant to the partial discharge of Conditions 25 (Standby Generator Testing), 33 (Back-Up Generator Fuel), 34 … | Approved | 8 | High |
| Hillingdon | 38421/APP/2025/920 | LAND AT TUDOR WORKS | Details pursuant to the partial discharge of Conditions 23 (Noise Control of Chiller Plant) and 24 (Noise Control of Sta… | Approved | 8 | High |
| Tower Hamlets | PA/16/01026 | 1 | Demolition of existing data centre buildings and the erection of a single 3 storey data centre building landscaping, roo… | Approved | 8 | High |
| Ealing | 200698CND | Barclays Data Centre  | Details of external sound level emitted from plant / machinery / equipment and mitigation measures pursuant to condition… | Refused | 8 | High |
| Ealing | 213790FUL | Barclays Data Centre | Removal of existing Leyland cypress trees to rear boundary, replanting of new trees/landscaping; works to existing gantr… |  | 8 | High |
| Havering | P1137.11 | Former Hubbinet Industrial Estate | New data storage development consisting of new data storage warehouse and new emergency energy centre building. | Approved | 6 | High |

## 10. Potential AI Infrastructure and Orion-Adjacent Use Cases

| Use Case | How PLD Supports It |
| --- | --- |
| **Planning activity context** | Identify approved/pending DC, industrial, utility applications near candidate sites |
| **Development pipeline signal** | Track what is being planned and approved — demand proxy |
| **Planning risk assessment** | Check refusal history and competing applications in the same LPA |
| **Non-residential floorspace growth** | `total_gia_gained` as commercial demand signal |
| **Infrastructure adjacency** | Substation, generator, cooling approvals as infrastructure investment signal |
| **Borough-level prioritisation** | Signal density by borough to triage candidate geographies |
| **Spatial proximity analysis** | Use `centroid_lat/lon` and `wgs84_polygon` for radius queries |
| **Future data fusion** | Combine with National Grid capacity data, fibre maps, commercial property feeds |

## 11. Limitations and Data Quality Issues

- **Not a data centre database.** PLD is a general planning register. DC records depend on applicants correctly describing their projects in the free-text `description` field.
- **Keyword search may miss indirect descriptions.** Projects may describe cooling, power, or server infrastructure without using those exact terms.
- **Field completeness varies by borough.** Some LPAs populate fewer fields.
- **Data requires cleaning and validation.** Address, postcode, and geometry need normalisation.
- **No power capacity data.** PLD does not provide grid connection status, available MW, or substation capacity.
- **No fibre or dark fibre data.** Telecoms planning applications are a weak proxy.
- **No commercial property availability.** PLD describes planning status, not market availability.
- **London-only.** National planning coverage requires separate sources (DLUHC, LPAs, Planning Portal).
- **10,000 record API window.** Full extraction requires scroll API or `from`+`size` pagination.
- **Borough name matching may be imperfect.** LPA name formats vary across the dataset.
- **Exploratory scoring is not feasibility analysis.** The `relevance_score` is a keyword signal for manual review prioritisation, not a site selection score.

## 12. Recommended Next Steps

1. **Validate high-relevance records** — manually review top-scored records to assess data quality.
2. **NLP expansion** — apply simple NER or regex to `description` to capture indirect infrastructure signals.
3. **Geocoding** — convert `postcode` / `centroid_lat/lon` for spatial analysis and proximity scoring.
4. **Expand borough coverage** — extend scan to all 33 London boroughs.
5. **Temporal analysis** — use `valid_date` / `decision_date` to track infrastructure investment trends.
6. **Cross-layer fusion** — combine PLD with National Grid capacity data and commercial property feeds.
7. **Pagination** — implement `from`+`size` loop to extract full result sets beyond the 10,000 window.
8. **Licence review** — confirm GLA open data licence terms for any commercial or product use.

## 13. Decision: Keep Local, Move to VM, or Consider Future Orion Integration

| Option | Assessment |
| --- | --- |
| **Keep local** | Appropriate now. Findings are exploratory and data volumes are small. |
| **Move to VM** | Appropriate if regular large-scale extractions are needed (full London pagination). |
| **Consider Orion integration** | Only after: (a) signal quality is validated, (b) GLA licence reviewed, (c) field model is formalised, (d) engineering story proposed and reviewed. |

**Current recommendation:** Remain as local personal research. The keyword signal quality is promising (confirmed real data centre records in Ealing and Havering). The next evidence step is geocoded proximity scoring against candidate sites. If that produces actionable results, propose PLD as a future Orion planning data layer — but as a deliberate, reviewed addition, not an automatic migration.
