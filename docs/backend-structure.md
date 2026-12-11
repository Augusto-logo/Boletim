# Estrutura do backend

Este documento define a organização da aplicação FastAPI. O backend contém composição, documentação OpenAPI, healthchecks, persistência de contas e autenticação. O módulo WhatsApp usa uma integração isolada com Neonize. O módulo `audit` mantém a trilha append-only de eventos de gestão e envio.

## Árvore de referência

```text
backend/
├── src/
│   ├── entrypoints/
│   │   └── asgi.py
│   ├── api/v1/
│   │   ├── app.py
│   │   ├── application.py
│   │   ├── routes.py
│   │   ├── middleware/
│   │   └── system/
│   │       ├── endpoints.py
│   │       ├── schemas.py
│   │       └── services.py
│   ├── integrations/
│   │   └── neonize/             # cliente e eventos da biblioteca Neonize
│   ├── whatsapp/                # pareamento, estado e envio de mensagens
│   ├── accounts/                # usuários, autenticação e autorização
│   ├── audit/                   # eventos append-only, consulta e sanitização
│   └── core/                    # configuração compartilhada e conexão com o banco
└── tests/
```

Os módulos seguem o mesmo padrão, criando apenas os arquivos que utilizarem.

## Responsabilidade dos arquivos e camadas

- **`entrypoints/asgi.py`** é o ponto de entrada do servidor ASGI e exporta a aplicação pronta. Não declara endpoints nem regras de negócio.
- **`api/v1/app.py`** expõe a aplicação para importadores e servidores; não espalha composição, rotas ou inicialização.
- **`api/v1/application.py`** compõe FastAPI e configura ciclo de vida, middlewares e routers.
- **`api/v1/routes.py`** registra routers da API; não declara endpoints nem lógica.
- **`api/v1/middleware/`** contém exclusivamente middlewares HTTP, separados por responsabilidade quando forem necessários.
- **`api/v1/system/`** contém endpoints e schemas transversais, como documentação, health e, futuramente, operações de sistema. Serviços correspondentes ficam em `services.py` quando houver lógica de aplicação.
- **`<modulo>/endpoints.py`** declara endpoints, dependências HTTP e conexão com o service apropriado.
- **`<modulo>/schemas.py`** define modelos Pydantic e validações da fronteira de entrada/saída.
- **`<modulo>/services.py`** contém lógica de aplicação do módulo, incluindo coordenação de ORM ou integrações, sem depender de `Request`, `Response` ou roteamento. O serviço de auditoria também compõe consultas paginadas e filtros de eventos.
- **`<modulo>/config.py`** guarda constantes, enums e mensagens específicas do módulo, quando necessárias. Configuração compartilhada pertence a `core/`.
- **`integrations/<nome>/`** encapsula bibliotecas externas e seus detalhes técnicos. O módulo consumidor usa a integração por meio de seu service.
- **`core/`** contém configuração compartilhada e infraestrutura transversal, incluindo a engine SQLModel/SQLAlchemy.
- **`tests/`** cobre composição da aplicação, endpoints e, conforme módulos forem adicionados, schemas, services e integrações.

## Fluxo e limites

```text
HTTP -> endpoint -> service -> ORM / integration
        schema valida a fronteira
```

1. Endpoints não implementam regras de negócio nem acessam diretamente ORM ou integrações.
2. Schemas não consultam banco ou serviços externos.
3. Services recebem dados/dependências explícitos e não importam endpoints, routers ou schemas HTTP.
4. Operações bloqueantes não devem executar no event loop.
5. Transações devem ficar no service que coordena a operação atômica.

## Aplicação

- FastAPI é servida como aplicação ASGI por um único processo/worker.
- Swagger UI fica em `/api/docs`; o documento OpenAPI fica em `/api/openapi`.
- `/api/v1/health` informa somente que o processo HTTP responde e aparece no OpenAPI; não verifica banco ou outros serviços. Os healthchecks do Docker consultam essa mesma rota.
- A API de produto é organizada sob `/api/v1`; as operações WhatsApp ficam em `/api/v1/whatsapp`.
- A conexão assíncrona com PostgreSQL é validada no startup; migrations Alembic são aplicadas manualmente, nunca no startup.
- `/api/v1/health-db` verifica conectividade do banco, independentemente do health HTTP `/api/v1/health`.
- A URL obrigatória é `DATABASE_URL`; a inicialização realiza até cinco tentativas com intervalo de um segundo e falha se a conexão não puder ser estabelecida.
- O Neonize é inicializado no lifespan e seus arquivos SQLite ficam em `WHATSAPP_SESSION_DIR` (padrão `/data/whatsapp`), em volume persistente dedicado. A aplicação deve usar uma única instância/worker para a conta institucional.

## Uso por agentes

Antes de alterar o backend, consulte este documento. Ao adicionar um módulo, mantenha o fluxo `endpoint -> service`, contratos HTTP em `schemas.py` e inicialização centralizada na composição da aplicação. Atualize testes e documentação quando uma fronteira arquitetural mudar.

## Qualidade do código Python

- **Ruff** aplica lint (`B`, `E`, `F`, `I`, `UP`) e formatação; as ferramentas de desenvolvimento são gerenciadas pelo `uv` em `backend/`.
- **Mypy** roda em modo estrito sobre `src/` e `tests/`.
- **Grype** verifica vulnerabilidades conhecidas nas dependências do backend (`uv.lock`) e do frontend (`pnpm-lock.yaml`), além das imagens Docker locais quando existirem; a configuração fica em `.grype.yaml` e o comando em `scripts/grype-scan.sh`.
- O pre-commit cobre todo o repositório: hooks de arquivos gerais (YAML/JSON/TOML, segredos, linhas em branco), Ruff, Mypy, pytest e Grype no backend; Prettier, ESLint, TypeScript, Vitest e Grype no frontend. Cada hook recebe todos os arquivos da sua área, não apenas os staged.
- A verificação completa fica em `make check` (raiz), que executa lint, conferência de formatação, Mypy e pytest do backend e, em seguida, lint, Prettier, TypeScript e Vitest do frontend.
- Comandos individuais no backend: `make -C backend format`, `lint`, `format-check`, `typecheck` e `test`. No frontend: `make -C frontend format`, `lint`, `typecheck` e `test`. Vulnerabilidades: `scripts/grype-scan.sh backend`, `frontend` ou `containers`.
