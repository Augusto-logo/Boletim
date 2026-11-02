# Ambiente de desenvolvimento

O ambiente Compose executa PostgreSQL, backend FastAPI, frontend React/Vite e Nginx. Nesta etapa, o backend não se conecta ao PostgreSQL.

## Requisitos

- Docker Engine/Desktop com Docker Compose v2.
- GNU Make.
- `uv`, Node.js e pnpm para desenvolvimento local e verificações.

## Preparação

Na raiz do repositório:

```sh
make install
make up
make health
```

`make test` executa os testes de fumaça do backend e os testes do frontend. `make check` executa as verificações disponíveis.

## Endereços padrão

| Serviço | Acesso | Observação |
|---|---|---|
| Frontend | `http://<IP-do-host>:8088/` | Vite com hot reload. |
| API | `http://<IP-do-host>:8088/api/v1/` | Prefixo reservado; ainda sem rotas de produto. |
| Swagger UI | `http://<IP-do-host>:8088/api/docs` | Documentação interativa FastAPI. |
| OpenAPI | `http://<IP-do-host>:8088/api/openapi` | Documento JSON. |
| Health | `http://<IP-do-host>:8088/api/v1/health` | Verifica somente o processo da API. |
| PostgreSQL | `localhost:5433` | Acessível somente em loopback; não usado pela API nesta etapa. |

Para publicar Nginx em um IP específico, defina `APP_WEB_SERVER` no `.env` (por exemplo, `APP_WEB_SERVER=192.168.100.90`). `0.0.0.0` publica em todas as interfaces. A porta pode ser alterada com `NGINX_PORT`. Não encaminhe a porta para a Internet; o ambiente usa HTTP sem TLS.

## Comandos Make

| Comando | Ação |
|---|---|
| `make help` | Lista comandos disponíveis. |
| `make install` | Constrói as imagens. |
| `make up` | Inicia serviços e aguarda os healthchecks. |
| `make health` | Verifica backend e roteamento pelo Nginx. |
| `make test` | Executa testes backend e frontend. |
| `make check` | Executa verificações backend e frontend. |
| `make down` | Para containers e preserva volumes. |

## Variáveis de ambiente

- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`: configuração do container PostgreSQL.
- `POSTGRES_HOST_PORT`: porta PostgreSQL no loopback do host (padrão `5433`).
- `APP_WEB_SERVER`: IP/interface do host onde Nginx publica a porta.
- `NGINX_PORT`: porta HTTP publicada (padrão `8088`).
- `NGINX_CLIENT_MAX_BODY_SIZE`, `NGINX_PROXY_READ_TIMEOUT`: limites configuráveis do proxy.

O endpoint `/api/v1/health` não verifica banco nem dependências externas. Neonize, autenticação e persistência ainda não fazem parte do runtime.
