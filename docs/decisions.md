# Decisões e pendências

## Decisões da etapa atual

- Backend Python com FastAPI e Pydantic.
- Swagger UI em `/api/docs`; documento OpenAPI em `/api/openapi`.
- Healthcheck em `/health/`, limitado à disponibilidade do processo HTTP.
- Rotas de produto reservadas sob `/api/v1`; nenhum módulo de produto está implementado.
- Um processo/worker ASGI.
- PostgreSQL permanece no Compose, mas não há conexão com o backend nesta etapa.
- A arquitetura futura prevê uma ORM; escolha e implementação permanecem pendentes.
- Frontend React/Vite e Nginx permanecem no ambiente de desenvolvimento.

## Requisitos futuros

Os documentos de fluxos, contas, PDFs, autenticação e Neonize descrevem intenções de produto. Nenhuma dessas capacidades deve ser tratada como implementada.

## Pendências

- Escolha/configuração da ORM e modelo de persistência.
- Autenticação, autorização e proteção de sessão.
- Módulos funcionais de contas, boletins e envios.
- Integração WhatsApp e ciclo de vida do client.
- Limites de upload, armazenamento, retenção, backup e operação.
- TLS, topologia e requisitos de produção.
