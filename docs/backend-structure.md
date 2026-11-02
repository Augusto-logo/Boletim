# Estrutura do backend

Este documento define a organização obrigatória dos módulos de negócio do backend. Aplica-se aos módulos existentes e aos que forem adicionados. Cada módulo cria somente os arquivos que utiliza, sem misturar responsabilidades distintas em um arquivo.

## Árvore de referência

```text
backend/src/
├── entrypoints/
│   └── asgi.py
├── api/v1/
│   ├── app.py
│   ├── application.py
│   ├── routes.py
│   ├── middleware/
│   │   ├── django_session.py
│   │   └── csrf.py
│   ├── system/
│   │   ├── endpoints.py
│   │   ├── schemas.py
│   │   └── services.py
│   ├── auth/
│   │   ├── dependencies.py
│   │   ├── endpoints.py
│   │   ├── schemas.py
│   │   └── services.py
│   ├── admin/
│   │   ├── dependencies.py
│   │   ├── endpoints.py
│   │   ├── schemas.py
│   │   └── services.py
│   └── whatsapp/
│       ├── config.py
│       ├── endpoints.py
│       ├── schemas.py
│       └── services.py
├── integrations/neonize/
│   ├── client.py
│   ├── config.py
│   ├── exceptions.py
│   └── lifecycle.py
└── core/
    ├── config/                      # settings, URLs e bootstrap/config Django
    └── accounts/                    # modelos, migrations, Django Admin e regras Django
```

## Responsabilidade de cada camada

- **`entrypoints/asgi.py`** define ambiente e settings Django, executa `django.setup()` uma vez e publica a aplicação ASGI composta. Não contém endpoints nem regras de negócio.
- **`api/v1/app.py`** expõe a aplicação para importadores e servidores ASGI. A composição pertence a `application.py`.
- **`api/v1/application.py`** cria FastAPI, registra middleware e routers, integra o Django ASGI sob `/core/` e inicia/encerra recursos compartilhados via lifespan.
- **`api/v1/routes.py`** inclui os routers de módulos; não define endpoints nem lógica.
- **`api/v1/middleware/`** guarda apenas middlewares HTTP, separados por preocupação, por exemplo sessão Django e CSRF.
- **`api/v1/system/`** possui rotas e serviços técnicos, como Swagger, health e token CSRF.
- **`<modulo>/endpoints.py`** declara rotas, parâmetros HTTP, dependências, response models e conversão de resultado/erro. Encaminha a operação para o service.
- **`<modulo>/schemas.py`** contém schemas Pydantic de request/response, restrições, sanitizações e validações da fronteira HTTP. Exemplo: `Field(pattern=r"^\+[1-9]\d{7,14}$")`.
- **`<modulo>/services.py`** contém lógica de aplicação: coordenação de ORM, transações e integrações. Services não conhecem `Request`/`Response` nem roteamento; recebem dados/dependências explícitos e retornam dados ou levantam erros de domínio/aplicação.
- **`<modulo>/config.py`** contém constantes, enums, mensagens e configurações específicas do módulo. Configuração global do Django/ambiente fica em `core/config/settings.py`.
- **`<modulo>/dependencies.py`** contém dependências FastAPI próprias do módulo, como resolver Administrador autenticado.
- **`core/<app>/`** contém elementos Django: modelos, migrations, `apps.py`, `admin.py` e, quando apropriado, services Django. Não contém schemas Pydantic.
- **`integrations/<nome>/`** encapsula bibliotecas externas, ciclo de vida, chamadas bloqueantes e exceções técnicas. Services chamam a integração; endpoints não a importam.
- **`tests/`** espelha os limites: schemas/services, endpoints HTTP, integração com fake client/gateway e testes Django.

## Regras de fluxo

```text
HTTP -> endpoint -> service -> ORM / integration
                   schemas validam a fronteira ↑
```

1. Endpoint não implementa regra de negócio nem acessa ORM/integração diretamente.
2. Schema não consulta banco ou serviços externos.
3. Service não importa endpoint, router ou schema; dados validados são passados como valores ou tipos independentes de FastAPI.
4. ORM síncrono é executado fora do event loop, por threadpool/adaptador async-to-sync testado.
5. Transações ficam no service que coordena uma operação atômica de banco.
6. Helpers ficam no módulo proprietário ou num componente compartilhado com responsabilidade clara.

## ASGI combinado e Neonize

FastAPI é a aplicação ASGI principal. Suas rotas registradas têm precedência; a aplicação ASGI Django fica como fallback para caminhos não reconhecidos, incluindo `/core/admin/`. O Django Admin continua usando seu middleware Django no handler ASGI. `get_asgi_application()` inicializa Django antes de módulos de API importarem modelos.

O lifespan cria um único `NeonizeRuntime`, expõe a instância em `app.state` e a encerra no shutdown. A execução usa um processo/worker e uma réplica backend. O client Neonize é síncrono: operações executam no threadpool e um `asyncio.Lock` serializa status/pareamento/teste/reset e futuro envio. Não há fila separada; cada request espera sua vez e resultado.

A sessão Neonize fica no volume `neonize_session`, acessível somente ao serviço backend. Não há token nem endpoint HTTP privado de adaptador. A autorização administrativa permanece por sessão, papel e CSRF. O código de pareamento pendente vive em memória; após reinício pode ser solicitado novamente. A sessão já pareada continua persistida.

## Uso por agentes

Antes de alterar o backend, consulte este documento. Ao adicionar um módulo, mantenha `endpoint -> service`, contratos HTTP em `schemas.py` e arquivos separados para inicialização, middlewares, configuração e integrações. Atualize testes e documentação quando uma fronteira arquitetural mudar.
