.DEFAULT_GOAL := help

.PHONY: help install lint format typecheck test check logs

help:
	@printf '%s\n' \
	  'install    Instala as dependências do frontend' \
	  'lint       Executa o lint e verifica a formatação' \
	  'format     Formata os arquivos do frontend' \
	  'typecheck  Verifica os tipos TypeScript' \
	  'test       Executa os testes do frontend' \
	  'check      Executa lint, verificação de tipos e testes'

install:
	pnpm install --frozen-lockfile

lint:
	pnpm lint
	pnpm format:check

format:
	pnpm format

typecheck:
	pnpm exec tsc -b

test:
	pnpm test

check: lint typecheck test

logs:
	docker compose logs -f frontend
