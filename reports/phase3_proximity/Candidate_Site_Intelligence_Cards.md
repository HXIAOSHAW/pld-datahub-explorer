# Candidate Site Intelligence Cards

**Generated:** 2026-05-27  
**Project:** pld_datahub_explorer — Phase 3 Proximity Scoring  
**Classification:** Personal research / Orion-adjacent  

## Purpose

Each card summarises the planning intelligence context for a candidate AI infrastructure site, derived from Planning London Datahub records within configurable distance bands.

**These cards are planning context intelligence, not site feasibility assessments.** PLD planning records indicate where data centre and infrastructure development has been approved or proposed — they do not assess power availability, commercial viability, or operational suitability.

## Score Interpretation Guide

| Score Range | Label | Interpretation |
| --- | --- | --- |
| 75–100 | Very strong | Multiple confirmed DC clusters and infrastructure signals within 3–5 km |
| 50–74  | Strong      | Confirmed DC cluster within 5 km with supporting infrastructure signals |
| 25–49  | Moderate    | DC cluster within 10 km or good infrastructure signals without direct DC evidence |
| 1–24   | Weak        | Distant DC signals or infrastructure-only signals |
| 0      | None        | No relevant planning signals within 10 km |

**Score components:**
- +30 if confirmed DC cluster within 3 km
- +20 if confirmed DC cluster within 5 km (exclusive)
- +10 if confirmed DC cluster within 10 km (exclusive)
- +15 if supporting power/cooling records within 3 km
- +10 if telecoms/fibre records within 3 km
- +10 if active/recent clusters (2023+) within 5 km
- +5 if industrial/utility records within 3 km

---

## Candidate Site Cards

---

## 1. Hillingdon West London corridor

**Candidate ID:** TEST_001  
**Coordinates:** 51.50000, -0.42000  
**Context:** Test coordinate near West London data centre corridor (Bulls Bridge / Hayes area)

### Planning Intelligence Score

| | |
| --- | --- |
| **Score** | 70 / 100 |
| **Label** | Strong planning intelligence signal |
| **Visual** | `██████████████░░░░░░` 70/100 |

**Score breakdown:**  
+30 confirmed DC cluster within 3km (10); +15 power/cooling within 3km (14); +10 telecoms/fibre within 3km (2); +10 active clusters within 5km (8); +5 industrial/utility within 3km (1)

### Nearest Confirmed Data Centre Cluster

**Union Park UP4** — 0.6 km

### Signal Summary (from PLD planning records)

| Signal Type | Count within 3 km | Count within 5 km |
| --- | --- | --- |
| Confirmed data centre clusters | 10 | 11 |
| Supporting power / cooling records | 14 | — |
| Telecoms / fibre records | 2 | — |
| Active / recent clusters (2023+) | — | 8 |
| All planning signal records | 49 | 58 |

### Nearby Planning Clusters (within 10 km)

| Cluster | Borough | Distance | DC Records | Active | Confidence |
| --- | --- | --- | --- | --- | --- |
| Union Park UP4 | Hillingdon | 0.6 km | 1 | Yes | High |
| LAND NORTH OF NORTH HYDE ELECTRICITY SUBSTATION | Hillingdon | 0.6 km | 0 | No | Low |
| UNIT 4, SILVERDALE INDUSTRIAL ESTATE | Hillingdon | 0.6 km | 1 | Yes | High |
| Land at Bulls Bridge Industrial Estate | Hillingdon | 0.7 km | 14 | Yes | High |
| Western International Market | Hounslow | 0.9 km | 1 | No | High |
| Existing Multi-Storey Car Park | Hillingdon | 1.0 km | 0 | No | Low |
| Beaver Industrial Park | Ealing | 1.5 km | 0 | No | Low |
| UNIT D Prologis Park | Hillingdon | 1.8 km | 3 | Yes | High |

### Interpretation

