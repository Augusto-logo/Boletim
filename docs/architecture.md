# Arquitetura geral

## Objetivo

Permitir que o Administrador cadastre professores e boletins em lote; que o sistema extraia curso, turma, período e nomes, separe cada boletim individual em duas páginas e armazene os dados; e que Professores autorizados ou o Administrador selecionem um boletim disponibilizado e solicitem seu envio pelo WhatsApp ao Responsável e ao telefone de cópia associado ao solicitante.

Responsáveis não têm conta ou painel no MVP: são destinatários. A interface de professores funciona em navegadores desktop e mobile dentro da LAN.

## Decisões principais

- Aplicação principal: monólito modular **Django / Python**.
- Persistência de dados relacionais: **PostgreSQL**.
- Documentos: arquivos em volume privado persistente, organizados por curso/ano/período/turma e com nome físico `<UUID>.<nome-do-aluno>.pdf`.
- PDFs: **pypdf**, sem OCR no MVP.
- Interface: **Django templates + JavaScript vanilla + CSS vanilla**.
- WhatsApp: **Neonize**, executado em container separado; interface privada do adaptador feita com **FastAPI e Pydantic**.
- Entrada web: **Nginx**, único serviço publicado na LAN, servindo HTTPS e encaminhando para Gunicorn/Django.
- Execução inicial: **Docker Compose**, Docker Desktop e WSL2 no host Windows.
- Sem Celery, Redis, Vite, frontend SPA, Pydantic no backend Django, OCR ou backups automatizados no MVP.

## Topologia

```text
Navegador desktop/mobile na LAN
              │ HTTPS
              ▼
        ┌────────────┐       volume static
        │   Nginx    │◄──────────────────────┐
        │ TLS / proxy│                       │
        └─────┬──────┘                       │
              │ rede Docker interna          │
              ▼                              │
        ┌────────────┐     ┌──────────────┐   │
        │ Django     │────►│ PostgreSQL   │   │
        │ Gunicorn   │     │ Metadata     │   │
        └──┬─────┬───┘     └──────────────┘   │
           │     │                            │
           │     └── Private PDF volume       │
           │                                  │
           │ Internal HTTP: bytes + recipients│
           ▼                                  │
   ┌─────────────────┐                       │
   │ FastAPI adapter  │                       │
   │ Neonize          │── Internet ──► WhatsApp
   └────────┬────────┘
            └── Private session volume
```

Containers propostos: `nginx`, `web` (Django/Gunicorn), `db` (PostgreSQL) e `whatsapp` (FastAPI/Neonize). O Nginx é o único com porta publicada no host. Banco e adaptador não publicam portas. Os volumes de banco, PDFs, estáticos coletados e sessão WhatsApp têm finalidades e permissões separadas.

## Responsabilidades

### Nginx

- Ponto de entrada para a LAN.
- Termina HTTPS e encaminha requisições para Django/Gunicorn.
- Serve arquivos estáticos coletados do Django.
- Aplica limites de request body e timeouts compatíveis com uma importação síncrona; os valores concretos serão configurados e medidos durante a implementação.
- Não serve diretórios de documentos escolares.

### Django / Gunicorn

- Templates web, autenticação, sessão, CSRF, autorização e áreas operacionais próprias de Professor e Administrador.
- Área do Administrador para gestão diária de Professores, atribuições de curso, boletins e configurações; Django Admin permanece ferramenta complementar para o superusuário.
- Área do Professor para selecionar e solicitar envio de boletins disponibilizados e não arquivados dos cursos atribuídos. Administrador também pode iniciar envios globais.
- Recepção e validação do PDF, extração, separação, metadados e revisão de lotes.
- Persistência de dados no PostgreSQL e PDFs no volume privado.
- Endpoints JSON internos da mesma origem para alimentar selects e busca, protegidos pela sessão e pelas permissões.
- Pré-visualização/download autenticado dos PDFs.
- Registros de solicitações e resultados de entrega.
- Chamada da interface privada do container Neonize.

### PostgreSQL

Fonte oficial para contas, atribuições de curso, cursos, turmas, alunos, lotes, versões, estados, destinos, solicitações e resultados de envio. JSON no navegador é apenas uma representação de leitura derivada do banco.

### Volume de PDFs

Armazena somente arquivos fora de diretórios públicos. A estrutura lógica/física inicial é `curso/ano/período/turma/<UUID>.<nome-sanitizado>.pdf`. O UUID previne colisão; o nome entregue ao WhatsApp omite o UUID. Não usar matrícula. Toda leitura passa por autorização no Django.

### Adaptador WhatsApp

Processo Python independente que mantém uma única sessão Neonize. Expõe somente uma interface FastAPI na rede Docker interna, valida requests com modelos Pydantic e envia documentos recebidos do Django. Não acessa PostgreSQL nem monta o volume de PDFs.

## Forma de comunicação e execução

- Navegador ⇄ Nginx ⇄ Django: HTTPS na LAN; Django templates são servidos na mesma origem.
- Django ⇄ PostgreSQL: rede interna Compose.
- Django ⇄ adaptador Neonize: HTTP privado na rede Compose, com segredo entre serviços. O pedido inclui bytes do PDF e destinos já validados; não inclui caminho arbitrário de arquivo.
- Adaptador Neonize ⇄ WhatsApp: conexão de saída à Internet.
- Upload e processamento do PDF: síncronos e um por vez no MVP. A interface impede outra submissão enquanto aguarda a resposta.
- Envio: síncrono no MVP; serializado pela sessão única do Neonize. Os resultados e as regras de timeout/retentativa serão detalhados em uma especificação posterior.

## Tecnologias avaliadas e não escolhidas para o MVP

- **FastAPI como backend principal:** não escolhido; Django fornece a integração mais direta de páginas, sessões, usuários e administração. FastAPI é usado apenas na interface interna do adaptador WhatsApp.
- **Pydantic no backend Django:** não é necessário enquanto Django Forms/validação nativa e templates servirem o frontend. Pydantic valida a interface do processo Neonize.
- **Node.js/`whatsapp-web.js`:** não será usado. A biblioteca escolhida é Neonize, em Python.
- **Vite/React/Expo:** não usados para o formulário web simples.
- **Celery/Redis:** adiados; o volume esperado é baixo e o usuário prefere aguardar as operações síncronas.
- **OCR:** adiado até que um PDF escaneado se torne requisito.
- **Object storage:** desnecessário no host único inicial; reavaliar se topologia ou volume crescer.

## Referências técnicas

- [Django authentication](https://docs.djangoproject.com/en/6.0/topics/auth/default/), [templates](https://docs.djangoproject.com/en/6.0/topics/templates/) e [static files](https://docs.djangoproject.com/en/6.0/howto/static-files/)
- [FastAPI](https://fastapi.tiangolo.com/) e [Pydantic](https://docs.pydantic.dev/)
- [pypdf](https://pypdf.readthedocs.io/en/stable/) e [extração de texto](https://pypdf.readthedocs.io/en/stable/user/extract-text.html)
- [Neonize](https://github.com/krypton-byte/neonize)
- [Docker Compose em produção](https://docs.docker.com/compose/how-tos/production/) e [ordem/prontidão](https://docs.docker.com/compose/how-tos/startup-order/)
