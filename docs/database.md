# Modelo de dados

Este diagrama representa as tabelas criadas pelas migrations Alembic atuais. Os PDFs são armazenados em volume privado; o banco guarda a chave interna do arquivo, não seu conteúdo.

```mermaid
erDiagram
    USERS ||--o{ AUTH_SESSIONS : "possui"
    COURSES ||--o{ REPORT_CARD_BATCHES : "agrupa"
    REPORT_CARD_BATCHES ||--o{ REPORT_CARDS : "origina"

    USERS {
        int id PK
        string name
        string username UK
        string password_hash
        boolean is_super_user
        boolean is_first_password_changed
        boolean is_deleted
    }

    AUTH_SESSIONS {
        string id PK
        int user_id FK
        string refresh_token_hash UK
        datetime created_at
        datetime expires_at
        datetime last_activity_at
        datetime revoked_at
        boolean remember_me
    }

    AUTH_LOGIN_THROTTLES {
        string key_hash PK
        string username_hash
        int failed_attempts
        datetime window_started_at
        datetime blocked_until
    }

    COURSES {
        int id PK
        string name
        string normalized_name UK
    }

    REPORT_CARD_BATCHES {
        int id PK
        int course_id FK
        string class_name
        int academic_year
        int academic_term
    }

    REPORT_CARDS {
        int id PK
        int batch_id FK
        string student_name
        string display_name
        string storage_key UK
    }

    CURRENT_ACADEMIC_PERIOD {
        int id PK
        int academic_year
        int academic_term
    }

    AUDIT_EVENTS {
        bigint id PK
        datetime occurred_at
        int actor_user_id "snapshot sem FK"
        string actor_username
        string actor_display_name
        string action
        string target_type
        string target_id
        string target_label
        string result
        json metadata
    }
```

## Relações e restrições

- Um Usuário pode possuir várias sessões; cada sessão pertence a um Usuário. A chave estrangeira `auth_sessions.user_id` usa `ON DELETE CASCADE`.
- Um Curso pode agrupar vários lotes. Cada lote pertence a um Curso; a exclusão do Curso remove lotes e, em cascata, seus boletins.
- Um lote pode conter vários boletins individuais. Cada boletim pertence a um lote e é excluído com ele.
- `auth_login_throttles` guarda contadores temporários indexados por hashes de username/IP. Não há relação por chave estrangeira com `users`.
- `current_academic_period` é uma configuração singleton: `id` deve ser 1, o ano positivo e o período 1, 2 ou 3.
- `audit_events` é append-only. `actor_user_id` é um snapshot sem FK, para preservar o histórico após exclusão da conta. O banco restringe `result` a `success`, `failure` ou `uncertain` e impede `UPDATE`/`DELETE` por trigger.
- A identidade de um lote é única por Curso, turma, ano e período. Ano deve ser positivo e período deve estar entre 1 e 3.
- `users.username` é único sem distinção entre maiúsculas/minúsculas; há no máximo um Superusuário. Cursos têm nome normalizado único; nomes de exibição de boletins são únicos dentro do lote.
- Não existe coluna de senha do PDF. A senha de abertura é derivada do ano e período do lote; os bytes dos PDFs ficam no volume privado, e `report_cards.storage_key` identifica o arquivo.

As definições completas de colunas, índices e constraints estão em `backend/migrations/versions/0001_initial_schema.py` e `0002_audit_events.py`.
