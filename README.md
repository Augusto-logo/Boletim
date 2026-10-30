# Boletim

Aplicação para apoiar a entrega de boletins escolares. A arquitetura atual planejada
está documentada em [`docs/`](docs/README.md). O conteúdo legado em `old/` não faz
parte da implementação atual.

## Ambiente de desenvolvimento

Requisitos: Docker com Docker Compose e GNU Make.

```sh
cp .env.example .env
make prepare
```

O comando constrói a imagem Django, inicia PostgreSQL, Django/Gunicorn e Nginx,
aplica migrações, coleta arquivos estáticos, cria o administrador inicial se ainda
não existir e verifica a saúde dos serviços. Não executa os testes.

- Aplicação: `http://localhost:8088/` (painel Django Admin em `/admin/`).
- Administrador inicial Dev: `admin` / `admin`.
- PostgreSQL: `localhost:5433`, acessível somente pela máquina host.
- Para acesso pela LAN, use `http://<IP-do-host>:8088/` e permita a porta 8088 no
  firewall da rede local conforme necessário.

As credenciais padrão são exclusivamente para desenvolvimento e não devem ser
reutilizadas em produção. Este ambiente usa HTTP sem TLS: use somente em uma LAN
de desenvolvimento confiável, sem dados sensíveis. HTTPS/certificados e
configuração Prod ainda não estão implementados.

Consulte [`docs/ambiente-dev.md`](docs/ambiente-dev.md) para configuração e comandos.
