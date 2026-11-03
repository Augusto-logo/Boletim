# Módulo `accounts`

## Estado

O módulo implementa contas locais, autenticação Bearer e gerenciamento administrativo básico. A implementação atual é intencionalmente menor que os requisitos futuros abaixo.

## Objetivo

Gerenciar identidades locais e os papéis de Administrador e Professor. O módulo define quem pode entrar e solicitar operações; não é dono dos dados acadêmicos nem dos boletins.

## Papéis e capacidades

### Administrador

- Podem existir várias contas Administradoras.
- Uma conta Superusuária Administradora é provisionada inicialmente pelo comando `make -C backend create_super_user`.
- O Superusuário não pode ser removido ou desativado; seu username e tipo são imutáveis pela API, podendo somente ter sua senha alterada.
- Gerencia contas de Professores, cursos atribuídos e configurações institucionais.
- Pode solicitar operações sobre boletins disponibilizados e não arquivados de qualquer curso.
- Pode alterar sua própria credencial após concluir a troca inicial; recuperação exige procedimento operacional autorizado.

### Professor

- Usa somente as funções necessárias à própria conta e ao fluxo de consulta/envio.
- Consulta e solicita operações somente sobre boletins disponibilizados e não arquivados dos cursos atribuídos.
- Pode existir sem cursos atribuídos, caso em que não tem boletins para consultar ou enviar.
- Não cria contas, não altera dados de perfil definidos pela administração e não altera sua credencial após a troca inicial.

## Identidade e perfis

- Autenticação local sem cadastro público; eventual integração institucional é futura.
- Username é obrigatório e único sem distinção entre maiúsculas e minúsculas.
- O modelo implementado contém `id`, `username`, hash de senha, tipo (`administrator` ou `professor`), telefone WhatsApp opcional, indicador `is_super_user` e estado de exclusão lógica `is_deleted`.
- O telefone de perfil é mantido pelo Administrador, aceito nas operações de criação/atualização de conta em dígitos E.164 brasileiro e armazenado em formato E.164 com `+`. Não é único, pois mais de uma conta pode compartilhar telefone.
- Nome de exibição e demais informações de perfil ainda não fazem parte do modelo implementado.
- Atribuições Professor–Curso pertencem a `accounts`; Curso, Turma, Aluno e Período letivo pertencem ao módulo acadêmico futuro.

## Credenciais e autorização

- Senhas nunca são armazenadas em texto claro; são armazenadas com hash Argon2.
- O login usa formulário OAuth2 Password e emite JWT Bearer com validade de 15 minutos. Não há sessões persistidas, refresh token, logout ou revogação antecipada nesta etapa.
- As rotas de gerenciamento de usuários exigem token válido de Administrador.
- A API oferece criação, listagem, consulta por ID, atualização parcial, exclusão lógica e reativação de usuários. A listagem contém somente contas ativas; a consulta por ID também retorna contas desativadas.
- Exclusão e reativação são operações administrativas idempotentes. O Superusuário e a própria conta do administrador autenticado não podem ser excluídos; a conta excluída não libera o username para reutilização.
- Respostas públicas de usuário contêm `id`, `username`, tipo, `is_super_user` e `is_deleted`; nunca incluem senha ou hash.
- Contas desativadas não podem autenticar nem usar tokens emitidos anteriormente. A reativação restaura o acesso sem alterar a identidade da conta.
- A troca obrigatória da credencial inicial ainda não está implementada.
- O token expira após 15 minutos; não há sessões persistidas nem estado para revogação antecipada.
- As operações implementadas validam o tipo Administrador no servidor; regras de atribuição/recursos são futuras junto com os módulos de produto.
- Os parâmetros de proteção contra tentativas repetidas serão configuráveis.

## Auditoria

Operações administrativas concluídas sobre contas e atribuições devem registrar ator, ação, entidade, horário e resultado, sem credenciais ou telefone completo. Política de retenção e auditoria de outros módulos serão definidas separadamente.

## Fora do escopo inicial

Cadastro público, contas de Responsáveis, SSO/LDAP/AD, troca obrigatória de credencial inicial, recuperação web de credenciais, rate limiting, auditoria, dados de perfil adicionais, filtros, paginação e política definitiva de retenção.
