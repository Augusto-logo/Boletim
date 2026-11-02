# Arquitetura do sistema

## Estado de implementação

O backend ainda está em sua etapa inicial. Há uma aplicação FastAPI com Swagger UI, documento OpenAPI e healthcheck do processo. Não há backend de negócio implementado: autenticação, autorização, persistência, processamento de PDFs, contas, boletins, envios e integrações são trabalho futuro.

## Objetivo do produto

O sistema futuro apoiará o cadastro de Professores e boletins escolares, o processamento de boletins em lote e o envio de documentos individuais aos Responsáveis por WhatsApp. Os fluxos e regras ainda não estão implementados nesta etapa.

## Tecnologias e responsabilidades

- **Frontend:** React, TypeScript, Vite e pnpm.
- **API:** FastAPI e Pydantic. A API de produto será versionada sob `/api/v1`.
- **Documentação HTTP:** Swagger UI em `/api/docs`; OpenAPI em `/api/openapi`.
- **Persistência futura:** PostgreSQL está presente no Compose; conexão e escolha/configuração da ORM são trabalho futuro.
- **PDF futuro:** pypdf é a biblioteca proposta para leitura e separação de boletins.
- **WhatsApp futuro:** Neonize está descrito como integração proposta, ainda não conectada ao backend.
- **Entrada de desenvolvimento:** Nginx encaminha as rotas da API e do healthcheck ao backend e as demais rotas ao frontend Vite.

## Estrutura do backend

```text
backend/src/
  entrypoints/asgi.py
  api/v1/
    app.py
    application.py
    routes.py
    system/
  integrations/                 # integrações futuras
  core/                          # configuração e persistência futuras
```

Cada módulo futuro cria somente os arquivos necessários, separando endpoints, schemas e services. A estrutura e os limites estão em [estrutura do backend](backend-structure.md).

## Desenvolvimento e rede

O Compose contém Nginx, frontend Vite, backend FastAPI e PostgreSQL. Nginx encaminha `/api/` e `/health/` ao backend e as demais rotas ao frontend. Apenas Nginx publica uma porta no host, `8088` por padrão. O backend não depende do banco nesta etapa.

## Próximas áreas de trabalho

- Identidade, autenticação, autorização e contas locais.
- Persistência de metadados usando ORM e PostgreSQL.
- Processamento e armazenamento privado de PDFs.
- Módulos de boletins e envios.
- Integração WhatsApp e operação do client Neonize.
- Requisitos de produção, TLS, backup, monitoramento e políticas operacionais.
