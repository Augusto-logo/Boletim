# Ambiente de desenvolvimento

> O ambiente Compose abaixo executa React/Vite, backend ASGI combinado (FastAPI, Django Admin e Neonize), PostgreSQL e Nginx.

## Requisitos

- Docker Engine/Desktop com Docker Compose v2.
- GNU Make.
- `uv`, Node.js e pnpm para trabalhar localmente e executar verificações.
- Para dispositivos na LAN: conectividade com o host e liberação da porta HTTP no firewall local.

O Make é a interface recomendada no WSL/Linux. No Windows, execute os comandos em
um terminal WSL com integração Docker habilitada.

## Preparação

Na raiz do repositório, crie sua configuração local e prepare os serviços:

```sh
make install
make up
make migrate
make bootstrap
make health
```

As tarefas estão separadas: construir imagens, subir serviços, aplicar migrações,
criar o Administrador e verificar conectividade. `make test` e `make check` executam
testes e verificações, respectivamente.

Serviços e endereços padrão:

| Serviço | Acesso padrão | Observação |
|---|---|---|
| Aplicação via Nginx | `http://<IP-do-host>:8088/` | Frontend React servido pelo Vite com hot reload. |
| API | `http://<IP-do-host>:8088/api/` | Encaminhada ao FastAPI. |
| Swagger | `http://<IP-do-host>:8088/api/docs` | Acessível na LAN; rotas protegidas usam a sessão por cookie após login. |
| Schema OpenAPI | `http://<IP-do-host>:8088/api/openapi.json` | Documento JSON consumido pelo Swagger. |
| Django Admin | `http://<IP-do-host>:8088/core/admin/` | Disponível para a conta Administrador. |
| PostgreSQL | `localhost:5433` | Publicado somente em loopback; não acessível diretamente pela LAN. |
| Backend e Vite | Interno ao Compose | Um serviço backend atende API e Django Admin; serviços internos não publicam portas. |

Para publicar o Nginx em um IP específico da LAN, defina `DJANGO_WEB_SERVER` em
`.env` com o IP da interface do host (por exemplo, `DJANGO_WEB_SERVER=192.168.100.90`).
Com a porta padrão, acesse `http://192.168.100.90:8088/`; a porta pode ser alterada
em `NGINX_PORT`. O valor `0.0.0.0` publica em todas as interfaces e permite também
o acesso por `localhost`. O IP configurado precisa estar atribuído ao host antes
de iniciar os containers. O firewall do host/rede pode precisar permitir TCP na
porta configurada. Não configure encaminhamento da porta para a Internet. O
ambiente usa HTTP sem TLS; restrinja o uso a uma LAN de desenvolvimento confiável
e não utilize dados reais/sensíveis.

## Comandos Make

| Comando | Ação |
|---|---|
| `make help` | Lista comandos. |
| `make install` | Constrói as imagens com dependências travadas em `backend/uv.lock` e `frontend/pnpm-lock.yaml`. |
| `make up` | Inicia os containers e aguarda ficarem saudáveis. |
| `make migrate` | Aplica migrações Django. |
| `make collectstatic` | Coleta arquivos estáticos do Django Admin. |
| `make bootstrap` | Cria o Administrador inicial, caso ainda não exista. |
| `make health` | Verifica PostgreSQL, backend e roteamento pelo Nginx. |
| `make test` | Executa testes do frontend e backend. |
| `make check` | Executa lint, typecheck e testes das duas aplicações. |
| `make down` | Para/remove containers; preserva volumes de dados. |

O Administrador só é criado se ainda não houver conta Administrador. Rodar o
bootstrap novamente não redefine a senha. Para trocar a senha, use o fluxo de
alteração da própria conta na aplicação; o Django Admin continua disponível como
ferramenta complementar. A primeira autenticação exige a troca da senha inicial.

## Variáveis

Edite `.env` (não versionado) para mudar os valores locais:

- `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`: configuração Django Dev. O padrão
  `*` aceita o IP/nome do host na LAN e só deve ser usado neste ambiente local.
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`: banco e credenciais.
- `POSTGRES_HOST_PORT`: porta do PostgreSQL no loopback do host (padrão `5433`).
- `DJANGO_WEB_SERVER`: IP do host onde a porta do Nginx será publicada (padrão
  `0.0.0.0`, todas as interfaces; informe o IP da LAN para limitar a publicação).
- `NGINX_PORT`: porta HTTP publicada no IP definido em `DJANGO_WEB_SERVER`
  (padrão `8088`).
- `NGINX_CLIENT_MAX_BODY_SIZE`, `NGINX_PROXY_READ_TIMEOUT`: limite de upload e
  timeout do proxy (padrões provisórios `20m` e `60s`, configuráveis até medir
  lotes reais).
- `BOOTSTRAP_ADMIN_USERNAME`, `BOOTSTRAP_ADMIN_PASSWORD`: credenciais iniciais.
Defina uma senha com pelo menos quatro caracteres antes de executar `make bootstrap`.

O ambiente de desenvolvimento usa HTTP sem TLS. Não use dados reais ou sensíveis
aqui. Produção, HTTPS e certificado interno da universidade ainda não estão
configurados. O endpoint `/health/` retorna JSON e
verifica uma consulta ao banco; Nginx também tem healthcheck próprio.

## Dependências

As dependências Python e frontend são travadas em `backend/uv.lock` e
`frontend/pnpm-lock.yaml`; Neonize é fixado em `backend/pyproject.toml`.
Use os Makefiles específicos para executar lint, typecheck e testes locais. Para
parear, cadastre antes o telefone E.164 no perfil do Administrador, abra `/api/docs`,
autentique-se como Administrador e solicite o código. No WhatsApp do telefone, abra
**Aparelhos conectados → Conectar aparelho → Conectar com número de telefone** e
informe o código. Depois consulte o status e, se o número corresponder, acione a
mensagem de teste com `{ "confirm": true }`. Não compartilhe o `.env` nem o código de pareamento.
