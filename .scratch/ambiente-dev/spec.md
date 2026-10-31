# Preparação do ambiente de desenvolvimento

## Objetivo

Estabelecer a base executável do projeto com Django, PostgreSQL e Nginx em Docker Compose, incluindo verificações de saúde e comandos Make para preparar e testar o ambiente.

## Escopo

- Criar o esqueleto mínimo do projeto Django, servido por Gunicorn.
- Criar uma configuração Compose base e um override exclusivo para Dev.
- Executar PostgreSQL, Django e Nginx em containers com healthchecks.
- Disponibilizar a aplicação na rede local pela porta HTTP do Nginx.
- Publicar PostgreSQL apenas em `localhost` no host, com porta configurável.
- Preparar migrações e criar um superuser de desenvolvimento `admin`/`admin` se ainda não existir.
- Criar alvos Make individuais para instalação/build, inicialização, migrações, bootstrap, saúde e testes unitários; criar um alvo composto de preparação que não execute testes.
- Documentar uso, configuração e limitações do ambiente Dev.

## Fora de escopo

- Configuração de produção, HTTPS/certificados ou publicação pública.
- Serviço WhatsApp/Neonize.
- Alterações ou dependências sobre o conteúdo de `old/`.
- Publicação do PostgreSQL ou Django diretamente na LAN.

## Critérios de aceite

- `docker compose` com a configuração Dev inicia os três serviços.
- Nginx encaminha HTTP para Django e a aplicação responde tanto pela máquina host quanto pela LAN.
- PostgreSQL aceita conexão pela porta publicada somente em loopback do host.
- Healthchecks e alvo Make de saúde verificam PostgreSQL, Django e Nginx.
- Alvo de testes executa a suíte unitária do Django separadamente.
- Alvo de preparação constrói imagens, inicia os serviços, aplica migrações, cria o administrador condicionalmente e verifica saúde, sem executar testes.
- `.env.example` documenta variáveis e valores de desenvolvimento; `.env` e segredos não entram no controle de versão/imagens.
- Execuções repetidas do bootstrap não redefinem credenciais já existentes.
