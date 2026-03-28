install:
	pip install -r requirements.txt

run:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

migrate:
	alembic upgrade head

migrate-dev:
	python scripts/migrate.py

test:
	pytest -q

seed:
	python scripts/seed_sample.py
