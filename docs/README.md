# Documentação do sistema de boletins

## Estado atual

O backend contém a aplicação FastAPI, persistência PostgreSQL, contas e perfil, catálogo e atribuições de cursos, processamento de boletins em lote, autorização por curso e integração WhatsApp via Neonize. Exclusão de curso remove dependências e arquivos com resumo de resultados.

## Documentos

- [Arquitetura geral](architecture.md) — estado atual, tecnologias e escopo futuro.
- [Fluxos e dados](flows-and-data.md) — fluxos implementados e itens adiados.
- [Frontend](frontend.md) — estrutura e estado do frontend.
- [Processamento de PDFs](pdf-processing.md) — importação, armazenamento e consulta implementados.
- [Integração Neonize](neonize-integration.md) — pareamento e envio WhatsApp.
- [Estrutura do backend](backend-structure.md) — composição FastAPI e limites de camadas.
- [Implantação](deployment.md) — notas operacionais e itens futuros.
- [Autenticação e autorização](authentication-authorization.md) — contrato implementado e itens pendentes.
- [Módulo `accounts`](modules/accounts.md) — comportamento implementado e requisitos futuros.
- [Módulo `courses`](modules/courses.md) — catálogo, atribuições, vínculos e exclusão.
- [Migrações do banco](database-migrations.md) — uso do Alembic e alvos Make.
- [Testes](testing.md) — estratégia e testes existentes nesta etapa.
- [Ambiente de desenvolvimento](development-environment.md) — Compose e comandos atuais.
- [Decisões e pendências](decisions.md) — decisões atuais e assuntos adiados.
- [ADRs](adr/) — decisões de processamento e armazenamento que permanecem relevantes.

## Escopo

O backend responde em `/api/v1/health`, apresenta Swagger UI em `/api/docs` e publica OpenAPI em `/api/openapi`. Login, gerenciamento de contas/perfil, cursos, boletins e WhatsApp são expostos sob `/api/v1`. Consulte cada documento de módulo para estado e itens adiados.
