# Requisitos futuros do módulo `accounts`

## Estado

O módulo não está implementado. Este documento registra requisitos funcionais sem determinar framework, ORM ou mecanismo de autenticação.

## Objetivo

Gerenciar identidades locais e os papéis de Administrador e Professor. O módulo define quem pode entrar e solicitar operações; não é dono dos dados acadêmicos nem dos boletins.

## Papéis e capacidades

### Administrador

- Existe uma única conta Administrador no MVP, provisionada por procedimento controlado.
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
- Nome de usuário é obrigatório e único sem distinção entre maiúsculas e minúsculas.
- O perfil do Professor inclui nome e telefone WhatsApp; unicidade e normalização do telefone devem ser validadas pelo serviço.
- O perfil do Administrador pode conter o telefone remetente institucional em formato E.164.
- Telefones são dados pessoais e não devem ser registrados integralmente em logs ou auditorias.
- Atribuições Professor–Curso pertencem a `accounts`; Curso, Turma, Aluno e Período letivo pertencem ao módulo acadêmico futuro.

## Credenciais e autorização

- Credenciais nunca são armazenadas em texto claro; mecanismo seguro de hash será escolhido na implementação.
- A primeira autenticação exige troca da credencial inicial.
- Sessões devem expirar por inatividade e operações mutáveis devem ter proteção apropriada contra requisições forjadas.
- O servidor valida conta ativa, papel, atribuição e pertencimento do recurso em cada operação protegida.
- Desativar conta ou redefinir credencial invalida sessões existentes.
- Os parâmetros de proteção contra tentativas repetidas serão configuráveis.

## Auditoria

Operações administrativas concluídas sobre contas e atribuições devem registrar ator, ação, entidade, horário e resultado, sem credenciais ou telefone completo. Política de retenção e auditoria de outros módulos serão definidas separadamente.

## Fora do escopo inicial

Cadastro público, contas de Responsáveis, SSO/LDAP/AD, substituição do Administrador, recuperação web de credenciais e política definitiva de retenção.
