# Módulo `accounts`

## Estado

O módulo implementa contas locais, autenticação Bearer, perfil e gerenciamento de Usuários pelo Superusuário. Existem apenas dois tipos de conta: **Superusuário** e **Usuário**. O envio de boletins é autorizado de forma plana, sem atribuições por Curso. Contas podem ser desativadas para suspensão reversível ou excluídas permanentemente. As ações administrativas sobre contas são registradas na auditoria append-only.

## Objetivo

Gerenciar identidades locais e o tipo de conta. O módulo define quem pode entrar e solicitar operações; não é dono dos dados acadêmicos nem dos boletins. Ver ADR [0012](../adr/0012-single-role-with-super-user.md).

## Tipos de conta e capacidades

### Superusuário

- Existe uma única conta, provisionada pelo comando `make -C backend create_super_user`.
- `is_super_user` é a única fonte de verdade do tipo; não existe campo `role`.
- O Superusuário não pode ser removido ou desativado; seu username é imutável pela API, podendo atualizar nome e senha.
- Gerencia contas de Usuários e configurações institucionais. Pode desativar, reativar ou excluir permanentemente contas elegíveis.
- Pode executar todas as operações sobre cursos, boletins e WhatsApp.
- Pode alterar sua própria credencial após concluir a troca inicial; recuperação exige procedimento operacional autorizado.

### Usuário

- Conta de servidor criada pelo Superusuário.
- Consulta e envia qualquer boletim disponível no período corrente, sem restrição por Curso ou turma.
- Depois de definir a senha inicial, pode editar o próprio nome e username e trocar a própria senha pela tela “Meu perfil”.
- Não cria contas nem altera configurações institucionais, como o período letivo corrente.

## Identidade e perfis

- Autenticação local sem cadastro público; eventual integração institucional é futura.
- Username é obrigatório e único sem distinção entre maiúsculas e minúsculas entre as contas existentes. Desativar uma conta mantém o username reservado; excluí-la permanentemente libera-o para reutilização.
- O modelo contém `id`, `name` opcional, `username`, hash de senha, indicador `is_super_user` e estado de exclusão lógica `is_deleted`. Não há telefone nem atribuições de Curso.
- Perfil possui nome opcional; espaços externos são removidos e um nome vazio limpa o campo. Cada conta atualiza os próprios campos. O username do Superusuário permanece imutável.
- A senha nunca é retornada pela API. Contas novas e contas que recebem uma senha redefinida pelo Superusuário precisam definir uma senha própria antes de acessar as demais funções; a troca da senha própria exige senha atual, exceto na definição inicial, e exige ao menos 9 caracteres.

## Credenciais e autorização

- Senhas nunca são armazenadas em texto claro; são armazenadas com hash Argon2.
- O login usa formulário OAuth2 Password e emite JWT Bearer com validade de 15 minutos vinculado a uma sessão persistida, renovável por cookie HttpOnly por até 24 horas. O logout revoga a sessão atual.
- As rotas de gerenciamento de usuários (`/api/v1/accounts/users/*`) exigem token válido do Superusuário (`require_super_user`); consulta e edição do perfil próprio requerem autenticação. A edição de perfil e a troca de senha ficam disponíveis na interface depois da definição da senha inicial.
- A API oferece criação, listagem, consulta por ID, atualização parcial, desativação, reativação e exclusão permanente de Usuários. A listagem contém somente contas ativas, a consulta por ID também retorna contas desativadas, e `include_deleted=true` inclui ambas.
- `DELETE /api/v1/accounts/users/{user_id}` desativa a conta; `POST /api/v1/accounts/users/{user_id}/reactivate` a reativa; `DELETE /api/v1/accounts/users/{user_id}/permanent` a exclui permanentemente e retorna `204`.
- Desativação e reativação são operações de gestão reversíveis. A exclusão permanente remove a conta e suas sessões, mas preserva Cursos e registros acadêmicos; não pode ser desfeita.
- O Superusuário e a própria conta autenticada não podem ser desativados nem excluídos; a regra é aplicada no service. A exclusão permanente está disponível para qualquer outro Usuário.
- Respostas públicas de usuário contêm `id`, `name`, `username`, `is_super_user` e `is_deleted`; nunca incluem senha ou hash.
- Contas desativadas não podem autenticar nem usar tokens emitidos anteriormente. A reativação restaura o acesso sem alterar a identidade da conta.
- O token de acesso expira após 15 minutos. A sessão também expira após 30 minutos sem chamada autenticada bem-sucedida a uma operação do produto, com limite absoluto de 24 horas. Digitação local, refresh automático e chamadas em segundo plano não contam como atividade.
- O login limita cada par username normalizado e IP recebido pelo Nginx a 5 falhas em 15 minutos, seguidas de bloqueio fixo por 15 minutos; ao atingir o limite, a resposta informa a espera, e novas tentativas retornam HTTP 429 com o tempo restante sem prolongar o bloqueio. Um login bem-sucedido limpa a contagem. A redefinição de senha pelo Superusuário também descarta o bloqueio daquele username. Os parâmetros são configuráveis. Não há histórico persistente de autenticação.
- A redefinição de senha feita pelo Superusuário revoga todas as sessões da conta afetada. Logout revoga a sessão atual; não há revogação administrativa manual geral ou por conta.
- A criação, alteração, redefinição de senha, desativação, reativação e exclusão permanente de contas geram eventos de auditoria com o Superusuário como ator e a conta afetada como alvo. Tentativas rejeitadas por username duplicado ou por proteção do Superusuário/própria conta também são registradas como `failure`. Login, logout, falhas de autenticação e edição do próprio perfil não são auditados.
- O evento de exclusão preserva `actor_user_id`, username e nome de exibição do ator, além de `target_id` e do username do alvo como snapshots; a remoção da conta não apaga esses eventos.
- Os metadados registram apenas campos alterados e o motivo da falha; senha, hash e tokens nunca são gravados.

## CLI

- `make -C backend create_super_user` cria o Superusuário.
- `make -C backend seed_users` cria contas de demonstração (`usuario1` a `usuario10`).

## Auditoria

- O Superusuário consulta eventos em `GET /api/v1/audit-events` e pela tela `/auditoria`; filtros, paginação e opções de vocabulário são exclusivos do Superusuário.
- Ator e alvo são snapshots, portanto eventos de contas excluídas continuam legíveis. A interface mostra rótulos humanos e metadados sanitizados, sem controles de escrita.

## Fora do escopo inicial

Cadastro público, contas de Responsáveis, SSO/LDAP/AD, recuperação web de credenciais, dados de perfil adicionais e política definitiva de retenção não fazem parte desta versão.
