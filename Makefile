COMPOSE = docker compose -f compose.yaml -f compose.dev.yaml
TEST_COMPOSE = docker compose -p boletim-test -f compose.yaml -f compose.test.yaml

.PHONY: help generate_env install up health backend-logs test test-integration check db-upgrade db-current down

help:
	@printf '%s\n' \
	  'install       Constrói imagens dos serviços' \
	  'generate_env  Cria .env local a partir de .env.example' \
	  'up            Inicia serviços e aguarda healthchecks' \
	  'health        Verifica saúde do backend, Nginx e frontend' \
	  'backend-logs  Acompanha os logs do backend' \
	  'test          Executa testes frontend e backend' \
	  'test-integration Executa a suíte de integração em Compose isolado' \
	  'check         Executa lint, build e testes' \
	  'db-upgrade    Aplica as migrações pendentes' \
	  'db-current    Mostra a revisão de banco aplicada' \
	  'down          Para containers, preservando volumes'

generate_env:
	@test ! -e .env || (printf '%s\n' '.env já existe; não será sobrescrito.' >&2; exit 1)
	cp .env.example .env

install:
	$(COMPOSE) build

up:
	$(COMPOSE) up -d --wait

health:
	$(COMPOSE) ps --all
	$(COMPOSE) exec -T backend python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health').read().decode())"
	@$(COMPOSE) exec -T nginx wget -q -O - http://127.0.0.1/api/v1/health | grep -q '"status"' && echo 'Nginx -> API: saudável'
	@$(COMPOSE) exec -T nginx wget -q -O - http://127.0.0.1/ | grep -q '<div id="root">' && echo 'Nginx -> Vite: saudável'

backend-logs:
	$(COMPOSE) logs --follow backend

test:
	$(MAKE) -C backend test
	$(MAKE) -C frontend test

test-integration:
	@set -eu; \
	cleanup() { $(TEST_COMPOSE) down --volumes --remove-orphans; }; \
	cleanup_with_state() { cleanup; rm -f backend/.integration-state/outbox.json backend/.integration-state/fail-next-document backend/.integration-state/account.json; rmdir backend/.integration-state 2>/dev/null || true; }; \
	trap cleanup_with_state EXIT INT TERM; \
	$(TEST_COMPOSE) down --volumes --remove-orphans; \
	if test -d backend/.integration-state; then rm -f backend/.integration-state/outbox.json backend/.integration-state/fail-next-document backend/.integration-state/account.json; rmdir backend/.integration-state 2>/dev/null || true; fi; \
	mkdir -p backend/.integration-state; \
	$(TEST_COMPOSE) up -d --build db frontend; \
	$(TEST_COMPOSE) exec -T db sh -c 'until pg_isready -U boletim_test -d boletim_test; do sleep 1; done'; \
	$(TEST_COMPOSE) run --rm backend alembic upgrade head; \
	$(TEST_COMPOSE) up -d --build backend; \
	$(TEST_COMPOSE) exec -T backend python -m accounts.cli create-super-user; \
	$(TEST_COMPOSE) exec -T backend python -m accounts.cli seed-integration-user; \
	$(TEST_COMPOSE) up -d --build nginx --wait; \
	mkdir -p backend/.integration-state; \
	BOLETIM_INTEGRATION_BASE_URL=http://127.0.0.1:$${TEST_NGINX_PORT:-18088} \
	BOLETIM_TEST_STATE_HOST=$$(pwd)/backend/.integration-state \
	TEST_POSTGRES_URL=postgresql+asyncpg://boletim_test:integration-only-password@127.0.0.1:$${TEST_POSTGRES_HOST_PORT:-55433}/boletim_test \
	uv run --directory backend pytest -m integration -q tests/integration

check:
	$(MAKE) -C backend check
	$(MAKE) -C frontend check

db-upgrade:
	$(MAKE) -C backend db-upgrade

db-current:
	$(MAKE) -C backend db-current

down:
	$(COMPOSE) down
