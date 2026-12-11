# Arquitetura do sistema

## Estado de implementação

O backend possui aplicação FastAPI, Swagger UI, persistência PostgreSQL.

Módulos: Contas (accounts), cursos (courses), autorização (authorization), processamento de boletins (report-card), auditoria (audit) e integração com WhatsApp via Neonize.

O frontend possui aplicação React, Vite e pnpm, com interface de login, cadastro de Usuários, importação de boletins em lote e envio de boletins individuais.

## Objetivo do sistema

O sistema permite o cadastro de Usuários pelo Superusuário, importação de boletins em lote e envio de documentos individuais aos Responsáveis por WhatsApp. Os lotes ficam disponíveis após o processamento integral e podem ser excluídos pelo Superusuário.

## Tecnologias e responsabilidades

- **Frontend:** React, TypeScript, Vite, pnpm e Axios.
- **API:** FastAPI, Pydantic. A API é versionada sob `/api/v*`.
- **Documentação HTTP:** Swagger UI em `/api/docs`, OpenAPI em `/api/openapi`.
- **Persistência:** PostgreSQL com SQLModel/SQLAlchemy assíncrono e Alembic para versionar os schemas.
- **Autenticação:** tokens JWT Bearer de curta duração através de oAuth2, as contas armazenam hashes Argon2.
- **PDF:** pypdf lê e separa os boletins em lote em documentos individuais.
- **WhatsApp:** Neonize é encapsulado por uma integração do backend para pareamento, estado e envio.
- **Proxy reverso:** Nginx encaminha `/api/`, incluindo o healthcheck, ao backend e as demais rotas ao frontend Vite.

## Estrutura do backend

```text
backend/src/
  entrypoints/asgi.py
  api/v1/
    app.py
    application.py
    routes.py
    system/
  accounts/                      # identidades locais e autenticação
  integrations/                 # integrações futuras
  core/                          # configuração e persistência compartilhadas
```

Cada módulo futuro cria somente os arquivos necessários, separando endpoints, schemas e services. A estrutura e os limites estão em [estrutura do backend](backend-structure.md).

## Desenvolvimento e rede

O Compose contém Nginx, frontend Vite, backend FastAPI e PostgreSQL. Nginx encaminha `/api/` ao backend e as demais rotas ao frontend. Apenas Nginx publica uma porta no host, `8088` por padrão. O backend depende do banco para autenticação e persistência das contas.

## Implementação pendente

- Implementar o grifo das notas nos PDFs, definindo as regras acadêmicas e a localização visual necessárias durante essa implementação.

A execução nesta etapa é manual pelo ambiente de desenvolvimento documentado. Implantação e operação de produção não fazem parte do escopo atual.
