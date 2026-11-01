# Boletim

Aplicação para apoiar a entrega de boletins escolares. A arquitetura e os fluxos
implementados estão documentados em [`docs/`](docs/README.md).

## Ambiente de desenvolvimento

Requisitos: Docker com Docker Compose, GNU Make, `uv` e pnpm.

```sh
make generate_env
make install
make up
make migrate
make collectstatic
make bootstrap
make health
```

O Compose inicia PostgreSQL, Django Admin, API FastAPI, frontend Vite com hot reload,
adaptador de saúde Neonize e Nginx. O frontend e os endpoints da API são acessados
pela mesma origem; `/api/` encaminha ao FastAPI e `/core/` ao Django.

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

O adaptador informa quando seu processo está online e se há sessão configurada.
O pareamento real e o envio via Neonize ainda não estão implementados.
