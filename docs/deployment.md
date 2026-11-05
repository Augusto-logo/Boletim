# Execução manual do projeto

## Escopo

Nesta etapa, o projeto é executado manualmente no ambiente de desenvolvimento. Implantação e operação de produção não serão implementadas neste momento.

## Ambiente

O Compose de desenvolvimento executa PostgreSQL, backend FastAPI, frontend React/Vite e Nginx. O Nginx publica a interface na rede local e encaminha as chamadas da API ao backend. PDFs e dados do banco usam volumes persistentes.

Para iniciar o ambiente, configurar o `.env` e usar os comandos descritos em [development-environment.md](development-environment.md). Migrações e criação da conta Superusuária são operações manuais descritas em [database-migrations.md](database-migrations.md).

O ambiente de desenvolvimento usa HTTP. Não encaminhe sua porta para a Internet nem use esse ambiente para dados reais ou sensíveis.
