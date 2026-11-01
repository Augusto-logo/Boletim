# Ambiente de desenvolvimento

## Requisitos

- Docker Engine/Desktop com Docker Compose v2.
- GNU Make.
- `uv` para trabalhar localmente com dependências Python (opcional se usar apenas Docker).
- Para dispositivos na LAN: conectividade com o host e liberação da porta HTTP no firewall local.

O Make é a interface recomendada no WSL/Linux. No Windows, execute os comandos em
um terminal WSL com integração Docker habilitada.

## Preparação

Na raiz do repositório, crie sua configuração local e prepare os serviços:

```sh
make generate_env
make prepare
```

`make prepare` executa, nesta ordem: build das imagens (incluindo dependências),
inicialização e espera pelos healthchecks, migrações, coleta dos estáticos,
bootstrap do Administrador inicial e verificação de saúde. Não executa testes.

Serviços e endereços padrão:

| Serviço | Acesso padrão | Observação |
|---|---|---|
| Aplicação via Nginx | `http://localhost:8088/` | Nginx é publicado nas interfaces do host para acesso LAN. |
| Django Admin complementar | `http://localhost:8088/admin/` | Disponível para a conta Administrador superusuária; uso cotidiano previsto pela área operacional da aplicação. |
| PostgreSQL | `localhost:5433` | Publicado somente em loopback; não acessível diretamente pela LAN. |
| Django/Gunicorn | Interno ao Compose | Não publica uma porta do host. |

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
| `make generate_env` | Cria `.env` a partir de `.env.example`; não sobrescreve arquivo existente. |
| `make install` | Constrói a imagem; instala as dependências travadas em `uv.lock`. |
| `make sync` | Sincroniza dependências Python locais do `pyproject.toml`/`uv.lock` com `uv`. |
| `make up` | Inicia os containers e aguarda ficarem saudáveis. |
| `make migrate` | Aplica migrações Django. |
| `make collectstatic` | Coleta os estáticos no volume compartilhado com Nginx. |
| `make bootstrap` | Cria o Administrador inicial, caso ainda não exista. |
| `make health` | Verifica Nginx→Django, endpoint Django/banco e PostgreSQL. |
| `make test` | Executa testes unitários Django, independentemente da preparação. |
| `make test-local` | Executa a mesma suíte localmente via `uv run`. |
| `make lint` | Executa `ruff check` e valida formatação sem alterar arquivos. |
| `make format` | Corrige lint automaticamente e formata arquivos Python em `src/`. |
| `make hooks` | Instala o hook pre-commit neste clone Git. Execute uma vez por clone. |
| `make check` | Executa lint, verificação de formatação e testes locais. |
| `make prepare` | Executa preparação completa sem testes. |
| `make status` | Mostra os containers. |
| `make logs` | Acompanha logs. Use `Ctrl+C` para sair. |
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
  Defina uma senha com pelo menos quatro caracteres antes de executar `make prepare`.

O ambiente de desenvolvimento usa HTTP sem TLS. Não use dados reais ou sensíveis
aqui. Produção, HTTPS e certificado interno da universidade ainda não estão
configurados. O endpoint `/health/` retorna JSON e
verifica uma consulta ao banco; Nginx também tem healthcheck próprio.

## Dependências Python

As dependências e configurações de ferramentas estão em `pyproject.toml`; as
versões resolvidas ficam registradas em `uv.lock`. Para sincronizar o ambiente
Python local, use `uv sync`; para executar os testes localmente, `uv run pytest`.
Ruff e pre-commit estão no grupo de dependências de desenvolvimento. Após
`uv sync`, execute `make hooks` uma vez para instalar o hook Git. Ele roda Ruff
lint e formatação antes de cada commit e pode ajustar automaticamente o código;
se algum arquivo for alterado pelo hook, revise e adicione novamente as mudanças.
O frontend atual usa templates, CSS e JavaScript sem etapa de build ou gerenciador
Node; `pnpm` será considerado quando houver dependências/build de frontend.
