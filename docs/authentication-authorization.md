# Autenticação e autorização

## Estado

O backend implementa autenticação local por formulário OAuth2 Password e JWT Bearer, com sessões revogáveis e cookie HttpOnly para renovação. O frontend consome o contrato `/auth/token`, `/auth/refresh`, `/auth/logout` e `/accounts/profile/me`.

## Escopo implementado

- Contas locais, sem cadastro público, com os tipos `administrator` e `professor`.
- A conta Superusuária inicial é criada por `make -C backend create_super_user`.
- Administradores podem criar e gerenciar usuários dos dois tipos; não há cadastro público.
- Senhas são armazenadas com hash Argon2 e nunca retornadas pela API.
- Tokens JWT Bearer têm validade de 15 minutos e estão vinculados a uma sessão persistida. A credencial de renovação fica em cookie HttpOnly, SameSite=Lax e limitado às rotas de autenticação; a sessão pode ser renovada até 24 horas após o login, sem deslizamento do prazo.
- `POST /auth/token` recebe o formulário OAuth2 e `remember_me`. Quando marcado, o cookie expira no máximo em 24 horas; desmarcado, é um cookie de sessão do navegador. `POST /auth/refresh` rotaciona a credencial e emite um novo token de acesso. `POST /auth/logout` revoga somente a sessão vinculada ao cookie atual.
- Tokens associados a sessões revogadas deixam de autorizar requisições imediatamente. Contas desativadas também são bloqueadas.
- Contas novas e contas que recebem uma senha redefinida por Administrador precisam definir uma senha própria, com pelo menos 9 caracteres, em `POST /accounts/profile/set-password`. Até então, somente a consulta do próprio perfil, a definição de senha e as operações de sessão são permitidas. O Superusuário inicial é isento.
- A assinatura JWT requer `JWT_SECRET_KEY`; o valor de desenvolvimento do Compose não deve ser usado fora desse ambiente.
- As rotas de gerenciamento de usuários exigem token válido de Administrador.
- Usuários consultam e alteram o próprio perfil; Administradores também alteram perfil de outras contas. O username do Superusuário é imutável.
- Professores só consultam e enviam boletins de cursos atribuídos. Administradores podem operar em qualquer curso.

## Requisitos futuros

- Implementar expiração da sessão por inatividade.
- Implementar limitação de tentativas de autenticação.
- Implementar revogação antecipada geral das sessões; o logout atual revoga somente a sessão do navegador atual.

## Identidade institucional

LDAP/AD/SSO não faz parte do MVP. Uma integração institucional poderá ser avaliada quando houver requisitos, documentação e ambiente de validação.

Não haverá auditoria persistente nesta versão.
