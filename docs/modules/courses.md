# Módulo `courses`

## Estado

O catálogo de cursos, o vínculo canônico dos lotes e a exclusão com contagem e limpeza estão implementados. Não há atribuição de cursos a contas.

## Regras

- Cursos são cadastrados e mantidos pelo Superusuário; a leitura é aberta a contas autenticadas.
- O nome é armazenado com sua capitalização de exibição, removendo espaços externos e colapsando sequências de espaços.
- Para unicidade e associação com o texto extraído de PDFs, a comparação ignora maiúsculas/minúsculas e espaços excedentes (`Teste` e `teste` correspondem).
- Variações ortográficas (`Teste` e `Testes`) são nomes diferentes; não há correspondência aproximada nem aliases.
- Editar o nome preserva o ID do curso. Relações usam esse ID; lotes existentes continuam exibindo o nome atual.

## Endpoints implementados

- `POST /api/v1/courses`: cria curso, somente Superusuário; nome duplicado retorna `409`.
- `GET /api/v1/courses`: lista cursos, para qualquer conta autenticada.
- `GET /api/v1/courses/{course_id}`: consulta curso, para qualquer conta autenticada.
- `PATCH /api/v1/courses/{course_id}`: altera nome, mantendo o ID, somente Superusuário; conflito de nome retorna `409`.
- `DELETE /api/v1/courses/{course_id}`: remove cursos, lotes, boletins e arquivos, somente Superusuário; retorna contagens iniciais, removidas e restantes. Em falhas parciais, mantém o curso quando ainda houver dependências e inclui a descrição dos erros.

Na tela de boletins, o Superusuário pode cadastrar, renomear e excluir Cursos em uma modal. A confirmação de exclusão informa a quantidade de lotes e boletins afetados e avisa que os PDFs associados também serão removidos. Resultados parciais permanecem explícitos e podem ser tentados novamente.
