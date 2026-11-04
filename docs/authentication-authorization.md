# Autenticação e autorização

## Estado

O backend implementa autenticação local por formulário OAuth2 Password e JWT Bearer, além de autorização de Administrador nas rotas administrativas e autorização por curso nas operações de boletins. O frontend ainda usa o contrato anterior de sessão/cookie e não foi atualizado para consumir este mecanismo.

## Escopo implementado

- Contas locais, sem cadastro público, com os tipos `administrator` e `professor`.
- A conta Superusuária inicial é criada por `make -C backend create_super_user`.
- Administradores podem criar e gerenciar usuários dos dois tipos; não há cadastro público.
- Senhas são armazenadas com hash Argon2 e nunca retornadas pela API.
- Tokens JWT Bearer têm validade de 15 minutos; não há sessão persistida nem refresh. Contas desativadas são bloqueadas mesmo com token ainda válido.
- A assinatura JWT requer `JWT_SECRET_KEY`; o valor de desenvolvimento do Compose não deve ser usado fora desse ambiente.
- As rotas de gerenciamento de usuários exigem token válido de Administrador.
- Usuários consultam e alteram o próprio perfil; Administradores também alteram perfil de outras contas. O username do Superusuário é imutável.
- Professores só consultam e enviam boletins de cursos atribuídos. Administradores podem operar em qualquer curso.

## Requisitos futuros

- A primeira autenticação de uma conta exigirá a troca da credencial inicial.
- Sessões terão expiração por inatividade e proteção adequada contra requisições forjadas, se o mecanismo de sessão for adotado.

## Identidade institucional

LDAP/AD/SSO não faz parte do MVP. Uma integração institucional poderá ser avaliada quando houver requisitos, documentação e ambiente de validação.

Proteção contra tentativas repetidas, revogação geral antecipada de tokens, troca obrigatória da credencial inicial e auditoria permanecem pendentes. O bloqueio de tokens de uma conta desativada não representa revogação geral: depende do estado atual dessa conta no banco.
