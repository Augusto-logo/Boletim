# Autenticação e autorização

## Estado

Autenticação e autorização não estão implementadas. Os itens abaixo são requisitos funcionais futuros, sem escolha de framework ou mecanismo técnico nesta etapa.

## Requisitos funcionais

- Contas locais, sem cadastro público, com os papéis Administrador e Professor.
- Uma única conta Administrador deve ser provisionada por procedimento controlado.
- O Administrador poderá criar e gerenciar contas de Professores.
- A primeira autenticação de uma conta exigirá a troca da credencial inicial.
- Senhas nunca serão armazenadas em texto claro; o mecanismo de armazenamento seguro será definido na implementação.
- Sessões terão expiração por inatividade e proteção adequada contra requisições forjadas.
- Todas as operações protegidas validarão conta ativa, papel e autorização no servidor.
- Professores poderão consultar apenas cursos atribuídos e boletins disponibilizados e não arquivados.
- O Administrador poderá operar sobre boletins disponibilizados e não arquivados de qualquer curso.

## Identidade institucional

LDAP/AD/SSO não faz parte do MVP. Uma integração institucional poderá ser avaliada quando houver requisitos, documentação e ambiente de validação.

Detalhes de cookies, sessões, hash de credenciais, proteção contra tentativas repetidas e mecanismo de autorização permanecem pendentes para a implementação do módulo de contas.
