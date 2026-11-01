# Fluxos e dados

Este documento registra os fluxos arquiteturais em alto nível. Contratos completos de erros, retentativas, duplicidade de envio e estados de entrega serão especificados posteriormente.

## Papéis

### Administrador

- É a única conta Administrador, provisionada por bootstrap. Usa a área operacional própria para cadastrar Professores, definir username, nome, senha temporária e telefone WhatsApp e administrar cursos atribuídos. O Django Admin fica disponível como ferramenta complementar.
- Pode criar professor sem curso atribuído; essa conta pode autenticar, mas não encontra boletins para enviar.
- Edita, desativa e reativa contas de Professor e administra cursos atribuídos na área operacional própria. Desativação preserva as atribuições e invalida sessões.
- Envia PDF em lote, acompanha processamento, confere e disponibiliza ou exclui o lote.
- Configura e verifica a sessão institucional Neonize.
- Envia pelo formulário web qualquer boletim disponibilizado e não arquivado, independentemente de curso/turma; a cópia vai ao próprio telefone (“EU” no WhatsApp).
- Lista, filtra, arquiva, restaura e exclui lotes conforme permissões.
- A área operacional do Administrador apresenta seções de gerenciamento de Professores e de boletins; tarefas com várias etapas podem abrir páginas próprias.

### Professor

- Autentica com conta criada pelo administrador e troca a senha inicial antes de utilizar o restante do sistema.
- Não acessa Django Admin, páginas técnicas ou endpoints administrativos; não altera a própria senha após o primeiro acesso. Seu fluxo principal de envio fica numa página própria; tarefas rápidas podem usar modais.
- Seleciona somente cursos atribuídos a seu perfil.
- Seleciona curso, turma e aluno em controles dependentes com busca.
- Informa o telefone brasileiro do responsável com DDD em seletor e número local.
- Confere o boletim e os destinatários antes de solicitar envio.

### Responsável

- Não possui conta no MVP; recebe o boletim por WhatsApp.

## Fluxo arquitetural de cadastro de lote

1. O administrador envia um PDF institucional padronizado, sem informar curso, turma ou período em campos separados.
2. O Django verifica permissão, tamanho e tipo, grava o upload temporariamente e mantém a operação síncrona, impedindo upload concorrente.
3. O processador confirma que o arquivo é um PDF legível, não escaneado no MVP, e que tem número par de páginas.
4. O pypdf examina a primeira dupla de páginas e a última dupla. A primeira página da última dupla é a penúltima página do documento (`page_count - 2`, índice baseado em zero).
5. Curso, turma e período extraídos das duas duplas são comparados. Se houver divergência, o sistema notifica o administrador de que o lote contém dados acadêmicos incompatíveis e **não persiste o lote nem os PDFs individuais**.
6. Se os dados coincidirem, a primeira dupla é a referência acadêmica do lote. O processador percorre o arquivo de duas em duas páginas e extrai o nome de cada aluno da respectiva dupla.
7. Todos os PDFs são produzidos em uma área temporária privada. Erro estrutural ou falha de extração impede publicação parcial e deve limpar os artefatos da operação.
8. Depois de processar o lote completo, arquivos e metadados são persistidos como **pendentes de conferência**. O armazenamento é atômico do ponto de vista do produto: professores nunca enxergam estado parcial.
9. A tela administrativa exibe curso/turma/período, contagens, lista de nomes, avisos e prévias dos três primeiros e três últimos PDFs; o administrador pode abrir outras prévias autenticadas.
10. O administrador confirma o lote para disponibilizá-lo ou exclui o lote pendente permanentemente. Lotes pendentes não usam soft delete.

Dados acadêmicos são conferidos nas extremidades conforme a premissa de que o sistema institucional produz um lote de uma só turma. A amostragem visual e a conferência das extremidades são verificações, não uma prova formal sobre cada página intermediária.

## Fluxo de substituição e período

