.PHONY: install test api web docker-up macro-email

install:
	pip install -e ".[dev]"
	bash scripts/dev-web.sh install

test:
	PYTHONPATH=packages:apps/api pytest tests/ -v

api:
	cd apps/api && PYTHONPATH=../../packages:. uvicorn portfolio_api.main:app --reload --port 8000

web:
	bash scripts/dev-web.sh

docker-up:
	docker compose up -d postgres redis

macro-email:
	python jobs/send_macro_report.py
