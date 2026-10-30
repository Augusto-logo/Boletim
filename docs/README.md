# Documentação de arquitetura — sistema de boletins

Este diretório descreve a arquitetura inicial acordada para o sistema. Os documentos são orientação para futuras tarefas de implementação; não indicam que essas capacidades já existam no código.

## Documentos

- [Arquitetura geral](arquitetura.md) — topologia, tecnologias e responsabilidades.
- [Estrutura do Django](estrutura-django.md) — apps, modelos e limites internos.
- [Fluxos e dados](fluxos-e-dados.md) — atores, cadastro de lotes, seleção e envio em alto nível.
- [Frontend](frontend.md) — Django templates, CSS vanilla, formulários e comportamento responsivo.
- [Processamento de PDFs](pdfs.md) — extração, separação, armazenamento, conferência e biblioteca.
- [Integração Neonize](integracao-neonize.md) — container, interface interna, pareamento e envio.
- [Autenticação e autorização](autenticacao-autorizacao.md) — contas, sessões, papéis e escopo por curso.
- [Testes](testes.md) — estratégia automatizada e dados de teste.
- [Implantação e operação](implantacao.md) — Docker Desktop/WSL2, Compose, Nginx, HTTPS e limitações do MVP.
- [Ambiente de desenvolvimento](ambiente-dev.md) — preparação Docker Compose e comandos Make implementados.
- [Decisões e pendências](decisoes.md) — resumo do acordado e assuntos intencionalmente adiados.
- [ADRs](adr/) — decisões arquiteturais difíceis de reverter e respectivas justificativas.

## Resumo executivo

O MVP será um monólito modular em **Django/Python**, com **PostgreSQL** como fonte oficial de dados e **pypdf** para extrair metadados e separar PDFs em duplas de páginas. A interface será feita com **Django templates, JavaScript vanilla e CSS vanilla**, sem SPA, Vite ou Pydantic no backend principal.

A integração WhatsApp usará **Neonize** em um container Python separado, com uma pequena interface **FastAPI/Pydantic** privada na rede Docker. A topologia também contém Nginx e PostgreSQL. Apenas o Nginx será publicado na LAN; o uso inicial é Docker Desktop com WSL2 em host Windows.

Não haverá Celery, Redis, OCR nem automação de backup no MVP. As importações serão síncronas e serializadas. O sistema não publicará PDFs aos professores até a revisão explícita do administrador.

## Estado e escopo

Estas decisões descrevem planejamento inicial. Detalhes de mensagens de erro, confirmação de leitura, idempotência, reenvio, retentativas e recuperação de resultados ambíguos serão definidos em especificações posteriores, antes de implementar esses comportamentos.
