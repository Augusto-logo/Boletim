.DEFAULT_GOAL := help

COMPOSE = docker compose -f ../compose.yaml -f ../compose.dev.yaml

.PHONY: help format lint format-check typecheck test check backend-ready db-revision db-upgrade db-downgrade db-current db-history create_super_user seed_users

help:
	@printf '%s\n' \
	  'format      Formata o código Python com Ruff' \
	  'lint        Verifica e corrige regras de lint com Ruff' \
	  'format-check Verifica a formatação sem alterar arquivos' \
	  'typecheck   Verifica tipos estritamente com Mypy' \
	  'test   Executa os testes do backend' \
	  'check  Executa as verificações do backend' \
	  'db-revision Cria uma revisão: make db-revision message="descrição"' \
	  'db-upgrade Aplica as migrações pendentes' \
	  'db-downgrade Reverte a última migração' \
	  'db-current Mostra a revisão aplicada' \
	  'db-history Mostra o histórico de revisões' \
	  'create_super_user Cria a conta administrativa inicial' \
	  'seed_users  Cria 10 contas de demonstração para Usuários'

format:
	uv run ruff format .

lint:
	uv run ruff check --fix .

format-check:
	uv run ruff format --check .

typecheck:
	uv run mypy

test:
	@if test -f ../lote.pdf; then \
		uv run pytest -m 'not requires_lote_pdf'; \
	else \
		echo 'lote.pdf ausente; os casos que exigem o exemplar local serão ignorados.'; \
		uv run pytest -m 'not requires_lote_pdf'; \
	fi

check: lint format-check typecheck test

backend-ready:
	$(COMPOSE) up -d --build backend

db-revision:
	@test -n "$(message)" || (printf '%s\n' 'Use: make db-revision message="descrição"' >&2; exit 2)
	$(MAKE) backend-ready
	$(COMPOSE) exec -T backend alembic revision --autogenerate -m "$(message)"

db-upgrade: backend-ready
	$(COMPOSE) exec -T backend alembic upgrade head

db-downgrade: backend-ready
	$(COMPOSE) exec -T backend alembic downgrade -1

db-current: backend-ready
	$(COMPOSE) exec -T backend alembic current

db-history: backend-ready
	$(COMPOSE) exec -T backend alembic history --verbose

create_super_user: backend-ready
	$(COMPOSE) exec -T backend python -m accounts.cli create-super-user

seed_users: backend-ready
	$(COMPOSE) exec -T backend python -m accounts.cli seed-users
