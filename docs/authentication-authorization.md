# Autenticação e autorização

> **Arquitetura vigente:** Django Auth permanece fonte de identidade; FastAPI verifica a sessão armazenada no banco Django e aplica CSRF/autorização. O cookie de sessão é `HttpOnly`; `/core/admin/` permanece a interface técnica Django. O Swagger é servido em `/api/docs` e utiliza sessão por cookie, sem Bearer token.

## Autenticação

- Login local exposto por FastAPI usando o backend de autenticação Django; sem registro público.
- Uma única conta Administrador é criada explicitamente via bootstrap somente se nenhuma conta Administrador existir, mesmo que inativa; a senha deve ter pelo menos quatro caracteres.
- Administrador cadastra Professores na área operacional própria, com username e senha temporária escolhida por ele e entregue por canal seguro. O Django Admin permanece disponível como ferramenta complementar.
- Primeira autenticação exige troca da senha para todas as contas, inclusive o Administrador inicial. Enquanto isso, demais páginas ficam bloqueadas.
- Professor não altera a própria senha após a troca inicial; o Administrador redefine a senha. Administrador pode alterar sua própria senha; recuperação da conta é operacional, sem autoatendimento web.
- Senhas são armazenadas somente pelo hash do Django, nunca em texto.
- Logout explícito e expiração deslizante por 30 minutos de inatividade.
- Sessão em cookie seguro, `HttpOnly`/`SameSite` apropriado e `Secure` em HTTPS; formulários mutáveis protegidos por CSRF.
- Login protegido contra tentativas repetidas por mecanismo configurável por ambiente.

## Papéis

### Administrador

É superusuário Django e pode acessar `/core/admin/` e a área operacional web. Usa a área operacional como fluxo habitual: mantém o próprio perfil, cria/edita/desativa/reativa Professores e atribui cursos, além de administrar lotes e versões, confirmar/excluir boletins e configurar pareamento/estado operacional. O Django Admin é ferramenta complementar e não é necessário para as tarefas cotidianas; não cria nem substitui a conta Administrador pelo painel.

Pode enviar qualquer boletim disponibilizado e não arquivado, independentemente de curso ou turma. Não pode enviar boletins pendentes ou arquivados.

### Professor

É usuário Django comum, sem acesso ao `/core/admin/`, páginas técnicas ou endpoints administrativos. Pode acessar somente as páginas web necessárias à própria conta e ao trabalho. Consulta e solicita envio apenas de boletins disponibilizados e não arquivados em cursos atribuídos. Não cria contas, não altera telefone e não escolhe número remetente ou destinatário de cópia.

Após a troca obrigatória inicial, não altera a própria senha; o Administrador faz a redefinição.

Professor sem cursos atribuídos ainda tem conta, mas nenhuma consulta/envio autorizada; o sistema pode mostrar estado vazio sem mensagem de erro.

## Autorização por curso e recurso

Curso é o escopo de acesso dos Professores; Administrador tem escopo global para boletins disponibilizados e não arquivados. Toda leitura de Professor sobre curso, turma, aluno e boletim é filtrada no servidor pela relação Professor–Curso. Toda mutação revalida:

- usuário ativo e papel correto;
- curso associado ao Professor, ou privilégio global do Administrador;
- boletim pertence ao curso e está disponibilizado/não arquivado;
- professor está solicitando somente os recursos dentro do escopo.

Os selects do browser são conveniência, não controle de segurança. Endpoints JSON e URLs de prévia também verificam as permissões.

## Telefones

- Número do Professor é cadastrado/alterado pelo Administrador, é único entre Professores e recebe cópia nos envios iniciados por ele.
- Número remetente institucional é armazenado no perfil da única conta Administrador em E.164; é obrigatório para envio e deve corresponder ao número pareado no Neonize. Mudá-lo exige novo pareamento antes de liberar envios.
- Envio iniciado pelo Administrador também envia a cópia ao telefone do Administrador (seu contato “EU” no WhatsApp).
- Número do responsável é informado no envio.
- No formulário de envio, o telefone do Responsável é informado com seletor de DDD e campo do número local; DDD inicial 33 e seletor com DDDs brasileiros.
- No cadastro/edição de Professor, o Administrador digita DDD e número em um único campo, somente com dígitos ASCII (10 ou 11 dígitos); backend normaliza para E.164 com `+55` antes de persistir.
- O remetente institucional é informado em E.164.
- O navegador não pode fornecer número remetente institucional nem substituir o telefone do professor no payload.

## Identidade institucional futura

LDAP/AD/SSO não faz parte do MVP. A autenticação Django local é a fonte de identidade até que a instituição forneça integração, documentação e ambiente de validação.
