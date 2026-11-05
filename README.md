# Boletim

Aplicação para apoiar a entrega de boletins escolares, com contas, cursos, processamento de boletins e envio por WhatsApp. A documentação está em [`docs/`](docs/README.md).

## Ambiente de desenvolvimento

Requisitos: Docker com Docker Compose, GNU Make, `uv` e pnpm.

```sh
make install
make up
make health
```

O Compose inicia PostgreSQL, backend FastAPI, frontend Vite com hot reload e Nginx.
O frontend e backend são acessados pela mesma origem; a API usa PostgreSQL para
persistir os dados do sistema.

- Aplicação: `http://<IP-do-host>:8088/`; `/api/docs` abre o Swagger UI,
  `/api/openapi` serve o documento OpenAPI e `/api/v1/health` verifica o processo API.
- PostgreSQL: `localhost:5433`, acessível somente pela máquina host.
- Para publicar em um IP específico da LAN, configure `APP_WEB_SERVER` no
  `.env` (por exemplo, `APP_WEB_SERVER=192.168.100.90`) e acesse
  `http://192.168.100.90:8088/`. O padrão `0.0.0.0` publica em todas as interfaces.
  Permita a porta configurada em `NGINX_PORT` no firewall da rede local conforme
  necessário.

Este ambiente usa HTTP sem TLS: use somente para execução manual em uma LAN de
desenvolvimento confiável, sem dados sensíveis. Implantação e operação de produção
não fazem parte desta etapa.

Consulte [`docs/development-environment.md`](docs/development-environment.md) para configuração e comandos.
