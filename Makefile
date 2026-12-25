.PHONY: setup test build run stop audit

setup:
	python -m venv .venv
	python -m pip install --upgrade pip
	python -m pip install -r requirements-dev.txt
	cd frontend && npm ci

test:
	python -m pytest backend/tests -q
	cd frontend && npm run build

run:
	docker compose up --build

stop:
	docker compose down

build:
	docker compose build

audit:
	python -m pip_audit -r requirements-dev.txt
	cd frontend && npm audit --audit-level=high
