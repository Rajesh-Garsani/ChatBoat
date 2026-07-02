.PHONY: up down logs migrate test lint format admin shell
up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f api worker beat

migrate:
	docker compose exec api alembic upgrade head

admin:
	docker compose exec api python -m scripts.create_admin

test:
	pytest

lint:
	ruff check app tests scripts

format:
	ruff check --fix app tests scripts
