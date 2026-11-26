VENV := .venv
BIN := $(VENV)/bin
PYTHON := $(BIN)/python
PIP := $(BIN)/pip
FASTAPI := $(BIN)/fastapi
UVICORN := $(BIN)/uvicorn
PYTEST := $(BIN)/pytest

.DEFAULT_GOAL := help

.PHONY: help venv shell install dev run test clean

help: ## Show available Makefile commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

venv: ## Create virtual environment in .venv if missing and show activation command
	@if [ ! -d "$(VENV)" ]; then python3 -m venv $(VENV); fi
	@echo "Run: source $(BIN)/activate"

shell: venv ## Open a subshell with the virtual environment activated
	@zsh -c "source $(BIN)/activate && exec zsh -i"

install: venv ## Install project dependencies into .venv
	$(PIP) install -e .

dev: ## Start the FastAPI app in development mode with auto-reload
	$(FASTAPI) dev app/main.py

run: ## Start the app in production mode with Uvicorn
	$(UVICORN) app.main:app --host 0.0.0.0 --port 8000

test: ## Run the test suite
	AUTO_CREATE_TABLES=false $(PYTEST) -v

clean: ## Remove Python and pytest cache files
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache

