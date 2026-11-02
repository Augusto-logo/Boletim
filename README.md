# Boletim

Aplicação para apoiar a entrega de boletins escolares. A arquitetura e os fluxos
implementados estão documentados em [`docs/`](docs/README.md).

## Ambiente de desenvolvimento

Requisitos: Docker com Docker Compose, GNU Make, `uv` e pnpm.

```sh
make install
make up
make migrate
make collectstatic
make bootstrap
make health
```

O Compose inicia PostgreSQL, um backend ASGI (FastAPI, Django Admin e Neonize),
frontend Vite com hot reload e Nginx. O frontend, API e Admin são acessados pela
mesma origem; `/api/` e `/core/` são atendidos pelo mesmo backend.

- Aplicação: `http://<IP-do-host>:8088/`; `/api/docs` abre o Swagger e
  `/core/admin/` abre o Django Admin.
- Configure `BOOTSTRAP_ADMIN_USERNAME` e `BOOTSTRAP_ADMIN_PASSWORD` no arquivo `.env`; o bootstrap exige uma senha com pelo menos quatro caracteres.
- PostgreSQL: `localhost:5433`, acessível somente pela máquina host.
- Para publicar em um IP específico da LAN, configure `DJANGO_WEB_SERVER` no
  `.env` (por exemplo, `DJANGO_WEB_SERVER=192.168.100.90`) e acesse
  `http://192.168.100.90:8088/`. O padrão `0.0.0.0` publica em todas as interfaces.
  Permita a porta configurada em `NGINX_PORT` no firewall da rede local conforme
  necessário.

Este ambiente usa HTTP sem TLS: use somente em uma LAN de desenvolvimento confiável,
sem dados sensíveis. HTTPS/certificados e configuração de produção ainda não estão
implementados.

Consulte [`docs/development-environment.md`](docs/development-environment.md) para configuração e comandos.

O backend permite solicitar código de pareamento, consultar a conexão e enviar uma
mensagem de teste ao número institucional do Administrador pelo Swagger (`/api/docs`).
O envio dos boletins PDF via Neonize ainda não está implementado.
