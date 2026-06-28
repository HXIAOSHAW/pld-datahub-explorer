# PLD Datahub Explorer — Frontend Visualisation Demo

Local visualisation demo for the Planning London Datahub AI infrastructure site intelligence project.

## Purpose

This frontend demonstrates:
- What planning data has been collected and validated
- What analysis has been completed (clustering, proximity scoring, candidate intelligence)
- What functionality is already possible using public PLD data
- How this could support Orion-style AI infrastructure site selection in the future

## Requirements

- Node.js 18+
- Processed CSV outputs from Phases 1–4 (see main project README)

## Quick start

```bash
# From project root — generate JSON data files
make frontend-data

# Validate sanitised data for leakage
make validate-frontend-data

# Start development server
make frontend-dev
```

Or manually:

```bash
python scripts/19_prepare_frontend_data.py
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 in your browser.

## Build for static serving

```bash
make frontend-build
make frontend-preview
```

## Data modes

| Mode       | Description                                         |
|------------|-----------------------------------------------------|
| Sanitised  | Default. Anonymised candidates, no exact coords or postcodes. |
| Internal   | Available locally only if internal CSVs are present. Shows real candidate names. **Do not share externally.** |

The mode toggle appears in the UI banner only when internal data files exist.

## Data files

All data is loaded from `public/data/`.

```
public/data/
  sanitised/           ← safe to share / commit
    dashboard_summary.json
    clusters.json
    candidate_scores.json
    candidate_proximity.json
    borough_summary.json
    top_records.json
  internal/            ← gitignored, local only
    candidate_scores_internal.json
    candidate_proximity_internal.json
```

## Data leakage rules

Sanitised outputs must NOT contain:
- `ORION_` prefixes
- `EdgeNebula` company name
- `internal_candidate_id`
- `confidential_notes`
- Exact UK postcodes
- `source`, `customer`, `client` fields

Run `make validate-frontend-data` to check before any external sharing.

## Technology

- Vite + React 18
- Leaflet / react-leaflet (OpenStreetMap, no API key required)
- Recharts (bar charts)
- lucide-react (icons, optional)
- No backend, no API keys, no external data calls at runtime

## Sections

1. **KPI Cards** — headline statistics
2. **Data Pipeline** — phase-by-phase status
3. **Planning Map** — interactive Leaflet map with cluster filters
4. **Candidate Site Intelligence** — anonymised candidate cards with scores
5. **Score Breakdown** — component-level bar charts per candidate
6. **Borough Summary** — stacked bar chart by London borough
7. **Cluster Explorer** — searchable / filterable table of all clusters
8. **Current Capabilities** — what is already working
9. **Limitations** — important caveats about PLD data
