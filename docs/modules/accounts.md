# Módulo `accounts`

## Estado

O módulo implementa contas locais, autenticação Bearer e gerenciamento administrativo básico. A implementação atual é intencionalmente menor que os requisitos futuros abaixo.

## Objetivo

Gerenciar identidades locais e os papéis de Administrador e Professor. O módulo define quem pode entrar e solicitar operações; não é dono dos dados acadêmicos nem dos boletins.

## Papéis e capacidades

### Administrador

- Podem existir várias contas Administradoras.
- Uma conta Superusuária Administradora é provisionada inicialmente pelo comando `make -C backend create_super_user`.
- O Superusuário não pode ser removido; seu username e tipo são imutáveis pela API, podendo somente ter sua senha alterada.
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
- O modelo implementado contém `id`, `username`, hash de senha, tipo (`administrator` ou `professor`) e indicador `is_super_user`.
- Os perfis adicionais de Professor e Administrador (nome de exibição e telefones) permanecem fora da implementação atual.
- Atribuições Professor–Curso pertencem a `accounts`; Curso, Turma, Aluno e Período letivo pertencem ao módulo acadêmico futuro.

## Credenciais e autorização

- Senhas nunca são armazenadas em texto claro; são armazenadas com hash Argon2.
- O login usa formulário OAuth2 Password e emite JWT Bearer com validade de 15 minutos. Não há sessões persistidas, refresh token, logout ou revogação antecipada nesta etapa.
- As rotas de gerenciamento de usuários exigem token válido de Administrador.
- A API oferece criação, listagem, consulta por ID e atualização parcial de usuários. Não há exclusão, filtros ou paginação.
- Respostas públicas de usuário contêm `id`, `username`, tipo e `is_super_user`; nunca incluem senha ou hash.
- A troca obrigatória da credencial inicial ainda não está implementada.
- O token expira após 15 minutos; não há sessões persistidas nem estado para revogação antecipada.
- As operações implementadas validam o tipo Administrador no servidor; regras de atribuição/recursos são futuras junto com os módulos de produto.
- Os parâmetros de proteção contra tentativas repetidas serão configuráveis.

## Auditoria

Operações administrativas concluídas sobre contas e atribuições devem registrar ator, ação, entidade, horário e resultado, sem credenciais ou telefone completo. Política de retenção e auditoria de outros módulos serão definidas separadamente.

## Fora do escopo inicial

Cadastro público, contas de Responsáveis, SSO/LDAP/AD, troca obrigatória de credencial inicial, recuperação web de credenciais, rate limiting, auditoria, dados de perfil adicionais, filtros, paginação e política definitiva de retenção.
