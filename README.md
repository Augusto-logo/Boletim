# Boletim

Aplicação para apoiar a entrega de boletins escolares, com contas, cursos, processamento de boletins e envio por WhatsApp. A documentação está em [`docs/`](docs/README.md).

## Ambiente de desenvolvimento

### Requisitos

- [Docker Desktop](https://docs.docker.com/get-docker/) com [Docker Compose v2](https://docs.docker.com/compose/install/).
- [Git](https://git-scm.com/downloads).
- [GNU Make](https://www.gnu.org/software/make/).
- [Python](https://www.python.org/downloads/) 3.12+ (o `uv` pode gerenciar a versão usada pelo backend).
- [uv](https://docs.astral.sh/uv/getting-started/installation/).
- [Node.js](https://nodejs.org/) LTS (Vite 7 exige Node 20.19+ ou 22.12+).
- [pnpm](https://pnpm.io/installation/).

### Instalação

1. Clone o repositório e entre no diretório:

   ```sh
   git clone <URL-do-repositório> boletim
   cd boletim
   ```

2. Crie o arquivo `.env` a partir do exemplo (não sobrescreve um `.env` existente):

   ```sh
   make generate_env
   ```

3. Gere uma chave JWT aleatória e coloque o resultado em `JWT_SECRET_KEY` no `.env`:

   ```sh
   openssl rand -hex 32
   ```

   O Compose recusa iniciar o backend sem esse valor; não use uma chave previsível ou compartilhada.

4. Construa as imagens dos serviços:

   ```sh
   make install
   ```

   Executa `docker compose build`: constrói a imagem do backend (Python 3.12 com dependências via `uv`), a do frontend (Node com `pnpm`) e baixa as imagens de PostgreSQL e Nginx. Na primeira execução pode demorar alguns minutos.

5. Faça a configuração inicial do ambiente:

   ```sh
   make setup
   ```

   O comando inicia os serviços e aguarda os healthchecks, aplica as migrações pendentes do banco e cria o superusuário inicial (`admin` / `admin`). Troque a senha inicial após o primeiro acesso.

6. Verifique a saúde do ambiente:

   ```sh
   make health
   ```

   Lista o estado dos containers e valida, de dentro deles, o endpoint `/api/v1/health` do backend e o roteamento do Nginx para a API e para o frontend.

Depois que `make setup` tiver sido executado com sucesso uma vez, inicie o ambiente nas próximas vezes com `make up`. Esse comando apenas sobe os serviços e aguarda os healthchecks; não reaplica migrações nem tenta criar novamente o superusuário.

Para parar os containers preservando os volumes, use `make down`. Para testes e verificações de qualidade, use `make test` e `make check`; `pre-commit install` habilita as mesmas verificações a cada commit (veja [Ambiente de desenvolvimento](docs/development-environment.md)).

### O que o Compose inicia

O Compose sobe quatro serviços: **PostgreSQL** (persistência), **backend FastAPI** (API HTTP), **frontend React/Vite** com hot reload e **Nginx**, que publica tudo em uma única origem — o navegador acessa apenas a porta 8088, e o Nginx encaminha `/` para o frontend e `/api/` para o backend. O PostgreSQL persiste os dados do sistema (contas, cursos, boletins).

- Aplicação: `http://<IP-do-host>:8088/`; `/api/docs` abre o Swagger UI.
- PostgreSQL: `localhost:5433`, acessível somente pela máquina host.
- Para publicar em um IP específico da LAN, configure `APP_WEB_SERVER` no
  `.env` (por exemplo, `APP_WEB_SERVER=192.168.100.90`) e acesse
  `http://192.168.100.90:8088/`. O padrão `0.0.0.0` publica em todas as interfaces.
  Permita a porta configurada em `NGINX_PORT` no firewall da rede local conforme necessário.

Consulte [`docs/development-environment.md`](docs/development-environment.md) para configuração e comandos.
