# Decisões e pendências

## Decisões de escopo desta versão

- Backend Python com FastAPI e Pydantic.
- Swagger UI em `/api/docs`; documento OpenAPI em `/api/openapi`.
- Healthcheck em `/api/v1/health`, limitado à disponibilidade do processo HTTP e compartilhado pela API e pelo Docker.
- Rotas de produto organizadas sob `/api/v1`; cursos, boletins e WhatsApp possuem implementação backend.
- Um processo/worker ASGI.
- PostgreSQL é conectado ao backend por `DATABASE_URL`; o Compose aguarda o serviço ficar saudável.
- SQLModel é a ORM do backend, com conexão assíncrona SQLAlchemy/asyncpg configurada por `DATABASE_URL`.
- Alembic controla as migrations do schema, aplicadas manualmente por comandos Make.
- Contas locais usam JWT Bearer curto e hashing Argon2; as rotas de gerenciamento são restritas ao Superusuário (ADR [0012](adr/0012-single-role-with-super-user.md)).
- Lotes ficam disponíveis após o processamento integral e podem ser excluídos pelo Superusuário. Não haverá conferência visual nem arquivamento.
- Grifar em vermelho claro as células `N1E`, `N2E` e `N3` cujo valor seja estritamente maior que `0,0` e menor que `5,9`, incorporando o preenchimento aos PDFs individuais durante o processamento do lote.
- Não haverá histórico persistente de envios nem auditoria persistente nesta versão.
- A execução é manual pelo ambiente de desenvolvimento. Implantação e operação de produção não serão implementadas neste momento.
- Existem apenas dois tipos de conta: Superusuário único (provisionado) e Usuário (servidor). O envio de boletins é autorizado de forma plana, sem escopo por Curso ou turma; a gestão (contas, cursos, boletins, período letivo e WhatsApp) é exclusiva do Superusuário. Ver ADR [0012](adr/0012-single-role-with-super-user.md).
- O formulário de envio usa somente DDD e número local informados; o telefone do perfil e o atalho “Enviar para mim” foram removidos.
- Bloqueio de PDF por senha é requisito registrado em [requisitos funcionais](requisitos-funcionais.md), sem ticket de implementação nesta etapa.

## Implementações pendentes

- Implementar o bloqueio de PDF por senha; requisito registrado sem ticket nesta etapa.
