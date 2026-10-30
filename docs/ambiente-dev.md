# Ambiente de desenvolvimento

## Requisitos

- Docker Engine/Desktop com Docker Compose v2.
- GNU Make.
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
bootstrap do administrador Dev e verificação de saúde. Não executa testes.

Serviços e endereços padrão:

| Serviço | Acesso padrão | Observação |
|---|---|---|
| Aplicação via Nginx | `http://localhost:8088/` | Nginx é publicado nas interfaces do host para acesso LAN. |
| Django Admin | `http://localhost:8088/admin/` | Usuário `admin`, senha `admin` na primeira preparação. |
| PostgreSQL | `localhost:5433` | Publicado somente em loopback; não acessível diretamente pela LAN. |
| Django/Gunicorn | Interno ao Compose | Não publica uma porta do host. |

Para abrir pela LAN, obtenha o IP local do host e acesse
`http://<IP-do-host>:8088/`. O firewall do host/rede pode precisar permitir TCP
na porta configurada em `NGINX_PORT`. Não configure encaminhamento da porta para
a Internet. O ambiente usa HTTP sem TLS e credenciais Dev públicas; restrinja o
uso a uma LAN de desenvolvimento confiável e não utilize dados reais/sensíveis.

## Comandos Make

| Comando | Ação |
|---|---|
| `make help` | Lista comandos. |
| `make generate_env` | Cria `.env` a partir de `.env.example`; não sobrescreve arquivo existente. |
| `make install` | Constrói a imagem e instala dependências dentro dela. |
| `make up` | Inicia os containers e aguarda ficarem saudáveis. |
| `make migrate` | Aplica migrações Django. |
| `make collectstatic` | Coleta os estáticos no volume compartilhado com Nginx. |
| `make bootstrap` | Cria o superuser inicial Dev, caso ainda não exista. |
| `make health` | Verifica Nginx→Django, endpoint Django/banco e PostgreSQL. |
| `make test` | Executa testes unitários Django, independentemente da preparação. |
| `make prepare` | Executa preparação completa sem testes. |
| `make status` | Mostra os containers. |
| `make logs` | Acompanha logs. Use `Ctrl+C` para sair. |
| `make down` | Para/remove containers; preserva volumes de dados. |

O administrador padrão só é criado se ainda não houver superuser. Rodar o
bootstrap novamente não redefine a senha. Para trocar a senha, use o Django Admin
ou `docker compose -f compose.yaml -f compose.dev.yaml exec web python
/app/src/manage.py changepassword admin`.

## Variáveis

Edite `.env` (não versionado) para mudar os valores locais:

- `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`: configuração Django Dev. O padrão
  `*` aceita o IP/nome do host na LAN e só deve ser usado neste ambiente local.
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`: banco e credenciais.
- `POSTGRES_HOST_PORT`: porta do PostgreSQL no loopback do host (padrão `5433`).
- `NGINX_PORT`: porta HTTP publicada em todas as interfaces (padrão `8088`).
- `NGINX_CLIENT_MAX_BODY_SIZE`, `NGINX_PROXY_READ_TIMEOUT`: limite de upload e
  timeout do proxy (padrões provisórios `20m` e `60s`, configuráveis até medir
  lotes reais).
- `BOOTSTRAP_ADMIN_USERNAME`, `BOOTSTRAP_ADMIN_PASSWORD`: credenciais iniciais,
  com padrão Dev deliberadamente fraco `admin` / `admin`.

As credenciais do exemplo são inseguras e exclusivamente para desenvolvimento.
Não use estes valores em produção. Produção, HTTPS e certificado interno da
universidade ainda não estão configurados. O endpoint `/health/` retorna JSON e
verifica uma consulta ao banco; Nginx também tem healthcheck próprio.
