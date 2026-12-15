# Execução manual do projeto

## Escopo

Nesta etapa, o projeto é executado manualmente no ambiente de desenvolvimento. Implantação e operação de produção não serão implementadas neste momento.

## Ambiente

O Compose de desenvolvimento executa PostgreSQL, backend FastAPI, frontend React/Vite e Nginx. O Nginx publica a interface na rede local e encaminha as chamadas da API ao backend. PDFs e dados do banco usam volumes persistentes.

Para iniciar o ambiente, configurar o `.env` e usar os comandos descritos em [development-environment.md](development-environment.md). Migrações e criação da conta Superusuária são operações manuais descritas em [database-migrations.md](database-migrations.md).

O ambiente de desenvolvimento usa HTTP. O backend não é publicado diretamente no host; o tráfego de API e interface passa pelo Nginx.

## Upload de PDFs

O Nginx aceita até 25 MB por requisição (`NGINX_CLIENT_MAX_BODY_SIZE=25m`) para acomodar o overhead multipart de um PDF de até 20 MB. O limite de 20 MB é validado para o arquivo pelo backend; os limites de 20 arquivos e 200 MB são aplicados à seleção no frontend. Cada PDF usa uma requisição independente e o cliente mantém no máximo três uploads simultâneos.

O processamento de cada lote é síncrono. `NGINX_PROXY_READ_TIMEOUT` tem padrão de `600s` para permitir o processamento dos PDFs maiores usados na apresentação; o valor pode ser sobrescrito pelo ambiente. O cliente permanece aguardando a resposta final do endpoint até o processamento e a persistência terminarem.
