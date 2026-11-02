.DEFAULT_GOAL := help

.PHONY: help test check

help:
	@printf '%s\n' \
	  'test   Executa os testes do backend' \
	  'check  Executa as verificações do backend'

test:
	uv run pytest

check: test
