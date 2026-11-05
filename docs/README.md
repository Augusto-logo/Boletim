# Documentação do sistema de boletins

## Estado atual

O backend contém a aplicação FastAPI, persistência PostgreSQL, contas e perfil, catálogo e atribuições de cursos, processamento de boletins em lote, autorização por curso e integração WhatsApp via Neonize. Exclusão de curso remove dependências e arquivos com resumo de resultados.

## Documentos

- [Arquitetura geral](architecture.md) — estado atual e implementações mantidas.
- [Fluxos e dados](flows-and-data.md) — fluxos implementados e decisões de escopo.
- [Frontend](frontend.md) — estrutura e estado do frontend.
- [Processamento de PDFs](pdf-processing.md) — importação, armazenamento e consulta implementados.
- [Integração Neonize](neonize-integration.md) — pareamento e envio WhatsApp.
- [Estrutura do backend](backend-structure.md) — composição FastAPI e limites de camadas.
- [Execução manual](deployment.md) — uso do ambiente de desenvolvimento nesta etapa.
- [Autenticação e autorização](authentication-authorization.md) — contrato e controles implementados.
- [Módulo `accounts`](modules/accounts.md) — comportamento implementado e escopo desta versão.
- [Módulo `courses`](modules/courses.md) — catálogo, atribuições, vínculos e exclusão.
- [Migrações do banco](database-migrations.md) — uso do Alembic e alvos Make.
- [Testes](testing.md) — estratégia e testes existentes nesta etapa.
- [Ambiente de desenvolvimento](development-environment.md) — Compose e comandos atuais.
- [Decisões e pendências](decisions.md) — decisões de escopo e implementações mantidas.
- [ADRs](adr/) — decisões de arquitetura, autenticação, processamento e armazenamento que permanecem relevantes.
- [Plano de controles de sessão e autenticação](../.scratch/auth-session-controls/spec.md) — política acordada e critérios de aceite para as proteções futuras.

## Escopo

O backend responde em `/api/v1/health`, apresenta Swagger UI em `/api/docs` e publica OpenAPI em `/api/openapi`. Login, gerenciamento de contas/perfil, cursos, boletins e WhatsApp são expostos sob `/api/v1`. Consulte [decisions.md](decisions.md) para as implementações mantidas e os limites definidos para esta versão.
