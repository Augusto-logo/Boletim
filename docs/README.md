# Documentação de arquitetura — sistema de boletins

Este diretório descreve a arquitetura desejada e os requisitos funcionais do sistema. Os documentos são orientação para futuras tarefas de implementação; não indicam que essas capacidades já existam no código. A arquitetura em `architecture.md` e `frontend.md` foi redesenhada para React/Vite e FastAPI com Django como núcleo ORM/identidade/Admin. Os ADRs iniciais permanecem como histórico e não devem ser lidos como decisões vigentes quando conflitarem com o design atual.

A especificação desta reorganização está em [`.scratch/architecture-reset/spec.md`](../.scratch/architecture-reset/spec.md). O código atualmente implementado ainda não corresponde à arquitetura desejada.

## Documentos

- [Arquitetura geral](architecture.md) — topologia, tecnologias e responsabilidades.
- [Estrutura do Django](django-structure.md) — arquitetura inicial/histórica das apps Django; a organização nova coloca o código Django em `src/core`.
- [Fluxos e dados](flows-and-data.md) — atores, cadastro de lotes, seleção e envio em alto nível.
- [Frontend](frontend.md) — React/TypeScript/Vite, cliente Axios, desenvolvimento LAN e testes de interface.
- [Processamento de PDFs](pdf-processing.md) — extração, separação, armazenamento, conferência e biblioteca.
- [Integração Neonize](neonize-integration.md) — container, interface interna, pareamento e envio.
- [Autenticação e autorização](authentication-authorization.md) — contas, sessões, papéis e escopo por curso.
- [Módulo `accounts`](modules/accounts.md) — especificação funcional de identidade, perfis, credenciais, permissões e auditoria de contas.
- [Testes](testing.md) — estratégia automatizada e dados de teste.
- [Implantação e operação](deployment.md) — proposta inicial/histórica de produção; produção está fora do escopo arquitetural atual.
- [Ambiente de desenvolvimento](development-environment.md) — ambiente Compose atualmente implementado, ainda baseado na arquitetura Django anterior.
- [Decisões e pendências](decisions.md) — resumo do acordado e assuntos intencionalmente adiados.
- [ADRs](adr/) — registros históricos das decisões da arquitetura inicial; consultar `architecture.md` para a arquitetura vigente.

## Resumo executivo

O design desejado usa **React/TypeScript/Vite** no frontend e **FastAPI/Pydantic** como API principal; **Django** fornece ORM, migrations, autenticação/permissões e Admin, sem views/templates funcionais. **PostgreSQL** é a fonte de dados e **pypdf** processa boletins.

A integração WhatsApp está prevista via **Neonize** em adaptador Python privado. O serviço de healthcheck está online, mas biblioteca, pareamento e envio ainda não foram implementados. Em desenvolvimento, **Nginx** recebe o acesso pelo IP LAN e encaminha ao Vite, FastAPI e Django Admin. Produção ainda será especificada.

O envio aguarda a confirmação de sucesso da operação Neonize antes de responder `200`; isso não confirma entrega/leitura. Não haverá Celery/Redis, tabela de status ou retry automático no MVP. Cadastro e revisão de boletins continuam síncronos; lotes só ficam disponíveis após confirmação explícita do Administrador.

## Estado e escopo

Estas decisões descrevem planejamento inicial. Detalhes de mensagens de erro, confirmação de leitura, idempotência, reenvio, retentativas e recuperação de resultados ambíguos serão definidos em especificações posteriores, antes de implementar esses comportamentos.
