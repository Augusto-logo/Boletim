# Documentação do sistema de boletins

## Estado atual

O backend contém uma aplicação FastAPI, Swagger UI, healthchecks e o módulo accounts com persistência PostgreSQL, autenticação Bearer e autorização administrativa. Outros módulos de negócio e integrações ainda não estão implementados.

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
- [Migrações do banco](database-migrations.md) — uso do Alembic e alvos Make.
- [Testes](testing.md) — estratégia e testes existentes nesta etapa.
- [Ambiente de desenvolvimento](development-environment.md) — Compose e comandos atuais.
- [Decisões e pendências](decisions.md) — decisões atuais e assuntos adiados.
- [ADRs](adr/) — decisões de processamento e armazenamento que permanecem relevantes.

## Escopo

O backend responde em `/api/v1/health`, apresenta Swagger UI em `/api/docs` e publica OpenAPI em `/api/openapi`. Login e gerenciamento de contas são expostos sob `/api/v1`. A arquitetura modular está descrita em [estrutura do backend](backend-structure.md); as demais capacidades são requisitos ou propostas futuras.
