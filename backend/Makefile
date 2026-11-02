.DEFAULT_GOAL := help

.PHONY: help format lint format-check typecheck test check

help:
	@printf '%s\n' \
	  'format      Formata o código Python com Ruff' \
	  'lint        Verifica e corrige regras de lint com Ruff' \
	  'format-check Verifica a formatação sem alterar arquivos' \
	  'typecheck   Verifica tipos estritamente com Mypy' \
	  'test   Executa os testes do backend' \
	  'check  Executa as verificações do backend'

format:
	uv run ruff format .

lint:
	uv run ruff check --fix .

format-check:
	uv run ruff format --check .

typecheck:
	uv run mypy

test:
	uv run pytest

check: lint format-check typecheck test
