# Documentação de arquitetura — sistema de boletins

Este diretório descreve a arquitetura inicial acordada para o sistema. Os documentos são orientação para futuras tarefas de implementação; não indicam que essas capacidades já existam no código.

## Documentos

- [Arquitetura geral](architecture.md) — topologia, tecnologias e responsabilidades.
- [Estrutura do Django](django-structure.md) — apps, modelos e limites internos.
- [Fluxos e dados](flows-and-data.md) — atores, cadastro de lotes, seleção e envio em alto nível.
- [Frontend](frontend.md) — Django templates, CSS vanilla, formulários e comportamento responsivo.
- [Processamento de PDFs](pdf-processing.md) — extração, separação, armazenamento, conferência e biblioteca.
- [Integração Neonize](neonize-integration.md) — container, interface interna, pareamento e envio.
- [Autenticação e autorização](authentication-authorization.md) — contas, sessões, papéis e escopo por curso.
- [Módulo `accounts`](modules/accounts.md) — especificação funcional de identidade, perfis, credenciais, permissões e auditoria de contas.
- [Testes](testing.md) — estratégia automatizada e dados de teste.
- [Implantação e operação](deployment.md) — Docker Desktop/WSL2, Compose, Nginx, HTTPS e limitações do MVP.
- [Ambiente de desenvolvimento](development-environment.md) — preparação Docker Compose e comandos Make implementados.
- [Decisões e pendências](decisions.md) — resumo do acordado e assuntos intencionalmente adiados.
- [ADRs](adr/) — decisões arquiteturais difíceis de reverter e respectivas justificativas, incluindo a área operacional própria do Administrador.

## Resumo executivo

O MVP será um monólito modular em **Django/Python**, com **PostgreSQL** como fonte oficial de dados e **pypdf** para extrair metadados e separar PDFs em duplas de páginas. A interface será feita com **Django templates, JavaScript vanilla e CSS vanilla**, sem SPA, Vite ou Pydantic no backend principal.

A integração WhatsApp usará **Neonize** em um container Python separado, com uma pequena interface **FastAPI/Pydantic** privada na rede Docker. A topologia também contém Nginx e PostgreSQL. Apenas o Nginx será publicado na LAN; o uso inicial é Docker Desktop com WSL2 em host Windows.

Não haverá Celery, Redis, OCR nem automação de backup no MVP. As importações serão síncronas e serializadas. O sistema não publicará PDFs aos professores até a revisão explícita do administrador.

## Estado e escopo

Estas decisões descrevem planejamento inicial. Detalhes de mensagens de erro, confirmação de leitura, idempotência, reenvio, retentativas e recuperação de resultados ambíguos serão definidos em especificações posteriores, antes de implementar esses comportamentos.
