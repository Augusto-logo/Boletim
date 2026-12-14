# Arquitetura do sistema

## Estado de implementação

O backend possui aplicação FastAPI, Swagger UI, persistência PostgreSQL.

Módulos: Contas (accounts), cursos (courses), autorização (authorization), processamento de boletins (report-card), auditoria (audit) e envio por WhatsApp com Neonize.

O frontend possui aplicação React, Vite e pnpm, com interface de login, cadastro de Usuários, importação de boletins em lote e envio de boletins individuais.

## Objetivo do sistema

O sistema permite o cadastro de Usuários pelo Superusuário, importação de boletins em lote e envio de documentos individuais aos Responsáveis por WhatsApp. Os lotes ficam disponíveis após o processamento integral e podem ser excluídos pelo Superusuário.

## Tecnologias e responsabilidades

- **Frontend:** React, TypeScript, Vite, pnpm e Axios.
- **API:** FastAPI, Pydantic. A API é versionada sob `/api/v*`.
- **Documentação HTTP:** Swagger UI em `/api/docs`, OpenAPI em `/api/openapi`.
- **Persistência:** PostgreSQL com SQLModel/SQLAlchemy assíncrono e Alembic para versionar os schemas.
- **Autenticação:** tokens JWT Bearer de curta duração através de oAuth2, as contas armazenam hashes Argon2.
- **PDF:** pdfplumber localiza texto e células de notas finais; pypdf separa, coloriza e protege os PDFs individuais com AES-128.
- **WhatsApp:** Neonize é encapsulado por um adaptador do backend para pareamento, estado e envio.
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
  integrations/                  # adaptadores para integrações externas
  core/                          # configuração e persistência compartilhadas
```

Cada módulo futuro cria somente os arquivos necessários, separando endpoints, schemas e services. A estrutura e os limites estão em [estrutura do backend](backend-structure.md).

## Desenvolvimento e rede

O Compose contém Nginx, frontend Vite, backend FastAPI e PostgreSQL. Nginx encaminha `/api/` ao backend e as demais rotas ao frontend. Apenas Nginx publica uma porta no host, `8088` por padrão. O backend depende do banco para autenticação e persistência das contas.

## Processamento de lotes

O frontend aceita seleção múltipla e envia um PDF por requisição, com no máximo três uploads concorrentes. Cada requisição processa seu lote de forma síncrona e atômica: extração, Curso automático quando necessário, divisão em boletins individuais, colorização das notas finais do período vigente, proteção AES-128 e persistência. A falha de um upload não invalida os demais. Ver [processamento de PDFs](pdf-processing.md) e [fluxos e dados](flows-and-data.md).

A execução nesta etapa é manual pelo ambiente de desenvolvimento documentado. Implantação e operação de produção não fazem parte do escopo atual.
