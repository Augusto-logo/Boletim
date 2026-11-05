# Módulo `accounts`

## Estado

O módulo implementa contas locais, autenticação Bearer, perfil e gerenciamento administrativo. Atribuições Professor–Curso são armazenadas por IDs em tabela associativa e podem ser administradas via API.

## Objetivo

Gerenciar identidades locais e os papéis de Administrador e Professor. O módulo define quem pode entrar e solicitar operações; não é dono dos dados acadêmicos nem dos boletins.

## Papéis e capacidades

### Administrador

- Podem existir várias contas Administradoras.
- Uma conta Superusuária Administradora é provisionada inicialmente pelo comando `make -C backend create_super_user`.
- O Superusuário não pode ser removido ou desativado; seu username e tipo são imutáveis pela API, podendo atualizar nome, telefone e senha.
- Gerencia contas de Professores, suas atribuições de Curso e configurações institucionais.
- Pode solicitar operações sobre boletins disponibilizados e não arquivados de qualquer curso.
- Pode alterar sua própria credencial após concluir a troca inicial; recuperação exige procedimento operacional autorizado.

### Professor

- Usa somente as funções necessárias à própria conta e ao fluxo de consulta/envio.
- Consulta e solicita operações somente sobre boletins disponibilizados e não arquivados dos cursos atribuídos.
- Pode existir sem cursos atribuídos, caso em que não tem boletins para consultar ou enviar.
- Depois de definir a senha inicial, pode editar o próprio nome, username e telefone e trocar a própria senha pela tela “Meu perfil”.
- Não cria contas nem altera configurações institucionais, como o período letivo corrente.

## Identidade e perfis

- Autenticação local sem cadastro público; eventual integração institucional é futura.
- Username é obrigatório e único sem distinção entre maiúsculas e minúsculas.
- O modelo contém `id`, `name` opcional, `username`, hash de senha, tipo (`administrator` ou `professor`), telefone WhatsApp opcional, indicador `is_super_user` e estado de exclusão lógica `is_deleted`.
- O telefone de perfil é aceito em formato brasileiro E.164 e armazenado com `+`. Usuário edita o próprio telefone; Administrador também pode editar telefone de outras contas. O telefone não é único. No perfil próprio, a API aceita os dígitos brasileiros locais (DDD + número) ou o formato E.164 em dígitos.
- Perfil possui nome opcional; espaços externos são removidos e um nome vazio limpa o campo. Administradores e Professores atualizam os próprios campos; Administradores também podem atualizar esses campos em outras contas. O username do Superusuário permanece imutável.
- A senha nunca é retornada pela API. A definição da senha inicial permanece disponível para contas pendentes; a troca da senha própria exige senha atual, exceto na definição inicial, e exige ao menos 9 caracteres. A troca não revoga as sessões existentes.
- Atribuições Professor–Curso pertencem ao módulo `accounts` e usam IDs de Curso; o catálogo canônico pertence ao módulo `courses`.

## Credenciais e autorização

- Senhas nunca são armazenadas em texto claro; são armazenadas com hash Argon2.
- O login usa formulário OAuth2 Password e emite JWT Bearer com validade de 15 minutos. Não há sessões persistidas, refresh token, logout ou revogação antecipada nesta etapa.
- As rotas de gerenciamento de usuários exigem token válido de Administrador; consulta e edição do perfil próprio requerem autenticação. A edição de perfil e a troca de senha ficam disponíveis na interface depois da definição da senha inicial.
- A API oferece criação, listagem, consulta por ID, atualização parcial, exclusão lógica e reativação de usuários. A listagem contém somente contas ativas; a consulta por ID também retorna contas desativadas.
- Exclusão e reativação são operações administrativas idempotentes. O Superusuário e a própria conta do administrador autenticado não podem ser excluídos; a conta excluída não libera o username para reutilização.
- Respostas públicas de usuário contêm `id`, `name`, `username`, tipo, telefone, atribuições de curso, `is_super_user` e `is_deleted`; nunca incluem senha ou hash.
- Contas desativadas não podem autenticar nem usar tokens emitidos anteriormente. A reativação restaura o acesso sem alterar a identidade da conta.
- O token expira após 15 minutos; não há sessões persistidas nem estado para revogação antecipada.
- A atribuição só aceita cursos existentes e contas do tipo Professor; atribuições de Administrador são rejeitadas.
- A autorização de Professores sobre consultas e envios de boletins verifica as atribuições no servidor.
- Os parâmetros de proteção contra tentativas repetidas serão configuráveis.

## Auditoria

Operações administrativas concluídas sobre contas e atribuições devem registrar ator, ação, entidade, horário e resultado, sem credenciais ou telefone completo. Política de retenção e auditoria de outros módulos serão definidas separadamente.

## Fora do escopo inicial

Cadastro público, contas de Responsáveis, SSO/LDAP/AD, troca obrigatória de credencial inicial, recuperação web de credenciais, rate limiting, auditoria, dados de perfil adicionais, filtros, paginação e política definitiva de retenção.
