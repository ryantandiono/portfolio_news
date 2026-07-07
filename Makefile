.PHONY: install test api bot docker-up macro-email prod-up prod-down prod-logs prod-ps prod-restart

install:
	pip install -e ".[dev]"

test:
	PYTHONPATH=packages:apps/api:apps/bot pytest tests/ -v

api:
	cd apps/api && PYTHONPATH=../../packages:. uvicorn portfolio_api.main:app --reload --port 8000

bot:
	cd apps/bot && PYTHONPATH=../../packages:../api python -m portfolio_bot

docker-up:
	docker compose up -d postgres

prod-up:
	docker compose -f docker-compose.prod.yml up -d --build

prod-down:
	docker compose -f docker-compose.prod.yml down

prod-logs:
	docker compose -f docker-compose.prod.yml logs -f bot

prod-ps:
	docker compose -f docker-compose.prod.yml ps

prod-restart:
	docker compose -f docker-compose.prod.yml restart bot

macro-email:
	python jobs/send_macro_report.py
