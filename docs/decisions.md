# Decisões e pendências

## Decisões da etapa atual

- Backend Python com FastAPI e Pydantic.
- Swagger UI em `/api/docs`; documento OpenAPI em `/api/openapi`.
- Healthcheck em `/api/v1/health`, limitado à disponibilidade do processo HTTP e compartilhado pela API e pelo Docker.
- Rotas de produto reservadas sob `/api/v1`; nenhum módulo de produto está implementado.
- Um processo/worker ASGI.
- PostgreSQL é conectado ao backend por `DATABASE_URL`; o Compose aguarda o serviço ficar saudável.
- SQLModel é a ORM do backend, com conexão assíncrona SQLAlchemy/asyncpg configurada por `DATABASE_URL`.
- Alembic controla as migrations do schema, aplicadas manualmente por comandos Make.
- Contas locais usam JWT Bearer curto e hashing Argon2; as rotas de gerenciamento são restritas a Administradores.
- Frontend React/Vite e Nginx permanecem no ambiente de desenvolvimento.

## Requisitos futuros

Os documentos de fluxos, PDFs e Neonize ainda descrevem intenções de produto. O módulo accounts e a autenticação estão implementados no escopo descrito em seus documentos.

## Pendências

- Migrações de futuras entidades de produto.
- Proteção contra tentativas repetidas, revogação imediata de token e autenticação do frontend.
- Módulos funcionais de boletins e envios.
- Integração WhatsApp e ciclo de vida do client.
- Limites de upload, armazenamento, retenção, backup e operação.
- TLS, topologia e requisitos de produção.
