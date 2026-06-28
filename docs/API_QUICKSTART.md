# Planning London Datahub API — Quickstart

## Purpose

The Planning London Datahub (PLD) API provides read-only guest access to London planning application and development pipeline data. It is maintained by the Greater London Authority and exposed as an Elasticsearch v7.9 API.

This quickstart covers the essentials needed to make requests from scripts, Postman, or the command line.

## Source Documentation

The official connection technical documentation is stored at:

```
docs/source/planninglondondatahub_api_connection_technical_documentation_v1.pdf
```

Machine-readable configuration is in:

```
config/pld_api_connection.yaml      # API connection details, indices, field conventions
config/pld_query_templates.json     # Reusable Elasticsearch query templates
```

---

## Base URL

```
https://planningdata.london.gov.uk/api-guest
```

## Authentication

No authentication is required. Set Authorization to **No Auth** if prompted.

## Required Headers

| Header | Value |
|--------|-------|
| `X-API-AllowRequest` | `be2rmRnt&` |
| `Content-Type` | `application/json` (POST requests only) |

---

## Available Indices

| Index | Description | Primary Use |
|-------|-------------|-------------|
| `applications` | All received planning applications including nested data | Yes |
| `existing_proposed_floorspace_details` | Floorspace details per application | Yes |
| `non-permanent_dwellings_details` | Traveller pitches, houseboat moorings | No (403 on guest access) |
| `residential_units` | Individual residential unit details | No |
| `other_resi_accommodation_unit_details` | Hostels, hotels, other accommodation | No |
| `open_spaces_details` | Open space details per application | No |
| `protected_spaces_details` | Protected space details per application | No |

> Full field schema: refer to the official GLA technical schema documentation.

---

## Key Field Conventions

- **Term queries** on text fields require the `.raw` suffix:
  - `lpa_name.raw`, `application_type.raw`
- **Free-text search** on description fields uses `query_string`
- **Field filtering** uses `_source` in the request body to limit returned fields
- **Pagination** uses `from` + `size` (max window: 10,000 records)
- **Document IDs** follow the format `{LPA_NAME}-{reference}` with special characters replaced by underscores

---

## cURL Examples

### 1. Retrieve one record from the applications index (match_all)

```bash
curl --location --request POST 'https://planningdata.london.gov.uk/api-guest/applications/_search' \
--header 'X-API-AllowRequest: be2rmRnt&' \
--header 'Content-Type: application/json' \
--data-raw '{
  "size": 1,
  "query": {
    "match_all": {}
  }
}'
```

---

### 2. Retrieve a specific application by document ID

Document ID format: `{LPA_NAME}-{reference}` — e.g. `Newham-701491`

```bash
curl --location --request GET 'https://planningdata.london.gov.uk/api-guest/applications/_source/Newham-701491' \
--header 'X-API-AllowRequest: be2rmRnt&'
```

---

### 3. Search for data centre related planning records

```bash
curl --location --request POST 'https://planningdata.london.gov.uk/api-guest/applications/_search' \
--header 'X-API-AllowRequest: be2rmRnt&' \
--header 'Content-Type: application/json' \
--data-raw '{
  "size": 50,
  "query": {
    "query_string": {
      "query": "\"data centre\" OR \"data center\" OR \"data storage\" OR \"computer centre\" OR \"server room\" OR server"
    }
  }
}'
```

---

### 4. Borough keyword search (bool query with LPA filter)

Replace `Ealing` with any London LPA name as it appears in the data.

```bash
curl --location --request POST 'https://planningdata.london.gov.uk/api-guest/applications/_search' \
--header 'X-API-AllowRequest: be2rmRnt&' \
--header 'Content-Type: application/json' \
--data-raw '{
  "size": 50,
  "query": {
    "bool": {
      "must": [
        {
          "query_string": {
            "query": "\"data centre\" OR \"data center\" OR substation OR generator OR cooling OR telecommunications OR industrial OR warehouse"
          }
        }
      ],
      "filter": [
        {
          "term": { "lpa_name.raw": "Ealing" }
        }
      ]
    }
  }
}'
```

---

### 5. Search by LPA, application type, and date — with field filtering

```bash
curl --location --request POST 'https://planningdata.london.gov.uk/api-guest/applications/_search' \
--header 'X-API-AllowRequest: be2rmRnt&' \
--header 'Content-Type: application/json' \
--data-raw '{
  "query": {
    "bool": {
      "must": [
        { "term": { "lpa_name.raw": "Lambeth" } },
        { "term": { "application_type.raw": "All Other" } },
        { "range": { "valid_date": { "gte": "01/01/2021" } } }
      ]
    }
  },
  "_source": ["lpa_name", "lpa_app_no", "last_updated", "valid_date", "decision_date", "id", "application_type"]
}'
```

---

## Using the Config in Python Scripts

The project's shared config loader is at `src/config.py`. It reads from `.env` first, then falls back to `config/pld_api_connection.yaml`:

```python
from src.config import get_api_config

cfg = get_api_config()
base_url = cfg["base_url"]
headers = cfg["headers"]
```

Query templates can be loaded from `config/pld_query_templates.json`:

```python
import json
from pathlib import Path

templates = json.loads(Path("config/pld_query_templates.json").read_text())
body = templates["templates"]["search_data_centre_terms"]["body"]
```

---

## Elasticsearch Reference Documentation

- REST APIs: https://www.elastic.co/guide/en/elasticsearch/reference/7.9/rest-apis.html
- Index API: https://www.elastic.co/guide/en/elasticsearch/reference/7.9/indices-get-index.html
- Search API: https://www.elastic.co/guide/en/elasticsearch/reference/7.9/search.html

---

## Limitations

- **Not a data centre database.** Records depend on applicants describing projects accurately in free-text fields.
- **Keyword search may miss indirectly described projects.** Projects may describe cooling, power, or server infrastructure without those exact terms.
- **No power capacity data.** Grid connection status and available capacity are not in PLD.
- **No fibre or dark fibre data.** Telecoms applications are a weak proxy.
- **No commercial property availability.** PLD describes planning status, not market availability.
- **London-only.** National planning coverage requires other sources.
- **10,000 record API window.** Use `from` + `size` for pagination; results beyond 10,000 require scroll API.
- **Field completeness varies by borough.** Some LPAs populate fewer fields.
- **Data requires cleaning and validation** before any product or analytical use.

---

## Orion-Adjacent Notes

This API is being explored as a potential public planning data layer for AI infrastructure site selection. It is **personal research**, not part of any company system. Potential future uses include:

- Planning activity context around candidate sites
- Development pipeline signal from approved floorspace
- Infrastructure investment signals (substation, generator, cooling approvals)
- Borough-level prioritisation for site selection
- Planning risk assessment (refusal rates, active competing applications)

Integration into any production system should follow a separate, deliberate review process.

See `notes/orion_relevance_notes.md` and `reports/PLD_API_Exploration_Report.md` for full findings.
