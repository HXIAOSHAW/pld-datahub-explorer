PYTHON = .venv/bin/python
VENV   = .venv

.PHONY: setup validate-config probe sample search borough-scan analyse report run-all clean-processed phase2 phase3 phase4 validate-phase4-sanitised frontend-data validate-frontend-data frontend-dev frontend-build frontend-preview help

help:
	@echo "PLD Datahub Explorer — available make targets:"
	@echo ""
	@echo "  make setup                     Create .venv and install requirements"
	@echo "  make validate-config           Check all config and doc files are in place"
	@echo "  make probe                     Probe all API indices"
	@echo "  make sample                    Pull a sample of applications"
	@echo "  make search                    Search for data centre and infra signals"
	@echo "  make borough-scan              Run borough-level keyword scan"
	@echo "  make analyse                   Analyse processed outputs"
	@echo "  make report                    Generate the final markdown report"
	@echo "  make run-all                   Run full pipeline (validate → report)"
	@echo "  make validate-signals          Classify and deduplicate signal records (Phase 2)"
	@echo "  make phase2                    Run full Phase 2 validation pipeline"
	@echo "  make phase3                    Run full Phase 3 proximity scoring pipeline"
	@echo "  make phase4                    Run full Phase 4 real-candidate pipeline"
	@echo "  make validate-phase4-sanitised Run leakage check on sanitised Phase 4 outputs"
	@echo "  make clean-processed           Delete processed CSV files (keeps raw)"
	@echo ""
	@echo "  Frontend demo:"
	@echo "  make frontend-data             Generate frontend JSON data from processed CSVs"
	@echo "  make validate-frontend-data    Check sanitised frontend data for leakage"
	@echo "  make frontend-dev              Install npm deps and start dev server (port 5173)"
	@echo "  make frontend-build            Build frontend for static serving"
	@echo "  make frontend-preview          Preview production build locally"
	@echo ""

setup:
	@if [ ! -d "$(VENV)" ]; then python3 -m venv $(VENV); fi
	$(VENV)/bin/pip install -q -r requirements.txt
	@echo "Setup complete. Activate with: source .venv/bin/activate"

validate-config:
	$(PYTHON) scripts/00_validate_config.py

probe:
	$(PYTHON) scripts/01_probe_api.py

sample:
	$(PYTHON) scripts/02_sample_applications.py

search:
	$(PYTHON) scripts/03_search_datacentre_signals.py

borough-scan:
	$(PYTHON) scripts/04_borough_keyword_scan.py

analyse:
	$(PYTHON) scripts/05_analyse_results.py

report:
	$(PYTHON) scripts/06_export_report.py

run-all: validate-config
	$(PYTHON) run_pipeline.py

validate-signals:
	$(PYTHON) scripts/07_validate_signal_quality.py

dedupe-counts:
	$(PYTHON) scripts/08_dedupe_borough_counts.py

geospatial:
	$(PYTHON) scripts/09_prepare_geospatial_layer.py

review-pack:
	$(PYTHON) scripts/10_generate_manual_review_pack.py

phase2-report:
	$(PYTHON) scripts/11_generate_phase2_report.py

phase2:
	$(PYTHON) run_phase2_validation.py

phase3:
	$(PYTHON) run_phase3_proximity.py

phase4:
	$(PYTHON) run_phase4_real_candidates.py

validate-phase4-sanitised:
	$(PYTHON) scripts/18_validate_phase4_sanitised_outputs.py

clean-processed:
	@echo "Removing data/processed/*.csv ..."
	@rm -f data/processed/*.csv
	@echo "Done. Raw JSON files are preserved."

# ── Frontend demo ──────────────────────────────────────────────────────────────

frontend-data:
	$(PYTHON) scripts/19_prepare_frontend_data.py

validate-frontend-data:
	$(PYTHON) scripts/20_validate_frontend_sanitised_data.py

frontend-dev:
	cd frontend && npm install && npm run dev

frontend-build:
	cd frontend && npm install && npm run build

frontend-preview:
	cd frontend && npm run preview
