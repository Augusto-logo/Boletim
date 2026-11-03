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

O backend já implementa contas, cursos (cadastro básico), lotes de boletins, configuração de período corrente e integração WhatsApp. Os vínculos canônicos de boletins e Professores com cursos e a autorização por curso ainda estão pendentes.

## Pendências

- Migrações de futuras entidades de produto.
- Proteção contra tentativas repetidas, revogação imediata de token e autenticação do frontend.
- Vínculo entre cursos, lotes e Professores, com autorização por curso.
- Perfil ampliado de usuário.
- Exclusão de curso com remoção dos dados e arquivos associados.
- Migração do armazenamento dos PDFs para `<ID_do_boletim>.pdf`.
- Limites de upload, armazenamento, retenção, backup e operação.
- TLS, topologia e requisitos de produção.
