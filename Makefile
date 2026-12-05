.PHONY: run test bench

PYTHON ?= python3

test:
$(PYTHON) -m pytest -q

bench:
PYTHONPATH=src $(PYTHON) -m voice_guard.benchmark --calls 100000 --workers 4

run: test bench
