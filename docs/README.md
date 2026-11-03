# Documentação do sistema de boletins

## Estado atual

O backend contém a aplicação FastAPI, persistência PostgreSQL, autenticação e gerenciamento de contas, catálogo administrativo de cursos, processamento de boletins em lote e integração WhatsApp via Neonize. A autorização por curso, o perfil completo e os vínculos canônicos dos lotes estão em implementação.

## Documentos

- [Arquitetura geral](architecture.md) — estado atual, tecnologias e escopo futuro.
- [Fluxos e dados](flows-and-data.md) — requisitos funcionais futuros.
- [Frontend](frontend.md) — estrutura e estado do frontend.
- [Processamento de PDFs](pdf-processing.md) — requisitos futuros de processamento.
- [Integração Neonize](neonize-integration.md) — proposta futura de integração WhatsApp.
- [Estrutura do backend](backend-structure.md) — composição FastAPI e limites de camadas.
- [Implantação](deployment.md) — notas operacionais e itens futuros.
- [Autenticação e autorização](authentication-authorization.md) — contrato implementado e itens pendentes.
- [Módulo `accounts`](modules/accounts.md) — comportamento implementado e requisitos futuros.
- [Módulo `courses`](modules/courses.md) — cadastro e normalização de cursos.
- [Migrações do banco](database-migrations.md) — uso do Alembic e alvos Make.
- [Testes](testing.md) — estratégia e testes existentes nesta etapa.
- [Ambiente de desenvolvimento](development-environment.md) — Compose e comandos atuais.
- [Decisões e pendências](decisions.md) — decisões atuais e assuntos adiados.
- [ADRs](adr/) — decisões de processamento e armazenamento que permanecem relevantes.

## Escopo

O backend responde em `/api/v1/health`, apresenta Swagger UI em `/api/docs` e publica OpenAPI em `/api/openapi`. Login, gerenciamento de contas e cursos são expostos sob `/api/v1`; boletins e WhatsApp também possuem implementação. Consulte cada documento de módulo para distinguir estado implementado e pendências do MVP.
