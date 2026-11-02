# Documentação do sistema de boletins

## Estado atual

O backend está em etapa inicial e contém somente uma aplicação FastAPI, Swagger UI, documento OpenAPI e healthcheck. Não há módulos de negócio, autenticação, persistência ou integrações implementados. O PostgreSQL permanece no Compose como infraestrutura, mas não é usado pela API nesta etapa.

## Documentos

- [Arquitetura geral](architecture.md) — estado atual, tecnologias e escopo futuro.
- [Fluxos e dados](flows-and-data.md) — requisitos funcionais futuros.
- [Frontend](frontend.md) — estrutura e estado do frontend.
- [Processamento de PDFs](pdf-processing.md) — requisitos futuros de processamento.
- [Integração Neonize](neonize-integration.md) — proposta futura de integração WhatsApp.
- [Estrutura do backend](backend-structure.md) — composição FastAPI e limites de camadas.
- [Implantação](deployment.md) — notas operacionais e itens futuros.
- [Autenticação e autorização](authentication-authorization.md) — requisitos funcionais futuros.
- [Módulo `accounts`](modules/accounts.md) — requisitos futuros de identidade e contas.
- [Testes](testing.md) — estratégia e testes existentes nesta etapa.
- [Ambiente de desenvolvimento](development-environment.md) — Compose e comandos atuais.
- [Decisões e pendências](decisions.md) — decisões atuais e assuntos adiados.
- [ADRs](adr/) — decisões de processamento e armazenamento que permanecem relevantes.

## Escopo

O backend responde em `/api/v1/health`, apresenta Swagger UI em `/api/docs` e publica OpenAPI em `/api/openapi`. As rotas de produto ficarão sob `/api/v1`. A arquitetura modular está descrita em [estrutura do backend](backend-structure.md). Todas as demais capacidades descritas nos documentos são requisitos ou propostas futuras, não funcionalidades implementadas.