The site sits within **3 km** of 10 confirmed data centre planning cluster(s). This is within the range where shared power infrastructure, cooling plant, and fibre connectivity are commonly co-located in practice. The nearest confirmed DC cluster is under 1 km away — this candidate is effectively co-located with an established data centre site.

### What PLD Does NOT Tell Us

- ❌ Available power capacity (MW) or grid connection feasibility
- ❌ Dark fibre or carrier-grade connectivity routes
- ❌ Commercial land or building availability
- ❌ Site-level planning constraints (flood risk, heritage, air quality)
- ❌ Whether existing data centres are at capacity or accepting co-location
- ❌ Operational feasibility for any specific AI infrastructure configuration

### Recommended Next Validation Steps

1. Verify the planning applications for nearby confirmed DC clusters on the LPA portal.
2. Check National Grid zone and available capacity for this grid square.
3. Review local planning policy for industrial and technical land uses.
4. If commercial site selection is relevant: consult a property agent for market availability.
5. For Orion-adjacent use: record this candidate's planning context score for comparative ranking.

---


---

## 2. East London Docklands corridor

**Candidate ID:** TEST_002  
**Coordinates:** 51.51500, 0.05000  
**Context:** Test coordinate for East London / Docklands industrial corridor

### Planning Intelligence Score

| | |
| --- | --- |
| **Score** | 70 / 100 |
| **Label** | Strong planning intelligence signal |
| **Visual** | `██████████████░░░░░░` 70/100 |

**Score breakdown:**  
+30 confirmed DC cluster within 3km (3); +15 power/cooling within 3km (9); +10 telecoms/fibre within 3km (22); +10 active clusters within 5km (13); +5 industrial/utility within 3km (10)

### Nearest Confirmed Data Centre Cluster

**Land At Former Paint Factory And Central Thameside West** — 2.5 km

### Signal Summary (from PLD planning records)

| Signal Type | Count within 3 km | Count within 5 km |
| --- | --- | --- |
| Confirmed data centre clusters | 3 | 17 |
| Supporting power / cooling records | 9 | — |
| Telecoms / fibre records | 22 | — |
| Active / recent clusters (2023+) | — | 13 |
| All planning signal records | 44 | 131 |

### Nearby Planning Clusters (within 10 km)

| Cluster | Borough | Distance | DC Records | Active | Confidence |
| --- | --- | --- | --- | --- | --- |
| Telecommunications Corner Of Tollgate Road And | Newham | 0.2 km | 0 | No | Low |
| Temporary Energy Centre | Newham | 0.8 km | 0 | Yes | Medium |
| Newham Dockside | Newham | 0.8 km | 0 | No | Low |
| Telecoms Cabinet Outside 223 | Newham | 1.2 km | 0 | No | Low |
| Manor Farm Court, Telecommunications | Newham | 1.3 km | 0 | No | Low |
| BRITVIC SOFT DRINKS LTD | Newham | 1.5 km | 0 | No | Low |
| Telecommunications LBN 003500 | Newham | 1.7 km | 0 | Yes | Low |
| Standard Industrial Estate | Newham | 1.7 km | 0 | No | Low |

### Interpretation

The site sits within **3 km** of 3 confirmed data centre planning cluster(s). This is within the range where shared power infrastructure, cooling plant, and fibre connectivity are commonly co-located in practice.

### What PLD Does NOT Tell Us

- ❌ Available power capacity (MW) or grid connection feasibility
- ❌ Dark fibre or carrier-grade connectivity routes
- ❌ Commercial land or building availability
- ❌ Site-level planning constraints (flood risk, heritage, air quality)
- ❌ Whether existing data centres are at capacity or accepting co-location
- ❌ Operational feasibility for any specific AI infrastructure configuration

### Recommended Next Validation Steps

