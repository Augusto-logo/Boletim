# Autenticação e autorização

## Estado

O backend implementa autenticação local por formulário OAuth2 Password e JWT Bearer, com sessões revogáveis e cookie HttpOnly para renovação. O frontend consome o contrato `/auth/token`, `/auth/refresh`, `/auth/logout` e `/accounts/profile/me`.

## Escopo implementado

- Contas locais, sem cadastro público, de dois tipos: **Superusuário** (único, indicado por `is_super_user`) e **Usuário** (servidor). Ver ADR [0012](adr/0012-single-role-with-super-user.md).
- A conta Superusuária inicial é criada por `make -C backend create_super_user`.
- O Superusuário cria e gerencia contas de Usuários; não há cadastro público.
- Senhas são armazenadas com hash Argon2 e nunca retornadas pela API.
- Tokens JWT Bearer têm validade de 15 minutos e estão vinculados a uma sessão persistida. A credencial de renovação fica em cookie HttpOnly, SameSite=Lax e limitado às rotas de autenticação. A sessão pode ser renovada até 24 horas após o login, sem deslizamento do prazo.
- `POST /auth/token` recebe o formulário OAuth2 e `remember_me`. Quando marcado, o cookie expira no máximo em 24 horas. Desmarcado, é um cookie de sessão do navegador. `POST /auth/refresh` rotaciona a credencial e emite um novo token de acesso. `POST /auth/logout` revoga somente a sessão vinculada ao cookie atual.
- Tokens associados a sessões revogadas deixam de autorizar requisições imediatamente. Contas desativadas também são bloqueadas.
- Contas novas e contas que recebem uma senha redefinida pelo Superusuário precisam definir uma senha própria, com pelo menos 9 caracteres, em `POST /accounts/profile/set-password`. Até então, somente a consulta do próprio perfil, a definição de senha e as operações de sessão são permitidas. O Superusuário inicial é isento.
- A assinatura JWT requer `JWT_SECRET_KEY`.
- As rotas de gerenciamento de usuários exigem token válido do Superusuário (`require_super_user`).
- Cada conta consulta e altera o próprio perfil; o username do Superusuário é imutável.
- A autorização de envio é plana: qualquer conta autenticada consulta e envia boletins de qualquer Curso, sem atribuição por Curso ou turma. Escrita de Cursos, upload/exclusão de lotes e boletins e o período letivo corrente são exclusivos do Superusuário.

## Controles adicionais implementados

- Expirar a sessão após 30 minutos sem atividade ou ao completar 24 horas desde o login, o que ocorrer primeiro. A mesma política vale com ou sem `remember_me`. Cada chamada autenticada bem-sucedida a uma operação do produto conta como atividade; digitação, movimento do mouse, renovação automática do token e consultas em segundo plano não contam.
- Limitar tentativas falhas de login por combinação de username normalizado e endereço IP confiável: 5 falhas em 15 minutos iniciam um bloqueio fixo de 15 minutos. Tentativas durante o bloqueio retornam HTTP 429 e informam o tempo restante, sem prolongar o prazo; ao terminar, a contagem começa novamente. A falha que inicia o bloqueio também informa a espera. Um login bem-sucedido limpa a contagem. A substituição da senha de uma conta descarta os bloqueios daquele username em todos os IPs. Os valores são configuráveis e nenhuma resposta revela se a conta existe.
- Quando o Superusuário redefine a senha de uma conta, revoga todas as sessões dessa conta. O logout continua revoga apenas a sessão do navegador atual. Não haverá ferramenta administrativa para revogar sessões manualmente, em massa ou por conta.

## Identidade institucional

LDAP/AD/SSO não foram configuradas. Uma integração institucional poderá ser avaliada.
