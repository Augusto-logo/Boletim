# Ambiente de desenvolvimento

O ambiente Compose executa PostgreSQL, backend FastAPI, frontend React/Vite e Nginx. O backend usa PostgreSQL para persistir contas e exige uma chave JWT configurada no ambiente.

## Requisitos

- [Docker Desktop](https://docs.docker.com/get-docker/) (ou Docker Engine) com [Docker Compose v2](https://docs.docker.com/compose/install/).
- [Git](https://git-scm.com/downloads).
- [GNU Make](https://www.gnu.org/software/make/).
- [Python](https://www.python.org/downloads/) 3.12+ (o backend exige `>= 3.12`; o `uv` pode gerenciar interpreters).
- [uv](https://docs.astral.sh/uv/getting-started/installation/).
- [Node.js](https://nodejs.org/) LTS (Vite 7 exige Node 20.19+ ou 22.12+).
- [pnpm](https://pnpm.io/installation/).

No Windows, use o Docker Desktop com backend WSL2 e execute os comandos `make`
dentro de uma distro WSL2 (por exemplo, Ubuntu): o Makefile depende de GNU Make
e de um shell POSIX.

## Preparação

Na raiz do repositório:

```sh
make generate_env
# Configure JWT_SECRET_KEY no .env antes de iniciar o backend.
make install
make up
make -C backend db-upgrade
make -C backend create_super_user
make health
```

O comando `create_super_user` provisiona a conta `admin` com a senha inicial
`admin` apenas se o schema já tiver sido migrado. Altere essa senha após o
primeiro acesso e não use essas credenciais padrão fora de desenvolvimento.

`make generate_env` copia `.env.example` para `.env` e não sobrescreve um `.env` existente.
Gere uma chave JWT aleatória, por exemplo com `openssl rand -hex 32`, e coloque o resultado em `JWT_SECRET_KEY` no `.env`.
O Compose recusa iniciar sem esse valor; não use uma chave previsível ou compartilhada.

`make test` executa os testes de fumaça do backend e os testes do frontend. `make check` executa as verificações disponíveis.

## Qualidade do código e vulnerabilidades

- `pre-commit install` instala o hook que roda, a cada commit, as verificações de todo o repositório: arquivos gerais (YAML/JSON/TOML, segredos, espaços em branco), Ruff, Mypy, pytest e Grype no backend; Prettier, ESLint, TypeScript, Vitest e Grype no frontend.
- `pre-commit run --all-files` executa o mesmo conjunto sem fazer commit.
- [Grype](https://github.com/anchore/grype) precisa estar no `PATH`. `scripts/grype-scan.sh backend`, `frontend` ou `containers` verifica, respectivamente, `uv.lock`, `pnpm-lock.yaml` e as imagens `boletim-backend:local`/`boletim-frontend:local` (quando construídas localmente), falhando em vulnerabilidades corrigíveis de severidade `high` ou superior. Ajuste com `GRYPE_FAIL_ON_SEVERITY`.

## Endereços padrão

| Serviço | Acesso | Observação |
|---|---|---|
| Frontend | `http://<IP-do-host>:8088/` | Vite com hot reload. |
| API | `http://<IP-do-host>:8088/api/v1/` | Rotas de autenticação, contas, cursos, boletins e WhatsApp. |
| Swagger UI | `http://<IP-do-host>:8088/api/docs` | Documentação interativa FastAPI. |
| OpenAPI | `http://<IP-do-host>:8088/api/openapi` | Documento JSON. |
| Health | `http://<IP-do-host>:8088/api/v1/health` | Verifica somente o processo da API. |
| PostgreSQL | `localhost:5433` | Acessível somente em loopback; usado pela API para persistir contas. |

Para publicar Nginx em um IP específico, defina `APP_WEB_SERVER` no `.env` (por exemplo, `APP_WEB_SERVER=192.168.100.90`). `0.0.0.0` publica em todas as interfaces. A porta pode ser alterada com `NGINX_PORT`. Não encaminhe a porta para a Internet; o ambiente usa HTTP sem TLS.

## Comandos Make

| Comando | Ação |
|---|---|
| `make help` | Lista comandos disponíveis. |
| `make generate_env` | Cria `.env` copiando `.env.example`, sem sobrescrever arquivo existente. |
| `make install` | Constrói as imagens. |
| `make up` | Inicia serviços e aguarda os healthchecks. |
| `make health` | Verifica backend e roteamento pelo Nginx. |
| `make -C backend db-upgrade` | Aplica as migrações do banco necessárias ao sistema. |
| `make -C backend create_super_user` | Cria a conta inicial `admin` / `admin`; não sobrescreve conta existente. |
| `make test` | Executa testes backend e frontend. |
| `make check` | Executa verificações backend e frontend. |
| `make down` | Para containers e preserva volumes. |

## Variáveis de ambiente

- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`: configuração do container PostgreSQL.
- `POSTGRES_HOST_PORT`: porta PostgreSQL no loopback do host (padrão `5433`).
- `DATABASE_URL`: conexão do backend com PostgreSQL.
- `JWT_SECRET_KEY`: chave aleatória obrigatória para assinar tokens JWT (mínimo de 32 bytes).
- `SESSION_IDLE_TIMEOUT_SECONDS`: tempo sem atividade para expirar a sessão (padrão `1800`; o limite absoluto permanece 24 horas).
- `LOGIN_MAX_FAILED_ATTEMPTS`, `LOGIN_ATTEMPT_WINDOW_SECONDS`, `LOGIN_LOCKOUT_SECONDS`: tentativas máximas (padrão `5`), janela (padrão `900`) e bloqueio (padrão `900`) do limitador de login.
- `APP_WEB_SERVER`: IP/interface do host onde Nginx publica a porta.
- `NGINX_PORT`: porta HTTP publicada (padrão `8088`).
- `NGINX_CLIENT_MAX_BODY_SIZE`, `NGINX_PROXY_READ_TIMEOUT`: limites configuráveis do proxy.

O endpoint `/api/v1/health` não verifica banco nem dependências externas. Autenticação JWT, persistência de contas e integração Neonize estão implementadas.
