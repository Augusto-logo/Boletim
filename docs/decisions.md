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

## Implementações realizadas nesta etapa

- Enviar o PDF pelo WhatsApp com o nome `<nome_do_aluno>.pdf`; o arquivo no armazenamento privado continua identificado pelo ID do boletim.
- Expirar sessões após 30 minutos sem uma chamada autenticada bem-sucedida a operações do produto, mantendo o limite absoluto de 24 horas. A política independe de `remember_me`.
- Limitar tentativas de login por par username normalizado e IP confiável: 5 falhas em 15 minutos iniciam bloqueio fixo de 15 minutos, que não se estende por novas tentativas; os parâmetros são configuráveis.
- Revogar todas as sessões de uma conta quando um Administrador redefinir sua senha. O logout segue disponível para a sessão atual; não haverá revogação administrativa manual geral.

## Implementação ainda pendente

- Implementar o grifo das notas nos PDFs; as regras acadêmicas e a localização das notas precisam ser definidas no escopo dessa implementação.

## Decisões de escopo desta versão

- Lotes ficam disponíveis após o processamento integral e podem ser excluídos pelo Administrador. Não haverá conferência visual nem arquivamento.
- Não haverá histórico persistente de envios nem auditoria persistente nesta versão.
- A execução é manual pelo ambiente de desenvolvimento. Implantação e operação de produção não serão implementadas neste momento.
