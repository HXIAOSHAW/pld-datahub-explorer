# Frontend Visualisation Demo — README

**Project:** PLD Datahub Explorer — Orion-adjacent AI Infrastructure Site Selection  
**Frontend path:** `frontend/`  
**Status:** Local demo, sanitised mode by default  
**Last updated:** May 2026

---

## What the frontend shows

This is a standalone local dashboard that visualises the outputs of the Planning London
Datahub (PLD) data pipeline, built across Phases 1–4. It is designed to demonstrate current
capabilities clearly to a technical or internal audience, without exposing confidential data.

The dashboard has nine sections:

| Section | What it shows |
|---------|---------------|
| **KPI Cards** | Headline statistics: 819 validated records, 614 clusters, 3 candidate sites scored |
| **Data Pipeline** | Phase-by-phase status from PLD API → Orion integration (future) |
| **Planning Map** | Interactive Leaflet map of London PLD planning clusters, filterable by category and confidence |
| **Candidate Site Intelligence** | Anonymised candidate cards with planning intelligence scores, nearby cluster distances and interpretation |
| **Score Breakdown** | Component-level horizontal bar charts explaining score composition per candidate |
| **Borough Summary** | Stacked bar chart of planning record distribution across 28 London boroughs |
| **Cluster Explorer** | Searchable and filterable table of all 614 PLD planning clusters |
| **Capabilities** | What is already working and what should be built next |
| **Limitations** | Important caveats about PLD data and what it cannot tell us |

---

## What data powers each section

| Section | Source file |
|---------|-------------|
| KPI Cards | `public/data/sanitised/dashboard_summary.json` |
| Data Pipeline | Hardcoded pipeline metadata (no dynamic data) |
| Planning Map (clusters) | `public/data/sanitised/clusters.json` |
| Planning Map (candidates) | `public/data/sanitised/candidate_scores.json` + `candidate_proximity.json` |
| Candidate Cards | `public/data/sanitised/candidate_scores.json` + `candidate_proximity.json` |
| Score Breakdown | `public/data/sanitised/candidate_scores.json` |
| Borough Summary | `public/data/sanitised/borough_summary.json` |
| Cluster Table | `public/data/sanitised/clusters.json` |
| Capabilities / Limitations | Hardcoded content (no dynamic data) |

In internal mode, candidate data is loaded from `public/data/internal/` instead.

---

## How to generate the data and run

```bash
# From project root
make frontend-data           # generates all JSON from processed CSVs
make validate-frontend-data  # checks for leakage
make frontend-dev            # starts dev server at http://localhost:5173
```

For a static build:

```bash
make frontend-build
make frontend-preview
```

---

## How it demonstrates current capabilities

1. **Data collection is real.** The 819 validated records and 614 clusters come from actual
   PLD API queries run in Phases 1–2, not mock data.

2. **Scoring is real.** The v2 planning intelligence scores for 3 anonymised candidates were
   computed using real proximity calculations against PLD cluster coordinates.

3. **The map is live.** All ~472 coordinate-ready clusters are rendered on OpenStreetMap.
   Cluster popups show real planning record counts and decision dates.

4. **Sanitised by default.** No confidential candidate information is exposed. The anonymised
   candidate IDs (A, B, C) correspond to real scored candidates with coordinates suppressed.

5. **Internal mode is a toggle.** If internal CSVs exist locally, a mode toggle appears that
   switches to fuller candidate data. This demonstrates how the same UI can serve both
   portfolio review and internal due diligence.

---

## What is currently missing

| Gap | Why it matters |
|-----|----------------|
| Power / grid capacity data | No indication of available electrical capacity at cluster sites |
| Fibre / connectivity data | No telecoms infrastructure availability data |
| Land / property availability | No development pipeline or land registry integration |
| Full PLD pagination | Current dataset covers explored boroughs — not exhaustive |
| National planning data | Coverage is London-focused; wider UK would require separate pipeline |
| Real Orion candidate sites | Demo uses anonymised candidates; real integration requires governance review |

---

## How this could become an Orion-style planning intelligence UI

The current demo already shows the core architecture:

1. **Data ingestion layer** — PLD API → validated CSV records (done)
2. **Feature engineering layer** — keyword classification, geo-clustering (done)
3. **Scoring layer** — proximity and density scoring model (done)
4. **Presentation layer** — this frontend (done)

To evolve this into a production-ready Orion site selection tool:

- Replace anonymised candidates with real Orion candidate sites (after evidence + governance review)
- Add power capacity overlay from National Grid / SSEN data
- Add fibre availability from Neos or Ofcom openreach layers
- Add land use / planning constraint layers
- Extend PLD query coverage to all London boroughs and national LPAs
- Build a PDF export ("one-pager" intelligence card per site)
- Add a data freshness check so the dashboard shows when data was last refreshed
- Consider a lightweight backend if real-time PLD queries are needed

None of these extensions require changes to this frontend architecture —
they add data sources and scoring inputs while the dashboard structure remains the same.

---

## Data leakage rules

This frontend is designed to be shareable as a portfolio piece or internal demo:

- `frontend/public/data/sanitised/` — safe to share, committed to repo
- `frontend/public/data/internal/` — gitignored, never share externally

Before any external sharing, always run:

```bash
make validate-frontend-data
```

The validator checks for: `ORION_` prefixes, `EdgeNebula` company name, internal IDs,
confidential notes, exact postcodes, and other sensitive field names.

---

## No Orion production systems involved

This project is:
- A standalone research prototype
- Uses only public PLD data
- Not connected to any Orion production system
- Not deployed externally

All candidate data shown is either anonymised (sanitised mode) or local-only (internal mode).
