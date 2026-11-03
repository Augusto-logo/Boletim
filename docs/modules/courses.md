# Módulo `courses`

## Estado

O catálogo administrativo de cursos está implementado. A integração dos cursos com lotes de boletins e atribuições de Professores está em implementação.

## Regras

- Cursos são cadastrados e mantidos por Administradores.
- O nome é armazenado com sua capitalização de exibição, removendo espaços externos e colapsando sequências de espaços.
- Para unicidade e futura associação com o texto extraído de PDFs, a comparação ignora maiúsculas/minúsculas e espaços excedentes (`Teste` e `teste` correspondem).
- Variações ortográficas (`Teste` e `Testes`) são nomes diferentes; não há correspondência aproximada nem aliases.
- Editar o nome preserva o ID do curso. Relações futuras devem usar esse ID.

## Endpoints implementados

- `POST /api/v1/courses`: cria curso, somente Administrador; nome duplicado retorna `409`.
- `GET /api/v1/courses`: lista cursos, somente Administrador.
- `GET /api/v1/courses/{course_id}`: consulta curso, somente Administrador.
- `PATCH /api/v1/courses/{course_id}`: altera nome, mantendo o ID; conflito de nome retorna `409`.
- `DELETE /api/v1/courses/{course_id}`: exclui curso, somente Administrador. A exclusão em cascata com boletins e contagem de vínculos será completada junto da migração dos boletins para FK.
