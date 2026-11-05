# Fluxos e dados

Este documento registra os fluxos arquiteturais em alto nível. Envios são síncronos e não mantêm histórico nem estado de entrega; em falhas incertas não há repetição automática.

## Papéis

### Administrador

- Existem várias contas Administradoras possíveis, incluindo uma conta Superusuária provisionada por procedimento controlado. Administradores cadastram Professores, definem credenciais iniciais e administram cursos atribuídos.
- Pode criar professor sem curso atribuído; essa conta pode autenticar, mas não encontra boletins para enviar.
- Edita dados e atribuições de Curso de Professores, desativa ou reativa contas e pode excluir permanentemente contas elegíveis. A exclusão remove sessões e vínculos da conta, mas preserva Cursos e registros acadêmicos.
- Envia PDF em lote e acompanha o processamento síncrono. Boletins válidos ficam disponíveis após o cadastro; Administradores podem excluir lotes. Não há conferência visual nem arquivamento.
- Configura o período letivo corrente usado por consultas que não informem ano e período.
- Configura e verifica a sessão institucional Neonize.
- Pode solicitar envio de um boletim a um único telefone por solicitação, independentemente do curso/turma.
- A área operacional do Administrador apresenta seções de gerenciamento de Professores e de boletins; tarefas com várias etapas podem abrir páginas próprias.

### Professor

- Autentica com conta criada pelo Administrador e define a senha inicial antes de acessar as demais páginas.
- Não acessa operações administrativas; depois da senha inicial, pode editar nome, username, telefone e senha próprios em “Meu perfil”. O perfil não exibe a configuração do período letivo corrente.
- Seu fluxo principal de envio fica numa página própria; tarefas rápidas podem usar modais.
- Consulta somente boletins dos cursos atribuídos ao seu perfil; essa autorização também é verificada no envio.
- Abre o formulário pelo cartão no painel e seleciona curso, turma e aluno nos controles dependentes do período corrente.
- Pode enviar para o número de WhatsApp do próprio perfil ou informar o DDD e o número local do Responsável.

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
10. O lote fica disponível imediatamente após o cadastro integral; não há etapa de revisão visual.

Dados acadêmicos são conferidos nas extremidades conforme a premissa de que o documento institucional contém uma só turma e período. A comparação de extremidades é uma validação acordada, não prova formal sobre cada página intermediária.

## Duplicidade e período corrente

- A identidade do conjunto de boletins é curso, turma, ano letivo e período (1, 2 ou 3); uma segunda carga para a mesma combinação é rejeitada como duplicada, sem substituir dados ou arquivos.
- A combinação deve ser única também no banco, protegendo contra uploads concorrentes.
- A configuração persistida de período corrente fornece o ano/período padrão para listagens que omitam ambos. Upload sempre usa ano e período extraídos do PDF; mudar o período corrente não altera registros existentes.
- Listagens exigem curso e turma. Ano e período devem ser informados juntos ou ambos omitidos; omitidos, usa-se a configuração corrente. Sem configuração corrente, a consulta sem período falha claramente.
- A regra anterior de criar versões para a mesma combinação acadêmica foi substituída por rejeição de duplicidade neste fluxo.

## Fluxo de envio implementado

1. O formulário carrega as opções autenticadas do período corrente; Administradores recebem cursos com boletins disponíveis e Professores recebem somente cursos atribuídos.
2. O usuário escolhe curso, turma e aluno. A alteração de curso limpa turma e aluno; a alteração de turma limpa aluno. O formulário guarda o ID inteiro do boletim individual, pois nome de exibição pode se repetir.
3. Administradores podem solicitar envio para qualquer boletim disponível. Professores só podem enviar boletins de cursos atribuídos; pareamento, status e ping permanecem exclusivos de Administradores.
4. Cada solicitação tem um único PDF e um único destinatário. “Enviar para mim” usa o telefone do perfil; “Enviar para responsável” usa DDD e número local. Ambas chamam o mesmo endpoint de envio.
5. O telefone do perfil é opcional e armazenado em E.164 com `+`. Para chamadas de envio, o frontend envia somente dígitos em E.164 brasileiro, por exemplo `5511999999999`; o backend valida e normaliza o telefone. A validação de interface do telefone do Responsável exige DDD de dois dígitos e número local de oito ou nove dígitos.
   - A API autenticada oferece consulta do próprio perfil para obter o telefone opcional.
6. `POST /api/v1/whatsapp/send-pdf` recebe `report_card_id` e `phone`. O backend consulta o registro e resolve o arquivo pelo caminho privado construído no servidor; nunca aceita caminho de filesystem do cliente.
7. O service coordena o envio dos bytes do PDF a um único destino pela integração Neonize e pela sessão institucional única.
8. A API só responde sucesso após confirmação positiva da operação Neonize; isso confirma aceitação do envio, não entrega nem leitura. A interface mostra o resultado por cinco segundos.
9. Em falha ou timeout sem confirmação, a API retorna erro/resultado incerto e não repete automaticamente. Não há histórico persistente de envio; a interface mantém o formulário preenchido para decisão manual do usuário.
10. O nome do anexo enviado usa o nome de exibição sanitizado do aluno e a extensão `.pdf`; o arquivo privado continua armazenado como `<ID_do_boletim>.pdf`.

## Dados principais

| Registro | Responsabilidade |
|---|---|
| Usuário | Nome opcional, credenciais, papel, estado ativo e telefone WhatsApp opcional. |
| Curso | Unidade canônica cadastrada pelo Administrador, associada aos lotes e usada para limitar a autorização dos Professores. |
| Turma | Agrupamento de alunos dentro de curso e período letivo. |
| Período corrente | Ano e período usados como padrão em consultas sem período explícito. |
| Lote | Agrupamento de boletins individuais de um curso, turma e ano/período, criado por uma carga única. |
| Boletim individual | Nome original e nome de exibição do aluno, metadados acadêmicos e referência privada ao PDF de duas páginas. |
| Envio | Operação síncrona de encaminhamento de um boletim individual; não cria tabela de status ou histórico nesta versão. |

## Armazenamento privado

```text
files/                         # volume privado e persistente controlado pelo servidor
  <ID_do_boletim>.pdf
```

O caminho de armazenamento é construído exclusivamente pelo servidor com o ID do boletim individual; não usa nome do aluno nem caminho fornecido pelo cliente. O nome do anexo enviado por WhatsApp usa o nome de exibição sanitizado e não altera o nome interno do arquivo. Matrícula não é usada como dado de domínio ou nome de arquivo. Arquivos permanecem inacessíveis por URL estática. Nesta etapa, somente PDFs individuais são mantidos; o PDF original do lote é descartado após processamento bem-sucedido.
