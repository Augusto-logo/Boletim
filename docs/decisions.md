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
- A auditoria append-only das ações de gestão e das tentativas de envio, e sua consulta pelo Superusuário, permanecem requisitos da versão final (RF16); a auditoria não cobre leitura ou download de PDFs.
- A execução é manual pelo ambiente de desenvolvimento. Implantação e operação de produção não serão implementadas neste momento.
- Existem apenas dois tipos de conta: Superusuário único (provisionado) e Usuário (servidor). O envio de boletins é autorizado de forma plana, sem escopo por Curso ou turma; a gestão (contas, cursos, boletins, período letivo e WhatsApp) é exclusiva do Superusuário. Ver ADR [0012](adr/0012-single-role-with-super-user.md).
- O formulário de envio usa somente DDD e número local informados; não há telefone no perfil nem atalho “Enviar para mim”.
- Bloqueio de PDF por senha e coloração de notas são requisitos da versão final (RF14 e RF15).

## Implementações pendentes

- Implementar a colorização de notas nos PDFs; a regra acordada está em `.scratch/grade-note-highlighting/spec.md`.
- Implementar o bloqueio de PDF por senha (RF14).