1. Verify the planning applications for nearby confirmed DC clusters on the LPA portal.
2. Check National Grid zone and available capacity for this grid square.
3. Review local planning policy for industrial and technical land uses.
4. If commercial site selection is relevant: consult a property agent for market availability.
5. For Orion-adjacent use: record this candidate's planning context score for comparative ranking.

---


---

## 3. Central London baseline

**Candidate ID:** TEST_003  
**Coordinates:** 51.51550, -0.09220  
**Context:** Test coordinate for City of London area baseline comparison

### Planning Intelligence Score

| | |
| --- | --- |
| **Score** | 70 / 100 |
| **Label** | Strong planning intelligence signal |
| **Visual** | `██████████████░░░░░░` 70/100 |

**Score breakdown:**  
+30 confirmed DC cluster within 3km (2); +15 power/cooling within 3km (26); +10 telecoms/fibre within 3km (5); +10 active clusters within 5km (5); +5 industrial/utility within 3km (11)

### Nearest Confirmed Data Centre Cluster

**Block D, Trumans Brewery, 91 Brick Lane, London** — 1.5 km

### Signal Summary (from PLD planning records)

| Signal Type | Count within 3 km | Count within 5 km |
| --- | --- | --- |
| Confirmed data centre clusters | 2 | 5 |
| Supporting power / cooling records | 26 | — |
| Telecoms / fibre records | 5 | — |
| Active / recent clusters (2023+) | — | 5 |
| All planning signal records | 105 | 149 |

### Nearby Planning Clusters (within 10 km)

| Cluster | Borough | Distance | DC Records | Active | Confidence |
| --- | --- | --- | --- | --- | --- |
| Woolgate Exchange | City of London | 0.1 km | 0 | Yes | Low |
| City of London | City of London | 0.2 km | 0 | Yes | Low |
| Atlas House | City of London | 0.2 km | 0 | Yes | Low |
| Telephone Exchange, Moor Lane & Retail Unit At 72 | City of London | 0.3 km | 0 | No | Low |
| Token House | City of London | 0.3 km | 0 | Yes | Low |
| Tenter House | City of London | 0.4 km | 0 | Yes | Low |
| Development Site | City of London | 0.5 km | 0 | No | Low |
| London Stock Exchange | City of London | 0.5 km | 0 | Yes | Low |

### Interpretation

The site sits within **3 km** of 2 confirmed data centre planning cluster(s). This is within the range where shared power infrastructure, cooling plant, and fibre connectivity are commonly co-located in practice.

### What PLD Does NOT Tell Us

- ❌ Available power capacity (MW) or grid connection feasibility
- ❌ Dark fibre or carrier-grade connectivity routes
- ❌ Commercial land or building availability
- ❌ Site-level planning constraints (flood risk, heritage, air quality)
- ❌ Whether existing data centres are at capacity or accepting co-location
- ❌ Operational feasibility for any specific AI infrastructure configuration

### Recommended Next Validation Steps

1. Verify the planning applications for nearby confirmed DC clusters on the LPA portal.
2. Check National Grid zone and available capacity for this grid square.
3. Review local planning policy for industrial and technical land uses.
4. If commercial site selection is relevant: consult a property agent for market availability.
5. For Orion-adjacent use: record this candidate's planning context score for comparative ranking.

---

---

## Limitations of This Analysis

- Planning signal counts are based on a **50-record sample per borough** (API query limit).
  The full dataset may contain more relevant records.
- **100 of 693 validated records carry a null sentinel coordinate** `(49.766807, -7.55716)`   and are excluded from proximity calculations.
- The borough scan covers **13 London boroughs only**. Significant DC activity outside   these boroughs (e.g. Harrow, Waltham Forest, Redbridge) may be missed.
- Planning records describe intent at time of submission. Sites may have been built,   modified, or abandoned since the application.
- Cluster grouping is based on normalised site name matching — different name formats   for the same physical site may create separate clusters.

---
_This document is part of the Planning London Datahub personal research project. It is not a product of any company system._