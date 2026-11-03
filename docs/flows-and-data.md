# Fluxos e dados

Este documento registra os fluxos arquiteturais em alto nível. Contratos completos de erros, retentativas, duplicidade de envio e estados de entrega serão especificados posteriormente.

## Papéis

### Administrador

- Poderão existir várias contas Administradoras, provisionadas por procedimento controlado. Usarão a área operacional própria para cadastrar Professores, definir credenciais iniciais e administrar cursos atribuídos.
- Pode criar professor sem curso atribuído; essa conta pode autenticar, mas não encontra boletins para enviar.
- Edita, desativa e reativa contas de Professor e administra cursos atribuídos na área operacional própria.
- Envia PDF em lote e acompanha o processamento síncrono. Nesta etapa, boletins válidos são disponibilizados após o cadastro; revisão visual, arquivamento e exclusão ficam para etapas futuras.
- Configura o período letivo corrente usado por consultas que não informem ano e período.
- Configura e verifica a sessão institucional Neonize.
- Pode solicitar pelo formulário web o envio de um boletim disponibilizado e não arquivado, independentemente de curso/turma, a um único telefone escolhido para cada solicitação.
- A área operacional do Administrador apresenta seções de gerenciamento de Professores e de boletins; tarefas com várias etapas podem abrir páginas próprias.

### Professor

- Autentica com conta criada pelo administrador e troca a senha inicial antes de utilizar o restante do sistema.
- Não acessa páginas técnicas ou operações administrativas; não altera a própria senha após o primeiro acesso. Seu fluxo principal de envio fica numa página própria; tarefas rápidas podem usar modais.
- Nesta etapa, consulta boletins de todos os cursos sem filtro de atribuição; autorização por curso será definida futuramente.
- Seleciona curso, turma e aluno em controles dependentes com busca.
- Informa o telefone brasileiro do responsável com DDD em seletor e número local.
- Confere o boletim e os destinatários antes de solicitar envio.

### Responsável

- Não possui conta no MVP; recebe o boletim por WhatsApp.

## Fluxo de cadastro de lote

1. O administrador envia um PDF institucional padronizado de até 20 MB, sem informar curso, turma ou período em campos separados.
2. O backend valida permissão, tamanho e tipo, grava o upload temporariamente e mantém a operação síncrona.
3. O processador confirma que o arquivo é um PDF legível, não escaneado no MVP, e que tem número par de páginas.
4. O pypdf examina a primeira dupla de páginas e a última dupla. A primeira página da última dupla é a penúltima página do documento (`page_count - 2`, índice baseado em zero).
5. Curso, turma e período extraídos das duas duplas são comparados. Se houver divergência, o sistema informa o administrador e não persiste o lote nem os PDFs individuais.
6. Se coincidir, o processador percorre o documento de duas em duas páginas, extraindo nome do aluno e gerando um PDF individual para cada dupla.
7. Todos os PDFs individuais são produzidos em área temporária privada. Erro estrutural ou falha de extração impede persistência parcial e limpa os artefatos da operação.
8. Depois do processamento integral, arquivos e metadados são persistidos atomicamente e disponibilizados imediatamente. Falha em banco ou armazenamento deve deixar o lote sem registros nem arquivos parciais.
9. O endpoint retorna resumo do lote. O frontend consulta separadamente os alunos, incluindo o ID do boletim individual, para preencher o formulário de envio.
10. A revisão visual será definida em etapa futura; não faz parte do fluxo atual.

Dados acadêmicos são conferidos nas extremidades conforme a premissa de que o documento institucional contém uma só turma e período. A comparação de extremidades é uma validação acordada, não prova formal sobre cada página intermediária.

## Duplicidade e período corrente

- A identidade do conjunto de boletins é curso, turma, ano letivo e período (1, 2 ou 3); uma segunda carga para a mesma combinação é rejeitada como duplicada, sem substituir dados ou arquivos.
- A combinação deve ser única também no banco, protegendo contra uploads concorrentes.
- A configuração persistida de período corrente fornece o ano/período padrão para listagens que omitam ambos. Upload sempre usa ano e período extraídos do PDF; mudar o período corrente não altera registros existentes.
- Listagens exigem curso e turma. Ano e período devem ser informados juntos ou ambos omitidos; omitidos, usa-se a configuração corrente. Sem configuração corrente, a consulta sem período falha claramente.
- A regra anterior de criar versões para a mesma combinação acadêmica foi substituída por rejeição de duplicidade neste fluxo.

## Fluxo futuro de envio

1. O usuário escolhe um boletim na listagem, que inclui o ID inteiro do boletim individual. Nome de exibição pode se repetir e não é chave de identificação.
2. Administradores podem solicitar envio para qualquer boletim disponível nesta etapa. Professores só serão habilitados após implementação da autorização por curso.
3. Cada solicitação tem um único PDF e um único destinatário. A interface poderá oferecer as ações “Enviar para mim” e “Enviar para responsável”, fazendo ambas uma chamada ao mesmo endpoint; o valor de `phone` representa o destino selecionado, sem um campo que identifique o tipo da ação.
4. O telefone do perfil do usuário é opcional, administrado pelo Administrador e armazenado em E.164 com `+`. Para chamadas de envio, o frontend envia somente dígitos em E.164 brasileiro, por exemplo `5511999999999`; o backend valida e normaliza o telefone.
   - A API atual não oferece consulta do próprio perfil; disponibilizar o telefone ao frontend para “Enviar para mim” dependerá de uma etapa futura de integração de perfil/autenticação.
5. `POST /api/v1/whatsapp/send-pdf` recebe `report_card_id` e `phone`. O backend consulta o registro e resolve o arquivo pelo caminho privado construído no servidor; nunca aceita caminho de filesystem do cliente.
6. O service coordena o envio dos bytes do PDF a um único destino pela integração Neonize e pela sessão institucional única.
7. A API só responde sucesso após confirmação positiva da operação Neonize; isso confirma aceitação do envio, não entrega nem leitura.
8. Em falha ou timeout sem confirmação, a API retorna erro/resultado incerto e não repete automaticamente. Não há tabela de histórico de envio no MVP.

## Dados principais

| Registro | Responsabilidade |
|---|---|
| Usuário | Credenciais, papel, estado ativo, telefone WhatsApp opcional e obrigação de trocar a senha inicial. |
| Curso | Unidade extraída dos boletins e usada futuramente para filtrar autorização. |
| Turma | Agrupamento de alunos dentro de curso e período letivo. |
| Período corrente | Ano e período usados como padrão em consultas sem período explícito. |
| Lote | Agrupamento de boletins individuais de um curso, turma e ano/período, criado por uma carga única. |
| Boletim individual | Nome original e nome de exibição do aluno, metadados acadêmicos e referência privada ao PDF de duas páginas. |
| Envio | Operação futura de encaminhamento de um boletim individual; não cria tabela de status/histórico no MVP. |
| Auditoria | Ator, ação administrativa bem-sucedida sobre conta/permissão, entidade, horário e resultado, sem senha ou telefone completo. |

## Armazenamento privado

```text
files/                         # volume privado e persistente controlado pelo servidor
  <hash-curso>/<ano>/<período>/<hash-turma>/<id-interno>.pdf
```

O caminho é construído exclusivamente pelo servidor com um identificador interno único; não usa nome do aluno nem caminho fornecido pelo cliente. Matrícula não é usada como dado de domínio ou nome de arquivo. Arquivos permanecem inacessíveis por URL estática. Nesta etapa, somente PDFs individuais são mantidos; o PDF original do lote é descartado após processamento bem-sucedido.
