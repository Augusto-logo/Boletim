# Documentação de arquitetura — sistema de boletins

Este diretório descreve a arquitetura vigente, as capacidades já implementadas e os requisitos de trabalho futuro. A arquitetura em `architecture.md` usa React/Vite e uma aplicação ASGI com FastAPI, Django (ORM/identidade/Admin) e integração Neonize. Os ADRs iniciais permanecem como histórico e não devem ser lidos como decisões vigentes quando conflitarem com o design atual.

A especificação inicial da reorganização está em [`.scratch/architecture-reset/spec.md`](../.scratch/architecture-reset/spec.md); decisões posteriores registradas em `architecture.md` e `backend-structure.md` substituem os pontos divergentes.

## Documentos

- [Arquitetura geral](architecture.md) — topologia, tecnologias e responsabilidades.
- [Estrutura do Django](django-structure.md) — arquitetura inicial/histórica das apps Django; a organização nova coloca o código Django em `src/core`.
- [Fluxos e dados](flows-and-data.md) — atores, cadastro de lotes, seleção e envio em alto nível.
- [Frontend](frontend.md) — React/TypeScript/Vite, cliente Axios, desenvolvimento LAN e testes de interface.
- [Processamento de PDFs](pdf-processing.md) — extração, separação, armazenamento, conferência e biblioteca.
- [Integração Neonize](neonize-integration.md) — client incorporado, sessão, pareamento e envio.
- [Estrutura do backend](backend-structure.md) — módulos, inicialização e limites entre camadas.
- [Implantação](deployment.md) — notas históricas e itens ainda pendentes para produção.
- [Autenticação e autorização](authentication-authorization.md) — contas, sessões, papéis e escopo por curso.
- [Módulo `accounts`](modules/accounts.md) — especificação funcional de identidade, perfis, credenciais, permissões e auditoria de contas.
- [Testes](testing.md) — estratégia automatizada e dados de teste.
- [Ambiente de desenvolvimento](development-environment.md) — Compose com backend ASGI combinado.
- [Decisões e pendências](decisions.md) — resumo do acordado e assuntos intencionalmente adiados.
- [ADRs](adr/) — registros históricos das decisões da arquitetura inicial; consultar `architecture.md` para a arquitetura vigente.

## Resumo executivo

O design usa **React/TypeScript/Vite** no frontend e um serviço backend ASGI com **FastAPI/Pydantic**, **Django** (ORM, migrations, autenticação/permissões e Admin) e **Neonize** incorporados. **PostgreSQL** é a fonte de dados e **pypdf** processa boletins.

A integração WhatsApp usa **Neonize** no próprio processo backend, com um client e uma sessão persistente. Pareamento por código, consulta de estado e mensagem de teste estão implementados; o envio de boletins PDF ainda está pendente. Em desenvolvimento, **Nginx** recebe o acesso pelo IP LAN e encaminha ao Vite e ao backend. Produção ainda será especificada.

O envio aguarda a confirmação de sucesso da operação Neonize antes de responder `200`; isso não confirma entrega/leitura. Não haverá Celery/Redis, tabela de status ou retry automático no MVP. Cadastro e revisão de boletins continuam síncronos; lotes só ficam disponíveis após confirmação explícita do Administrador.

## Estado e escopo

Estas decisões descrevem planejamento inicial. Detalhes de mensagens de erro, confirmação de leitura, idempotência, reenvio, retentativas e recuperação de resultados ambíguos serão definidos em especificações posteriores, antes de implementar esses comportamentos.
