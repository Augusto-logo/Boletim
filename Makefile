COMPOSE = docker compose -f compose.yaml -f compose.dev.yaml

.PHONY: help generate_env install setup up health backend-logs test check db-upgrade db-current down

help:
	@printf '%s\n' \
	  'install       Constrói imagens dos serviços' \
	  'setup         Inicia serviços, aplica migrações e cria o superusuário inicial' \
	  'generate_env  Cria .env local a partir de .env.example' \
	  'up            Inicia serviços e aguarda healthchecks' \
	  'health        Verifica saúde do backend, Nginx e frontend' \
	  'backend-logs  Acompanha os logs do backend' \
	  'test          Executa testes frontend e backend' \
	  'check         Executa lint, build e testes' \
	  'db-upgrade    Aplica as migrações pendentes' \
	  'db-current    Mostra a revisão de banco aplicada' \
	  'down          Para containers, preservando volumes'

generate_env:
	@test ! -e .env || (printf '%s\n' '.env já existe; não será sobrescrito.' >&2; exit 1)
	cp .env.example .env

install:
	$(COMPOSE) build

setup: install up
	$(MAKE) db-upgrade
	$(MAKE) -C backend create_super_user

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

check:
	$(MAKE) -C backend check
	$(MAKE) -C frontend check

db-upgrade:
	$(MAKE) -C backend db-upgrade

db-current:
	$(MAKE) -C backend db-current

down:
	$(COMPOSE) down
