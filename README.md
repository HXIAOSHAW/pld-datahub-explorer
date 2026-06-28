# Planning London Datahub Explorer

## Overview

This project explores the [Planning London Datahub (PLD)](https://planningdata.london.gov.uk/) API to assess whether public planning application data can provide useful signals for AI infrastructure site selection, planning risk assessment, and development pipeline analysis.

This is a personal research and product exploration project. It is Orion-adjacent in thinking but is not part of any company codebase.

## Background

Following the NLA AI in the Built Environment event (May 2026), Simon Long recommended exploring the Planning London Datahub API as a source of publicly available planning data. This project systematically probes the API, extracts relevant records, and assesses potential future use cases.

## Objectives

1. Test API connectivity and understand available indices.
2. Inspect available fields in the `applications` index.
3. Pull a sample of planning application records.
4. Search for data centre and supporting infrastructure planning signals.
5. Run borough-level keyword scans across relevant London boroughs.
6. Map fields to potential AI infrastructure and Orion-adjacent use cases.
7. Generate a markdown exploration report.

## Configuration-First Workflow

All API settings are centralised — no script hardcodes the base URL or auth header.

| File | Purpose |
|------|---------|
| `config/pld_api_connection.yaml` | API base URL, headers, indices, field conventions |
| `config/pld_query_templates.json` | Reusable Elasticsearch query templates |
| `config/keywords.yaml` | Keyword groups with relevance weights |
| `config/boroughs.yaml` | Borough list for scanning |
| `src/config.py` | Loads YAML; `.env` values override YAML |
| `src/pld_client.py` | Reusable API client (retry, logging, sleep) |

## Setup

```bash
# From this directory
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Copy environment file (defaults are pre-filled for the public API)
cp .env.example .env
```

## How to Run the Pipeline

### Quick start (recommended)

```bash
python scripts/00_validate_config.py   # Check everything is in place first
python run_pipeline.py                 # Run all steps in order
```

### Using make

```bash
make setup           # Create .venv and install requirements
make validate-config # Validate config files and output dirs
make run-all         # Full pipeline (validate → report)
```

### Step by step

```bash
python scripts/00_validate_config.py          # Validate config
python scripts/01_probe_api.py                # Probe all indices
python scripts/02_sample_applications.py      # Sample 20 applications
python scripts/03_search_datacentre_signals.py  # DC + infra keyword search
python scripts/04_borough_keyword_scan.py     # Borough-level scan
python scripts/05_analyse_results.py          # Generate analysis tables
python scripts/06_export_report.py            # Generate final report
```

## Output Files

| File | Description |
|------|-------------|
| `data/processed/index_field_summary.csv` | Fields found in each index |
| `data/processed/applications_sample_flat.csv` | 20 sample planning application records |
| `data/processed/datacentre_keyword_results.csv` | DC + infra keyword results with relevance scores |
| `data/processed/borough_keyword_scan.csv` | Per-record borough scan results |
| `data/processed/borough_signal_counts.csv` | Signal count summary by borough |
| `data/processed/top_relevant_records.csv` | Highest-scoring records for manual review |
| `data/processed/keyword_group_summary.csv` | Results breakdown by keyword group |
| `data/processed/borough_summary.csv` | Borough summary with dominant signal type |
| `data/processed/orion_candidate_fields.csv` | Fields mapped to potential future use cases |
| `reports/PLD_API_Exploration_Report.md` | Full exploration report |
| `logs/pld_api_explorer.log` | API call log |

## Interpreting Results

- **relevance_score** and **relevance_label** are keyword-based signals for manual review prioritisation, not feasibility assessments.
- `High` (score ≥ 5) = direct data centre terminology in description or site name.
- `Medium` (3–4) = supporting infrastructure (substation, generator, cooling, telecoms).
- `Low` (1–2) = industrial/utility context.
- Borough total_matches counts include all keyword matches, not just DC-specific ones — use `high_relevance_count` for DC focus.

## API Reference

| Property | Value |
|----------|-------|
| Base URL | `https://planningdata.london.gov.uk/api-guest/` |
| Authentication | None required |
| Required Header | `X-API-AllowRequest: be2rmRnt&` |
| API Style | Elasticsearch v7.9 |

### Available Indices

- `applications`
- `existing_proposed_floorspace_details`
- `non-permanent_dwellings_details`
- `residential_units`
- `other_resi_accommodation_unit_details`
- `open_spaces_details`
- `protected_spaces_details`

## API Documentation and Machine-Readable Configuration

The official API documentation and reusable configuration files are stored in `docs/` and `config/`.

| File | Description |
|------|-------------|
| `docs/source/planninglondondatahub_api_connection_technical_documentation_v1.pdf` | Original API connection technical documentation (v1) from the GLA |
| `docs/API_QUICKSTART.md` | Human-readable quickstart with cURL examples and field conventions |
| `config/pld_api_connection.yaml` | Machine-readable API connection details, indices, endpoints, and field conventions |
| `config/pld_query_templates.json` | Reusable Elasticsearch query templates for common search patterns |

### Usage in scripts

- `src/config.py` loads YAML first; `.env` values override individual settings.
- `src/pld_client.py` uses shared config — no hardcoded URLs or headers anywhere.
- Query templates in `config/pld_query_templates.json` can be loaded via `src.config.get_query_template(name)`.
- Future scripts should import from `src.config` and `src.pld_client`, not hardcode API details.

## Boundaries

- This project uses only public data from the Planning London Datahub.
- No confidential company data is used or stored here.
- This project is not integrated into any company system.
- Integration decisions should follow a separate review process.

## Frontend Visualisation Demo

A local interactive frontend demo is available to visualise the planning intelligence outputs.

### Purpose

The frontend demonstrates:
- What planning data has been collected and validated (819 records, 614 clusters)
- What analysis has been completed (clustering, proximity scoring, candidate intelligence)
- What functionality is already possible using public PLD data
- How this could support Orion-style AI infrastructure site selection in the future

### How to run

```bash
# Step 1: Generate frontend JSON data from processed CSVs
make frontend-data

# Step 2: Validate sanitised data for leakage (recommended before any sharing)
make validate-frontend-data

# Step 3: Start the local dev server (opens at http://localhost:5173)
make frontend-dev
```

### Sanitised vs internal mode

| Mode       | Description                                                     | Share externally? |
|------------|-----------------------------------------------------------------|-------------------|
| Sanitised  | Default. Anonymised candidates, no exact coords or postcodes.   | Yes               |
| Internal   | Local only, only available if internal CSVs are present.        | **No**            |

Internal mode is only accessible locally when `data/processed/*_internal.csv` files are present.
The mode toggle appears in the UI banner automatically.

### Data leakage rules

Sanitised frontend data must NOT contain:
- `ORION_` prefixes or internal identifiers
- `EdgeNebula` company name
- `internal_candidate_id` or `confidential_notes` fields
- Exact UK postcodes
- `source`, `customer`, `client` or `supplier` fields from private inputs

Run `make validate-frontend-data` to verify before any external sharing.

### Frontend data outputs

```
frontend/public/data/
  sanitised/             ← safe to share / commit
    dashboard_summary.json
    clusters.json
    candidate_scores.json
    candidate_proximity.json
    borough_summary.json
    top_records.json
  internal/              ← gitignored, local only
    candidate_scores_internal.json
    candidate_proximity_internal.json
```

### Frontend sections

1. KPI cards — headline counts (records, clusters, candidates)
2. Data pipeline — phase-by-phase status with outputs and limitations
3. Interactive map — Leaflet / OpenStreetMap with cluster filters and candidate markers
4. Candidate site intelligence — anonymised cards with scores and nearby clusters
5. Score breakdown — component-level bar charts per candidate
6. Borough summary — stacked bar chart by London borough
7. Cluster explorer — searchable and filterable table of all 614 clusters
8. Capabilities — what is already working, what should be added next
9. Limitations — important caveats about PLD data

See `frontend/README.md` and `reports/frontend_demo/FRONTEND_DEMO_README.md` for full detail.

---

## Status

Pipeline complete through Phase 4. Frontend demo added in Phase 5.
See `reports/PLD_API_Exploration_Report.md` for full findings.

Key result: **819 validated planning signal records** found across London boroughs, grouped into
**614 site clusters**. Three anonymised candidate sites scored. Hillingdon leads on confirmed
data centre planning activity (Bulls Bridge Industrial Estate).

Frontend demo available at `frontend/` — run `make frontend-dev` to start.
