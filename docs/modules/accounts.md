# Módulo `accounts`

## Estado

O módulo implementa contas locais, autenticação Bearer, perfil e gerenciamento administrativo. Atribuições Professor–Curso são armazenadas por IDs em tabela associativa e podem ser administradas via API. Contas podem ser desativadas para suspensão reversível ou excluídas permanentemente.

## Objetivo

Gerenciar identidades locais e os papéis de Administrador e Professor. O módulo define quem pode entrar e solicitar operações; não é dono dos dados acadêmicos nem dos boletins.

## Papéis e capacidades

### Administrador

- Podem existir várias contas Administradoras.
- Uma conta Superusuária Administradora é provisionada inicialmente pelo comando `make -C backend create_super_user`.
- O Superusuário não pode ser removido ou desativado; seu username e tipo são imutáveis pela API, podendo atualizar nome, telefone e senha.
- Gerencia contas de Professores, suas atribuições de Curso e configurações institucionais. Pode desativar ou excluir permanentemente contas elegíveis.
- Pode solicitar operações sobre boletins cadastrados de qualquer curso; lotes podem ser excluídos pelo Administrador.
- Pode alterar sua própria credencial após concluir a troca inicial; recuperação exige procedimento operacional autorizado.

### Professor

- Usa somente as funções necessárias à própria conta e ao fluxo de consulta/envio.
- Consulta e solicita operações somente sobre boletins cadastrados nos cursos atribuídos.
- Pode existir sem cursos atribuídos, caso em que não tem boletins para consultar ou enviar.
- Depois de definir a senha inicial, pode editar o próprio nome, username e telefone e trocar a própria senha pela tela “Meu perfil”.
- Não cria contas nem altera configurações institucionais, como o período letivo corrente.

## Identidade e perfis

- Autenticação local sem cadastro público; eventual integração institucional é futura.
- Username é obrigatório e único sem distinção entre maiúsculas e minúsculas entre as contas existentes. Desativar uma conta mantém o username reservado; excluí-la permanentemente libera-o para reutilização.
- O modelo contém `id`, `name` opcional, `username`, hash de senha, tipo (`administrator` ou `professor`), telefone WhatsApp opcional, indicador `is_super_user` e estado de exclusão lógica `is_deleted`.
- O telefone de perfil é aceito em formato brasileiro E.164 e armazenado com `+`. Usuário edita o próprio telefone; Administrador também pode editar telefone de outras contas. O telefone não é único. No perfil próprio, a API aceita os dígitos brasileiros locais (DDD + número) ou o formato E.164 em dígitos.
- Perfil possui nome opcional; espaços externos são removidos e um nome vazio limpa o campo. Administradores e Professores atualizam os próprios campos; Administradores também podem atualizar esses campos em outras contas. O username do Superusuário permanece imutável.
- A senha nunca é retornada pela API. Contas novas e contas que recebem uma senha redefinida por Administrador precisam definir uma senha própria antes de acessar as demais funções; a troca da senha própria exige senha atual, exceto na definição inicial, e exige ao menos 9 caracteres.
- Atribuições Professor–Curso pertencem ao módulo `accounts` e usam IDs de Curso; o catálogo canônico pertence ao módulo `courses`.

## Credenciais e autorização

- Senhas nunca são armazenadas em texto claro; são armazenadas com hash Argon2.
- O login usa formulário OAuth2 Password e emite JWT Bearer com validade de 15 minutos vinculado a uma sessão persistida, renovável por cookie HttpOnly por até 24 horas. O logout revoga a sessão atual.
- As rotas de gerenciamento de usuários exigem token válido de Administrador; consulta e edição do perfil próprio requerem autenticação. A edição de perfil e a troca de senha ficam disponíveis na interface depois da definição da senha inicial.
- A API oferece criação, listagem, consulta por ID, atualização parcial, desativação, reativação e exclusão permanente de usuários. A listagem contém somente contas ativas, a consulta por ID também retorna contas desativadas, e `include_deleted=true` inclui ambas.
- `DELETE /api/v1/accounts/users/{user_id}` desativa a conta; `POST /api/v1/accounts/users/{user_id}/reactivate` a reativa; `DELETE /api/v1/accounts/users/{user_id}/permanent` a exclui permanentemente e retorna `204`.
- Desativação e reativação são operações administrativas reversíveis. A exclusão permanente remove a conta, suas sessões e atribuições de Curso, mas preserva Cursos e registros acadêmicos; não pode ser desfeita.
- O Superusuário e a própria conta do Administrador autenticado não podem ser desativados nem excluídos. A exclusão permanente está disponível para qualquer outra conta.
- Respostas públicas de usuário contêm `id`, `name`, `username`, tipo, telefone, atribuições de curso, `is_super_user` e `is_deleted`; nunca incluem senha ou hash.
- Contas desativadas não podem autenticar nem usar tokens emitidos anteriormente. A reativação restaura o acesso sem alterar a identidade da conta.
- O token de acesso expira após 15 minutos. A sessão também expira após 30 minutos sem chamada autenticada bem-sucedida a uma operação do produto, com limite absoluto de 24 horas. Digitação local, refresh automático e chamadas em segundo plano não contam como atividade.
- A atribuição só aceita cursos existentes e contas do tipo Professor; atribuições de Administrador são rejeitadas.
- A autorização de Professores sobre consultas e envios de boletins verifica as atribuições no servidor.
- O login limita cada par username normalizado e IP recebido pelo Nginx a 5 falhas em 15 minutos, seguidas de bloqueio fixo por 15 minutos; ao atingir o limite, a resposta informa a espera, e novas tentativas retornam HTTP 429 com o tempo restante sem prolongar o bloqueio. Um login bem-sucedido limpa a contagem. A redefinição de senha por Administrador também descarta o bloqueio daquele username. Os parâmetros são configuráveis. Não há histórico persistente de autenticação.
- A redefinição de senha feita por Administrador revoga todas as sessões da conta afetada. Logout revoga a sessão atual; não há revogação administrativa manual geral ou por conta.

## Fora do escopo inicial

Cadastro público, contas de Responsáveis, SSO/LDAP/AD, recuperação web de credenciais, auditoria persistente, dados de perfil adicionais, filtros, paginação e política definitiva de retenção não fazem parte desta versão.
