# Cross-platform: the venv keeps binaries in .venv/Scripts on Windows, .venv/bin elsewhere.
ifeq ($(OS),Windows_NT)
  VENV_BIN := .venv/Scripts
else
  VENV_BIN := .venv/bin
endif
PYTHON ?= python3
PY := $(VENV_BIN)/python

.PHONY: setup analyze test lint format site-install site-dev site-build clean

setup:  ## Create the virtualenv and install Python + site dependencies
	$(PYTHON) -m venv .venv
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -r requirements.txt
	cd site && npm ci

analyze:  ## Run the full analysis: figures, models, JSON for the site
	$(PY) -m analysis.pipeline

test:  ## Run the test suite
	$(PY) -m pytest

lint:  ## Lint and check formatting
	$(PY) -m ruff check analysis tests
	$(PY) -m ruff format --check analysis tests

format:  ## Auto-format Python code
	$(PY) -m ruff check --fix analysis tests
	$(PY) -m ruff format analysis tests

site-dev:  ## Start the Vite dev server
	cd site && npm run dev

site-build:  ## Type-check and build the static site into site/dist
	cd site && npm run build

clean:
	rm -rf site/dist .pytest_cache .ruff_cache
