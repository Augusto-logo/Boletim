.PHONY: install lint format typecheck test check

install:
	uv sync --locked

lint:
	uv run --locked ruff check src
	uv run --locked ruff format --check src

format:
	uv run --locked ruff check --fix src
	uv run --locked ruff format src

typecheck:
	uv run --locked python manage.py check

test:
	uv run --locked pytest

check: lint typecheck test
