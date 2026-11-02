# Arquitetura do sistema

## Estado deste documento

Esta arquitetura está implementada para autenticação, perfil, painel inicial, gestão de Professores e controles operacionais básicos do WhatsApp. Boletins, processamento de PDFs e envio de documentos continuam como trabalho futuro. As regras documentadas permanecem baseline para esses módulos.

## Objetivo e domínio

O sistema permite que o Administrador cadastre Professores e boletins em lote; o processamento extrai os dados acadêmicos, separa um PDF por aluno e mantém os documentos em armazenamento privado. Professores autorizados ou o Administrador selecionam um boletim disponibilizado, informam o telefone do Responsável e solicitam o envio pelo WhatsApp. Responsáveis não têm conta no MVP.

As regras atuais de revisão administrativa, autorização por Curso, disponibilização e arquivamento de versões continuam válidas. Consulte [fluxos e dados](flows-and-data.md) e [processamento de PDFs](pdf-processing.md).

## Tecnologias e responsabilidades

- **Frontend web:** React, TypeScript e Vite; Axios como cliente HTTP padrão e interceptors para preocupações comuns das requisições; Tailwind CSS; ESLint e Prettier. O gerenciador de pacotes é pnpm.
- **Testes frontend:** Vitest e React Testing Library.
- **API principal:** FastAPI com Pydantic para schemas, validação de entrada/saída e documentação OpenAPI.
- **Dados e identidade:** Django mantém ORM, migrations, Django Auth, permissões e Django Admin. O FastAPI é a API funcional do frontend; Django não renderiza páginas nem fornece rotas de produto. O Django Admin é uma exceção administrativa explícita.
- **Banco relacional:** PostgreSQL.
- **PDF:** pypdf para leitura e separação dos boletins no fluxo de cadastro.
- **WhatsApp:** Neonize é dependência da aplicação backend e possui um único client institucional iniciado no ciclo de vida FastAPI. Services usam a integração diretamente, sem serviço HTTP interno.
- **Entrada de desenvolvimento:** Nginx como ponto de entrada LAN; encaminha o frontend Vite e API/Django Admin ao serviço backend único.
- **Sem fila no MVP:** endpoints aguardam a operação Neonize. A integração serializa acesso à sessão única com lock; não há promessa de paralelismo.

Produção, HTTPS, hardening e topologia de produção ficam fora do escopo desta especificação de desenvolvimento e serão definidos futuramente.

## Estrutura do backend

```text
src/
  api/
    v1/
      <modulo>/
        endpoints.py
        services.py
        schemas.py
        config.py             # quando necessário
  integrations/neonize/     # client único, lifecycle, exceções e configuração
  entrypoints/asgi.py       # bootstrap Django e ASGI combinado
  core/                     # projeto/apps Django, modelos, migrations, admin e settings
  manage.py                 # conveniência para comandos Django
frontend/                   # aplicação React/TypeScript/Vite e configuração pnpm
```

Cada módulo de negócio separa endpoints, schemas e services, criando apenas os arquivos necessários. Configurações específicas ficam no módulo; configurações globais, modelos, migrations e Admin Django permanecem em `src/core`. A estrutura completa está em [estrutura do backend](backend-structure.md). `entrypoints/asgi.py` inicializa Django e compõe uma única aplicação ASGI.

## Desenvolvimento e rede

O navegador acessa o host pela LAN usando `http://<IP-do-host>:8088/`. O Nginx roteia a aplicação React/Vite e os prefixos da API/Admin para o backend ASGI único. O frontend usa URLs relativas para a API, evitando fixar IPs em seu bundle. Produção será tratada separadamente.

O Vite é executado em modo de desenvolvimento, com hot reload, atrás do Nginx. PostgreSQL e backend não publicam portas para a LAN; a porta PostgreSQL de desenvolvimento é acessível apenas em loopback do host.

## Autenticação e autorização

Django Auth é a fonte de usuários e permissões; não se introduz Keycloak nem uma identidade paralela. O frontend usa sessão Django em cookie `HttpOnly` e Axios envia credenciais para a mesma origem. Interceptors podem tratar erros comuns (por exemplo, sessão expirada), mas não são autoridade de segurança. FastAPI valida identidade e autorização no servidor usando middleware de sessão Django e proteção CSRF explícita; Django Admin é atendido pelo handler Django ASGI montado como fallback.

O Django Admin continua disponível para o Administrador. Essa rota administrativa Django não altera a decisão de que os endpoints funcionais da aplicação são FastAPI.

## Cadastro e envio de boletins

O cadastro de lotes permanece síncrono: o Administrador envia o PDF e aguarda a extração, separação e resposta da operação. Lotes válidos ficam pendentes de revisão até confirmação explícita.

No envio, o formulário fornece os dados acadêmicos necessários (Curso, Turma e aluno/nome do PDF) e o telefone do Responsável. FastAPI autentica e autoriza o usuário, consulta os dados e resolve o arquivo privado usando a mesma regra de caminho/nome usada no armazenamento. O cliente não escolhe um caminho arbitrário do filesystem. A regra detalhada de normalização, validação de componentes e tratamento de nomes ambíguos será definida durante a implementação.

O service de envios usa diretamente a integração Neonize para transmitir bytes do PDF e destinos autorizados. A resposta `200` significa que Neonize confirmou a operação; não significa entrega ou leitura. Falha ou timeout produz erro ou resultado incerto; não haverá retry automático, estado persistido ou consulta de status no MVP.

Rotas FastAPI que usam ORM síncrono executam operações em threadpool. A integração Neonize também executa o client síncrono fora do event loop e serializa operações com lock; requisições concorrentes aguardam a sua vez e o resultado, sem fila separada.

## Persistência de documentos

Metadados e relações ficam no PostgreSQL. PDFs ficam em armazenamento privado, fora de diretórios servidos pelo Nginx. O caminho é construído no servidor segundo uma convenção compartilhada entre cadastro e busca para envio. A convenção final e suas regras de validação/sanitização são assunto da implementação; o navegador nunca fornece um caminho absoluto ou relativo para ser aberto diretamente.

## Componentes em desenvolvimento

Topologia implementada em Compose: Nginx, frontend Vite, um serviço backend ASGI (FastAPI, Django Admin/ORM e Neonize) e PostgreSQL. O backend implementa pareamento por código, status e mensagem de teste; envio de boletins segue futuro. Há um processo/worker backend e uma sessão Neonize persistida em volume. A porta publicada pelo Nginx é `8088` por padrão; configuração adicional está em [ambiente de desenvolvimento](development-environment.md).

## Decisões adiadas

- Regra canônica de caminho, normalização de curso/turma/aluno, colisões e nomes homônimos.
- Timeouts numéricos, limites de PDF, mensagens de falha e tratamento exato de resultado ambíguo.
- Estratégia de fila durável, se o tempo de envio exigir desacoplar a resposta ou sobreviver a reinicializações.
- Produção, HTTPS, certificados, backup, monitoramento e políticas operacionais.
- Conjunto definitivo de módulos de API e apps Django conforme a modelagem de domínio detalhada.
