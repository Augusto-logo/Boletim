# Arquitetura do sistema

## Estado de implementação

O backend possui aplicação FastAPI, Swagger UI, OpenAPI, healthchecks, persistência PostgreSQL, contas, catálogo de cursos, processamento de boletins e integração WhatsApp via Neonize. A autorização Professor–Curso, perfil ampliado e vínculo canônico dos boletins aos cursos estão em implementação.

## Objetivo do produto

O sistema futuro apoiará o cadastro de Professores e boletins escolares, o processamento de boletins em lote e o envio de documentos individuais aos Responsáveis por WhatsApp. Os fluxos e regras ainda não estão implementados nesta etapa.

## Tecnologias e responsabilidades

- **Frontend:** React, TypeScript, Vite e pnpm.
- **API:** FastAPI e Pydantic. A API de produto será versionada sob `/api/v1`.
- **Documentação HTTP:** Swagger UI em `/api/docs`; OpenAPI em `/api/openapi`.
- **Persistência:** PostgreSQL com SQLModel/SQLAlchemy assíncrono; Alembic versiona o schema.
- **Autenticação:** tokens JWT Bearer de curta duração; as contas armazenam hashes Argon2.
- **PDF:** pypdf lê e separa os boletins em lote em documentos individuais.
- **WhatsApp:** Neonize é encapsulado por uma integração do backend para pareamento, estado e envio.
- **Entrada de desenvolvimento:** Nginx encaminha `/api/`, incluindo o healthcheck, ao backend e as demais rotas ao frontend Vite.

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

## Próximas áreas de trabalho

- Integração do frontend com o contrato Bearer do backend.
- Vínculo dos lotes a cursos cadastrados e atribuição de cursos a Professores.
- Autorização por curso nas consultas e envios de boletins.
- Perfil de usuário com nome e edição própria/administrativa.
- Exclusão de curso com contagem e limpeza dos dados associados.
- Armazenamento de PDFs individuais por ID do boletim.
- Requisitos de produção, TLS, backup, monitoramento e políticas operacionais.
