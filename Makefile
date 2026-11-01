COMPOSE = docker compose -f compose.yaml -f compose.dev.yaml

.PHONY: help generate_env install up migrate collectstatic bootstrap health test check down

help:
	@printf '%s\n' \
	  'generate_env  Cria .env a partir de .env.example sem sobrescrever' \
	  'install       Constrói imagens dos serviços' \
	  'up            Inicia serviços e aguarda healthchecks' \
	  'migrate       Aplica migrações Django' \
	  'collectstatic Coleta arquivos estáticos do Admin' \
	  'bootstrap     Cria o Administrador inicial' \
	  'health        Verifica saúde e conectividade dos serviços' \
	  'test          Executa testes frontend e backend' \
	  'check         Executa lint, build e testes' \
	  'down          Para containers, preservando volumes'

generate_env:
	@if [ -e .env ]; then \
	  echo '.env já existe; não foi alterado.'; \
	else \
	  cp .env.example .env && echo '.env criado a partir de .env.example.'; \
	fi

install:
	$(COMPOSE) build

up:
	$(COMPOSE) up -d --wait

migrate:
	$(COMPOSE) exec -T django python /app/backend/manage.py migrate --noinput

collectstatic:
	$(COMPOSE) exec -T django python /app/backend/manage.py collectstatic --noinput

bootstrap:
	$(COMPOSE) exec -T django python /app/backend/manage.py bootstrap_admin

health:
	$(COMPOSE) ps --all
	$(COMPOSE) exec -T api python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health/').read().decode())"
	$(COMPOSE) exec -T db sh -c 'pg_isready -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'
	$(COMPOSE) exec -T neonize python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8001/health').read().decode())"
	@$(COMPOSE) exec -T nginx wget -q -O - http://127.0.0.1/health/ | grep -q '"status"' && echo 'Nginx -> API: saudável'
	@$(COMPOSE) exec -T nginx wget -q -O - http://127.0.0.1/ | grep -q '<div id="root">' && echo 'Nginx -> Vite: saudável'

test:
	$(MAKE) -C backend test
	$(MAKE) -C frontend test

check:
	$(MAKE) -C backend check
	$(MAKE) -C frontend check

down:
	$(COMPOSE) down
