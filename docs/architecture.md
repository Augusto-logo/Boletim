# Arquitetura do sistema

## Estado deste documento

Esta arquitetura foi implementada para os fluxos de conta existentes. A área de autenticação, perfil, painel inicial e gestão de Professores está funcional em React/FastAPI/Django-core. Os módulos de boletins, processamento de PDFs e envio WhatsApp continuam como trabalho futuro, sem fluxos fictícios na interface. As regras de negócio documentadas permanecem baseline para esses módulos.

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
- **WhatsApp:** Neonize em adaptador Python privado com interface HTTP FastAPI/Pydantic própria. Neonize é uma biblioteca, não um servidor HTTP pronto.
- **Entrada de desenvolvimento:** Nginx como ponto de entrada LAN; encaminha o frontend Vite, a API FastAPI e a rota administrativa Django para seus serviços correspondentes.
- **Sem Celery/Redis no MVP:** o endpoint aguarda a conclusão da chamada de envio do Neonize e só então responde. O adaptador pode serializar operações da sessão única; não há promessa de paralelismo.

Produção, HTTPS, hardening e topologia de produção ficam fora do escopo desta especificação de desenvolvimento e serão definidos futuramente.

## Estrutura conceitual

```text
src/
  api/
    v1/
      <modulo>/
        endpoints.py
        service.py
        schemas.py
        ...                 # demais arquivos próprios da API
  core/                     # projeto/apps Django, modelos, migrations, admin e settings
  manage.py                 # conveniência para comandos Django
frontend/                   # aplicação React/TypeScript/Vite e configuração pnpm
```

Dentro de `src/api/v1`, cada módulo da API mantém endpoints, serviços de aplicação, schemas Pydantic e arquivos relacionados à camada FastAPI. Modelos, configurações, migrations e regras de administração Django ficam sob `src/core`. O `manage.py` pode ficar em `src/`.

## Desenvolvimento e rede

O navegador acessa o host pela LAN usando `http://<IP-do-host>:<porta>/`. O Nginx recebe esse tráfego e roteia a aplicação React/Vite e os prefixos da API. O frontend usa URLs relativas para a API, evitando fixar IPs em seu bundle. `localhost` não é o endereço de acesso definido para este fluxo; produção será tratada separadamente.

O Vite é executado em modo de desenvolvimento, com hot reload, atrás do Nginx. Os serviços internos não precisam ser publicados diretamente para outros dispositivos da LAN. Portas e configuração exatas serão decididas na implementação.

## Autenticação e autorização

Django Auth é a fonte de usuários e permissões; não se introduz Keycloak nem uma identidade paralela. O frontend usa sessão Django em cookie `HttpOnly` e Axios envia credenciais para a mesma origem. Interceptors podem tratar erros comuns (por exemplo, sessão expirada), mas não são autoridade de segurança. FastAPI valida identidade e autorização no servidor para cada operação, consultando a sessão/permissões Django. O contrato exato de integração/cookie/CSRF deve ser implementado e testado; não se assume que o middleware Django opere automaticamente dentro do FastAPI.

O Django Admin continua disponível para o Administrador. Essa rota administrativa Django não altera a decisão de que os endpoints funcionais da aplicação são FastAPI.

## Cadastro e envio de boletins

O cadastro de lotes permanece síncrono: o Administrador envia o PDF e aguarda a extração, separação e resposta da operação. Lotes válidos ficam pendentes de revisão até confirmação explícita.

No envio, o formulário fornece os dados acadêmicos necessários (Curso, Turma e aluno/nome do PDF) e o telefone do Responsável. FastAPI autentica e autoriza o usuário, consulta os dados e resolve o arquivo privado usando a mesma regra de caminho/nome usada no armazenamento. O cliente não escolhe um caminho arbitrário do filesystem. A regra detalhada de normalização, validação de componentes e tratamento de nomes ambíguos será definida durante a implementação.

FastAPI encaminha os bytes do PDF e os destinos autorizados ao adaptador HTTP privado de Neonize. A resposta `200` ao professor significa que o adaptador/Neonize confirmou sucesso na operação de envio; não significa entrega ou leitura pelo destinatário. Falha ou timeout antes de confirmação produz erro ou resultado incerto; não haverá retry automático no MVP. O professor poderá verificar manualmente. Não haverá tabela de estado de envio, idempotência persistida ou consulta de status no MVP.

As rotas FastAPI podem ser `async`, mas isso só evita bloquear o event loop quando as operações de I/O usam interfaces assíncronas ou são executadas fora dele. A integração Neonize precisa respeitar esse requisito. Requisições de vários professores podem coexistir; a sessão única Neonize pode serializar os envios e não há garantia de execução paralela nem prazo de conclusão.

## Persistência de documentos

Metadados e relações ficam no PostgreSQL. PDFs ficam em armazenamento privado, fora de diretórios servidos pelo Nginx. O caminho é construído no servidor segundo uma convenção compartilhada entre cadastro e busca para envio. A convenção final e suas regras de validação/sanitização são assunto da implementação; o navegador nunca fornece um caminho absoluto ou relativo para ser aberto diretamente.

## Componentes em desenvolvimento

Topologia implementada em Compose: Nginx, frontend Vite, API FastAPI, Django Admin/ORM, PostgreSQL e um serviço isolado de saúde do adaptador Neonize. O serviço informa `process_online`, `session_configured` e `session_connected`; a última permanece explicitamente `false`, pois biblioteca, pareamento e envio ainda não existem. A porta publicada pelo Nginx é `8088` por padrão; configuração adicional está em [ambiente de desenvolvimento](development-environment.md).

## Decisões adiadas

- Detalhes de integração FastAPI/Django Auth e compartilhamento de sessão/cookie.
- Regra canônica de caminho, normalização de curso/turma/aluno, colisões e nomes homônimos.
- Timeouts numéricos, limites de PDF, mensagens de falha e tratamento exato de resultado ambíguo.
- Estratégia de fila/worker, se o tempo de envio exigir desacoplar a resposta ou sobreviver a reinicializações.
- Produção, HTTPS, certificados, backup, monitoramento e políticas operacionais.
- Conjunto definitivo de módulos de API e apps Django conforme a modelagem de domínio detalhada.