- A identidade de um lote inclui curso, turma, ano letivo e período (1, 2 ou 3), além de versão.
- Novo upload para a mesma combinação cria nova versão pendente; a vigente continua disponível até a nova versão ser revisada e confirmada.
- Ao confirmar a nova versão, a versão vigente anterior é arquivada.
- Lotes confirmados podem ser arquivados e restaurados. Exclusão permanente é separada, mostra contagem/escopo e exige confirmação explícita.
- Um período mais recente pode gerar aviso não bloqueante para manter ou arquivar os anteriores. Exclusão permanente não é automática.

## Fluxo de envio em alto nível

1. Professor seleciona curso, turma e aluno; os dados oferecidos são derivados do PostgreSQL e limitados aos cursos atribuídos. Administrador pode selecionar qualquer curso/turma. A API recebe os dados necessários para resolver o arquivo pela convenção do servidor, não um caminho de filesystem livre.
2. O backend revalida papel e autorização: atribuição Professor–Curso ou alcance global do Administrador; boletim precisa estar disponibilizado e não arquivado.
3. O solicitante informa telefone brasileiro do Responsável. A UI seleciona DDD brasileiro; o backend normaliza para forma internacional E.164 com `+55`.
4. O backend obtém do perfil o remetente institucional do Administrador e o destinatário de cópia do perfil de quem solicitou; o navegador não escolhe nem substitui esses números. O remetente deve corresponder à sessão Neonize pareada.
5. O solicitante confere aluno, boletim, telefone do responsável e destinatário de cópia e confirma o pedido.
6. FastAPI consulta os registros, resolve e abre o PDF autorizado e encaminha seus bytes e destinos ao adaptador Neonize privado.
7. O adaptador chama Neonize pela sessão institucional única. FastAPI só responde `200` após receber resposta positiva da operação de envio; isso não confirma entrega nem leitura. Não se promete paralelismo, embora vários pedidos possam chegar simultaneamente.
8. Em falha/timeout sem confirmação, a API retorna erro ou resultado incerto; não repete automaticamente. O professor pode verificar manualmente. Não se registra estado ou resultado em tabela no MVP.

Timeouts numéricos, falhas parciais e texto preciso para resultado incerto serão detalhados antes da implementação. Não haverá idempotência persistida nem retry automático no MVP.

## Dados principais

| Registro | Responsabilidade |
|---|---|
| Usuário | Credenciais, papel, estado ativo e obrigação de trocar a senha inicial. Há uma conta Administrador; Professores são contas comuns. |
| Administrador | Perfil da conta única de gestão, incluindo telefone remetente institucional E.164. |
| Professor | Perfil de usuário e telefone WhatsApp que recebe a cópia; atribuições a cursos mantidas por `accounts`. |
| Curso | Unidade extraída dos boletins e usada para filtrar autorização. |
| Turma | Agrupamento extraído associado a curso e período letivo. |
| Aluno | Identidade interna e nome extraído; duplicidades na mesma turma exigem complemento de exibição escolhido na revisão. |
| Lote | Curso, turma, ano/período, versão, estado, contagens, datas e vínculo à origem enquanto necessária. |
| Boletim individual | Aluno associado, nome físico, caminho privado e estado/versão do arquivo de duas páginas. |
| Envio | Operação da requisição atual: seleciona um boletim, resolve os destinos autorizados e aguarda a resposta do adaptador. Não cria tabela de status/histórico no MVP. |
| Auditoria | Ator, ação administrativa bem-sucedida sobre conta/permissão, entidade, horário e resultado, sem senha ou telefone completo. Auditoria de envio é externa a `accounts` e está fora do MVP. |

## Hierarquia de armazenamento

```text
files/                         # raiz privada controlada pelo servidor
  <turma>/<curso>/<nome-aluno>.pdf   # exemplo conceitual; ordem/normas finais ficam para implementação
```

O caminho é construído no servidor com os dados recebidos do formulário e segue a mesma convenção usada para salvar o PDF. A hierarquia exata, normalização, colisões e nomes de arquivos serão decididos durante a implementação. O cliente não envia caminho de filesystem arbitrário. Matrícula não é usada como dado do domínio ou nome do arquivo. Arquivos permanecem inacessíveis por URL estática.
