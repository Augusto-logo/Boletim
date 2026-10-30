COMPOSE = docker compose -f compose.yaml -f compose.dev.yaml

.PHONY: help generate_env install up migrate collectstatic bootstrap health test prepare down logs status

help:
	@printf '%s\n' \
	  'generate_env  Cria .env a partir de .env.example sem sobrescrever' \
	  'install       Constrói as imagens (instala dependências nos containers)' \
	  'up            Inicia serviços e aguarda healthchecks' \
	  'migrate       Aplica migrações Django' \
	  'collectstatic Coleta arquivos estáticos para o volume do Nginx' \
	  'bootstrap     Cria o administrador Dev se ainda não existir' \
	  'health        Verifica saúde de PostgreSQL, Django e Nginx' \
	  'test          Executa testes unitários Django' \
	  'prepare       Prepara o ambiente completo, sem executar testes' \
	  'down          Para e remove containers, preservando volumes' \
	  'logs          Acompanha os logs dos serviços' \
	  'status        Exibe estado dos containers'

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
	$(COMPOSE) exec -T web python /app/src/manage.py migrate --noinput

collectstatic:
	$(COMPOSE) exec -T web python /app/src/manage.py collectstatic --noinput

bootstrap:
	$(COMPOSE) exec -T web python /app/src/manage.py bootstrap_admin

health:
	$(COMPOSE) ps --all
	$(COMPOSE) exec -T web python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health/').read().decode())"
	$(COMPOSE) exec -T db sh -c 'pg_isready -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'
	@$(COMPOSE) exec -T nginx wget -q -O - http://127.0.0.1/health/ | grep -q '"status"' && echo 'Nginx -> Django: saudável'

test:
	$(COMPOSE) run --rm --no-deps web python -m pytest

prepare: install up migrate collectstatic bootstrap health

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f

status:
	$(COMPOSE) ps
