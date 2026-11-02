# Decisões e pendências

## Decisões da etapa atual

- Backend Python com FastAPI e Pydantic.
- Swagger UI em `/api/docs`; documento OpenAPI em `/api/openapi`.
- Healthcheck em `/api/v1/health`, limitado à disponibilidade do processo HTTP e compartilhado pela API e pelo Docker.
- Rotas de produto reservadas sob `/api/v1`; nenhum módulo de produto está implementado.
- Um processo/worker ASGI.
- PostgreSQL é conectado ao backend por `DATABASE_URL`; o Compose aguarda o serviço ficar saudável.
- SQLModel é a ORM do backend, com conexão assíncrona SQLAlchemy/asyncpg configurada por `DATABASE_URL`.
- Frontend React/Vite e Nginx permanecem no ambiente de desenvolvimento.

## Requisitos futuros

Os documentos de fluxos, contas, PDFs, autenticação e Neonize descrevem intenções de produto. Nenhuma dessas capacidades deve ser tratada como implementada.

## Pendências

- Modelos de persistência, migrations e schema do banco.
- Autenticação, autorização e proteção de sessão.
- Módulos funcionais de contas, boletins e envios.
- Integração WhatsApp e ciclo de vida do client.
- Limites de upload, armazenamento, retenção, backup e operação.
- TLS, topologia e requisitos de produção.
