PY ?= python3

.PHONY: data diagnostics backtest adaptive export web test all

data:
	$(PY) ingest/load.py

diagnostics:
	$(PY) analysis/diagnostics.py

backtest:
	$(PY) analysis/backtest.py

adaptive:
	$(PY) analysis/backtest_adaptive.py

export:
	$(PY) analysis/export_json.py

web:
	cd web && npm install && npm run build

test:
	$(PY) -m pytest -q tests

all: data diagnostics backtest adaptive export web test
