# Módulo `courses`

## Estado

O catálogo administrativo de cursos, a atribuição de cursos a Professores, o vínculo canônico dos lotes e a exclusão com contagem e limpeza estão implementados.

## Regras

- Cursos são cadastrados e mantidos por Administradores.
- O nome é armazenado com sua capitalização de exibição, removendo espaços externos e colapsando sequências de espaços.
- Para unicidade e associação com o texto extraído de PDFs, a comparação ignora maiúsculas/minúsculas e espaços excedentes (`Teste` e `teste` correspondem).
- Variações ortográficas (`Teste` e `Testes`) são nomes diferentes; não há correspondência aproximada nem aliases.
- Editar o nome preserva o ID do curso. Relações usam esse ID; lotes existentes continuam exibindo o nome atual.
- A tabela de atribuições de usuários e cursos referencia ambos por FK e só aceita Professores e cursos existentes.

## Endpoints implementados

- `POST /api/v1/courses`: cria curso, somente Administrador; nome duplicado retorna `409`.
- `GET /api/v1/courses`: lista cursos, somente Administrador.
- `GET /api/v1/courses/{course_id}`: consulta curso, somente Administrador.
- `PATCH /api/v1/courses/{course_id}`: altera nome, mantendo o ID; conflito de nome retorna `409`.
- `DELETE /api/v1/courses/{course_id}`: remove cursos, lotes, boletins, vínculos e arquivos, somente Administrador; retorna contagens iniciais, removidas e restantes. Em falhas parciais, mantém o curso quando ainda houver dependências e inclui a descrição dos erros.

Na tela de boletins, Administradores podem cadastrar, renomear e excluir Cursos em uma modal. A confirmação de exclusão informa a quantidade de lotes e boletins afetados e avisa que vínculos com Professores e PDFs também serão removidos. Resultados parciais permanecem explícitos e podem ser tentados novamente.

As rotas administrativas de contas aceitam `course_ids` na criação e atualização de Professores e retornam os IDs atribuídos. A omissão do campo preserva as atribuições na atualização; uma lista vazia remove todas. A listagem e o envio de boletins verificam essas atribuições no backend.
