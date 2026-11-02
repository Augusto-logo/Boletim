# Estratégia de testes

## Estado atual

O backend tem testes de fumaça para inicialização da aplicação FastAPI, healthcheck, Swagger UI e documento OpenAPI. O frontend usa Vitest e React Testing Library. Nenhum teste de módulo de negócio existe nesta etapa.

## Ferramentas

- Backend: `pytest` e `TestClient` do FastAPI/Starlette.
- Frontend: Vitest e React Testing Library.
- Dependências externas futuras devem ser substituídas por doubles/fakes nos testes automatizados; testes de CI não devem operar serviços ou contas reais.

## Cobertura atual do backend

- `GET /api/v1/health` retorna HTTP 200 e `{ "status": "ok" }` sem consultar serviços externos.
- `/api/docs` serve Swagger UI e aponta para `/api/openapi`.
- `/api/openapi` retorna o documento OpenAPI da aplicação.

## Evolução futura

Ao adicionar módulos, cobrir schemas, services e endpoints; validar autorização no servidor; usar banco isolado para testes de persistência; e usar fakes para integrações. Fixtures de documentos devem ser sintéticas e não conter dados pessoais reais.
