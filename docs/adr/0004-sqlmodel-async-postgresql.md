# ADR 0004: SQLModel e conexão assíncrona com PostgreSQL

- **Status:** Aceito
- **Data:** 2026-11-02

## Contexto

O backend conecta ao PostgreSQL definido no Compose, implementa modelos de produto e usa migrations Alembic aplicadas manualmente. A escolha da ORM permanece SQLModel com SQLAlchemy assíncrono.

## Decisão

Adotar SQLModel como ORM padrão do backend, usando a engine assíncrona do SQLAlchemy com o driver asyncpg. A conexão é configurada por `DATABASE_URL`, verificada no startup com retries limitados e liberada no shutdown. A verificação de saúde executa uma consulta mínima e não revela detalhes de falha.

## Consequências

- O backend usa SQLModel/SQLAlchemy para a persistência futura e mantém operações de banco não bloqueantes.
- Configuração ausente ou conexão indisponível impede o startup; no Compose, o backend aguarda o banco ficar saudável.
- Esta decisão não define schema, modelos de domínio nem estratégia de migrations.
