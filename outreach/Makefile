.DEFAULT_GOAL := help
SHELL := /bin/bash

BACKEND := backend
FRONTEND := frontend
VENV := $(BACKEND)/.venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

.PHONY: help setup dev-db migrate api web lint typecheck test test-integration format up down

help: ## List targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-18s %s\n", $$1, $$2}'

setup: ## Create venv, install backend (dev) and frontend deps
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e "$(BACKEND)[dev]"
	cd $(FRONTEND) && npm install

dev-db: ## Start only the MySQL container
	docker compose up -d mysql

migrate: ## Run Alembic migrations to head
	cd $(BACKEND) && ../$(PY) -m alembic upgrade head

api: ## Run the FastAPI dev server
	cd $(BACKEND) && ../$(PY) -m uvicorn outreach.api.main:app --reload --port 8000

web: ## Run the Vite dev server
	cd $(FRONTEND) && npm run dev

lint: ## Lint backend (ruff) and frontend (eslint)
	$(VENV)/bin/ruff check $(BACKEND)/src $(BACKEND)/tests
	cd $(FRONTEND) && npm run lint

typecheck: ## Type-check backend (mypy) and frontend (tsc)
	cd $(BACKEND) && ../$(VENV)/bin/mypy
	cd $(FRONTEND) && npm run typecheck

test: ## Run backend unit tests and frontend unit tests
	cd $(BACKEND) && ../$(PY) -m pytest
	cd $(FRONTEND) && npm run test -- --run

test-integration: ## Run backend integration tests (needs MySQL)
	cd $(BACKEND) && ../$(PY) -m pytest -m integration

format: ## Auto-format backend (ruff) and frontend (prettier via eslint --fix)
	$(VENV)/bin/ruff format $(BACKEND)/src $(BACKEND)/tests
	$(VENV)/bin/ruff check --fix $(BACKEND)/src $(BACKEND)/tests

up: ## Start the full stack (mysql + backend + frontend)
	docker compose up -d --build

down: ## Stop the full stack
	docker compose down
