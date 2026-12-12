PYTHON ?= python3.12
VENV ?= .venv
MANAGE = $(VENV)/bin/python manage.py

.PHONY: install up down migrate seed test lint fmt openapi audit verify-frontend worker

install:
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install -r requirements/dev.txt

up:
	./scripts/local_platform.sh up

down:
	./scripts/local_platform.sh down

migrate:
	$(MANAGE) migrate

seed:
	$(MANAGE) seed_demo

test:
	$(VENV)/bin/pytest --cov=apps --cov-report=term-missing

lint:
	$(VENV)/bin/ruff check apps config tests

fmt:
	$(VENV)/bin/ruff format apps config tests

openapi:
	$(MANAGE) spectacular --file docs/openapi.yaml --validate

audit:
	$(VENV)/bin/bandit -r apps

verify-frontend:
	./scripts/verify_frontend_untouched.sh

worker:
	$(MANAGE) run_worker
