# Autenticação e autorização

## Autenticação

- Login local pelo Django; sem registro público.
- Administrador inicial criado explicitamente via bootstrap de variáveis de ambiente somente se ainda não existir.
- Administrador cria usuários com nome de usuário e senha inicial definida por ele.
- Primeira autenticação exige troca da senha. Enquanto isso, demais páginas ficam bloqueadas e uma mensagem/pop-up explica a ação exigida.
- Senhas são armazenadas somente pelo hash do Django, nunca em texto.
- Logout explícito e expiração por 30 minutos de inatividade.
- Sessão em cookie seguro, `HttpOnly`/`SameSite` apropriado e `Secure` em HTTPS; formulários mutáveis protegidos por CSRF.
- Login protegido contra tentativas repetidas conforme configuração definida no build.

## Papéis

### Administrador

Pode criar/editar/desativar professores, atribuir cursos, gerir lotes e versões, confirmar/excluir boletins, administrar configuração de pareamento e visualizar estado operacional.

### Professor

Pode acessar formulário e informações de boletins somente em cursos atribuídos. Pode solicitar envio e ver o próprio resultado. Não cria contas, não importa PDFs, não modifica número de outro professor e não escolhe número de cópia.

Professor sem cursos atribuídos ainda tem conta, mas nenhuma consulta/envio autorizada; o sistema pode mostrar estado vazio sem mensagem de erro.

## Autorização por curso e recurso

Curso é o escopo de acesso dos professores. Toda leitura de curso, turma, aluno e boletim é filtrada no servidor pela relação Professor–Curso. Toda mutação revalida:

- usuário ativo e papel correto;
- curso associado ao professor;
- boletim pertence ao curso e está disponibilizado/não arquivado;
- professor está solicitando somente os recursos dentro do escopo.

Os selects do browser são conveniência, não controle de segurança. Endpoints JSON e URLs de prévia também verificam as permissões.

## Telefones

- Número do professor é cadastrado/alterado pelo administrador e recebe cópia.
- Número do responsável é informado no envio.
- Entrada brasileira via seletor de DDD e campo do número local; DDD inicial 33 e seletor com DDDs brasileiros.
- Backend valida e normaliza ao formato internacional com `+55` antes de persistir/enviar.
- O navegador não pode fornecer número remetente institucional nem substituir o telefone do professor no payload.

## Identidade institucional futura

LDAP/AD/SSO não faz parte do MVP. A autenticação Django local é a fonte de identidade até que a instituição forneça integração, documentação e ambiente de validação.
