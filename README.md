# Boletim

Aplicação para apoiar a entrega de boletins escolares. A arquitetura atual planejada
está documentada em [`docs/`](docs/README.md). O conteúdo legado em `old/` não faz
parte da implementação atual.

## Ambiente de desenvolvimento

Requisitos para os serviços: Docker com Docker Compose e GNU Make. Para executar
o backend/testes diretamente no host e instalar os hooks, instale também
[`uv`](https://docs.astral.sh/uv/) e Git.

```sh
make generate_env
make hooks
make prepare
```

O comando constrói a imagem Django, inicia PostgreSQL, Django/Gunicorn e Nginx,
aplica migrações, coleta arquivos estáticos, cria o administrador inicial se ainda
não existir e verifica a saúde dos serviços. Não executa os testes.

- Aplicação: `http://localhost:8088/` (área operacional; Django Admin complementar em `/admin/`).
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
