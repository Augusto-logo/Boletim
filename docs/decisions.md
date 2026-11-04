# Decisões e pendências

## Decisões da etapa atual

- Backend Python com FastAPI e Pydantic.
- Swagger UI em `/api/docs`; documento OpenAPI em `/api/openapi`.
- Healthcheck em `/api/v1/health`, limitado à disponibilidade do processo HTTP e compartilhado pela API e pelo Docker.
- Rotas de produto organizadas sob `/api/v1`; cursos, boletins e WhatsApp possuem implementação backend.
- Um processo/worker ASGI.
- PostgreSQL é conectado ao backend por `DATABASE_URL`; o Compose aguarda o serviço ficar saudável.
- SQLModel é a ORM do backend, com conexão assíncrona SQLAlchemy/asyncpg configurada por `DATABASE_URL`.
- Alembic controla as migrations do schema, aplicadas manualmente por comandos Make.
- Contas locais usam JWT Bearer curto e hashing Argon2; as rotas de gerenciamento são restritas a Administradores.
- Frontend React/Vite e Nginx permanecem no ambiente de desenvolvimento.

## Requisitos futuros

O backend implementa contas e perfil, catálogo de cursos, atribuições Professor–Curso, lotes ligados ao catálogo por FK, autorização por curso em consultas/envios, período corrente, PDFs por ID e envio WhatsApp. Exclusão de curso com limpeza e contagem foi implementada; operação real de migration segue pendente de validação contra PostgreSQL.

## Pendências

- Verificar as migrations em PostgreSQL antes de aplicá-las ao ambiente compartilhado.
- Proteção contra tentativas repetidas, revogação imediata de token e autenticação do frontend.
- Limites de upload, armazenamento, retenção, backup e operação.
- TLS, topologia e requisitos de produção.
