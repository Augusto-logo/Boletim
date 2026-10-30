# Fluxos e dados

Este documento registra os fluxos arquiteturais em alto nível. Contratos completos de erros, retentativas, duplicidade de envio e estados de entrega serão especificados posteriormente.

## Papéis

### Administrador

- Cadastra professores, nome de usuário, senha inicial, telefone e cursos autorizados.
- Pode criar professor sem curso atribuído; essa conta pode autenticar, mas não encontra boletins para enviar.
- Edita dados do professor em interface própria/modal, desativa contas e administra cursos atribuídos.
- Envia PDF em lote, acompanha processamento, confere e disponibiliza ou exclui o lote.
- Configura e verifica a sessão institucional Neonize.
- Lista, filtra, arquiva, restaura e exclui lotes conforme permissões.

### Professor

- Autentica com conta criada pelo administrador e troca a senha inicial antes de utilizar o restante do sistema.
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

1. Professor seleciona curso, turma e aluno; os dados oferecidos são derivados do PostgreSQL e limitados aos cursos atribuídos.
2. O backend revalida autorização, existência do lote, estado disponibilizado e pertencimento do aluno ao curso permitido.
3. O professor informa telefone brasileiro do responsável. A UI seleciona DDD brasileiro; o backend normaliza para forma internacional com `+55`.
4. O backend obtém do perfil o número do professor; o navegador não escolhe nem substitui esse destinatário.
5. O professor confere aluno, boletim, telefone do responsável e telefone do professor e confirma o pedido.
6. Django busca o PDF autorizado e encaminha seus bytes e os dois destinos ao adaptador Neonize.
7. O número institucional conectado envia o mesmo PDF ao responsável e ao número cadastrado do professor. Os resultados são registrados por destinatário.

Os detalhes de idempotência, timeouts, falha parcial, reenvio e resultado incerto não estão fechados aqui; serão especificados antes de implementar o fluxo de entrega.

## Dados principais

| Registro | Responsabilidade |
|---|---|
| Usuário | Credenciais, papel, estado ativo e obrigação de trocar a senha inicial. |
| Professor | Perfil de usuário e telefone WhatsApp que recebe a cópia; relação com um ou mais cursos. |
| Curso | Unidade extraída dos boletins e usada para filtrar autorização. |
| Turma | Agrupamento extraído associado a curso e período letivo. |
| Aluno | Identidade interna e nome extraído; duplicidades na mesma turma exigem complemento de exibição escolhido na revisão. |
| Lote | Curso, turma, ano/período, versão, estado, contagens, datas e vínculo à origem enquanto necessária. |
| Boletim individual | Aluno associado, nome físico, caminho privado e estado/versão do arquivo de duas páginas. |
| Solicitação de envio | Professor, boletim selecionado, data e estado geral. |
| Destinatário de envio | Número e resultado de cada envio: responsável ou professor. |
| Auditoria | Ator, ação administrativa, entidade, horário e resultado, sem conteúdo do PDF ou segredo. |

## Hierarquia de armazenamento

```text
<private-volume>/
  <curso-sanitizado>/<ano>/<periodo>/<turma-sanitizada>/
    <uuid>.<nome-aluno-sanitizado>.pdf
```

Banco é a fonte oficial do vínculo; nomes de arquivos nunca são recebidos como caminho confiável do navegador. O arquivo enviado ao WhatsApp usa nome legível sem prefixo UUID. Matrícula não é usada como dado do domínio ou nome do arquivo. Cursos/turmas são sanitizados para uso em diretórios. Arquivos permanecem inacessíveis por URL estática.
