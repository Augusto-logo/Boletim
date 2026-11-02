# ADR 0006: Migrações Alembic aplicadas manualmente

- **Status:** Aceito
- **Data:** 2026-11-02

## Contexto

O backend adotou SQLModel com SQLAlchemy assíncrono e PostgreSQL, mas não tinha estratégia para controlar a evolução do schema. Criar tabelas implicitamente durante o startup esconderia mudanças de banco dentro da inicialização da API.

## Decisão

Usar Alembic com metadata SQLModel para versionar o schema. Revisões são criadas e inspecionadas por comandos Make e aplicadas manualmente; a API não executa migrations no startup.

## Consequências

- Operações e exemplos comuns estão documentados em `docs/database-migrations.md`.
- Ambientes devem aplicar migrations antes de usar rotas que dependem do schema.
- Revisões geradas automaticamente precisam ser revisadas antes da aplicação.
- Cada mudança futura de persistência deve incluir uma nova revisão versionada.
