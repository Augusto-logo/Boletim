# Fluxos e dados

Este documento registra os fluxos arquiteturais em alto nível. Envios são síncronos e não mantêm histórico de entrega; a auditoria registra cada tentativa. Em falhas incertas não há repetição automática.

## Tipos de conta

### Superusuário

- Conta única, provisionada por procedimento controlado (`make create_super_user`). Não há outras contas de gestão.
- Cadastra, edita, desativa, reativa e exclui permanentemente contas de Usuários e redefine senhas temporárias. A conta do Superusuário não pode ser desativada nem excluída.
- Envia PDF em lote e acompanha o processamento síncrono. Boletins válidos ficam disponíveis após o cadastro; o Superusuário pode excluir lotes de boletins.
- Configura o ano e o período letivo corrente.
- Configura e verifica a sessão institucional Neonize.
- Envia qualquer boletim disponível a um único telefone por solicitação, informando DDD e número local.
- Suas ações de gestão e as tentativas de envio ficam registradas na auditoria append-only.
- O painel apresenta o formulário de envio, o gerenciamento de boletins e o gerenciamento de Usuários com a contagem de usuários.

### Usuário

- Autentica com conta criada pelo Superusuário e define a senha inicial antes de acessar as demais páginas.
- Não acessa operações de gestão; depois da senha inicial, pode editar nome, username e senha próprios em “Meu perfil”.
- Consulta e envia qualquer boletim disponível no período corrente, sem restrição por Curso ou turma.
- Envia somente para o DDD e o número do Responsável informados no formulário.
- O painel apresenta o formulário de envio e o aviso de senha inicial.

### Responsável

- Recebe o boletim por WhatsApp.

## Fluxo de cadastro de lote

1. O Superusuário pode selecionar até 20 PDFs, com até 20 MB cada e 200 MB no total. O frontend envia cada arquivo em requisição independente, com no máximo três requisições simultâneas; um erro não cancela os outros arquivos.
2. Para cada arquivo, o backend valida permissão, tamanho e tipo, grava o upload temporariamente e mantém o processamento daquele lote síncrono.
3. O processador confirma que o arquivo é um PDF legível, não corrompido, e que contém um número par de páginas. Falha estrutural ou de leitura impede persistência parcial e limpa os artefatos da operação.
4. O pypdf examina a primeira dupla de páginas e a última dupla para garantir que os dados sejam consistentes.
5. Curso, turma e período extraídos das duas duplas são comparados. Se houver divergência, o sistema informa o Superusuário e não persiste o lote nem os PDFs individuais.
6. Se coincidir, o processador percorre o documento de duas em duas páginas, extraindo nome do aluno e gerando um PDF individual para cada dupla; as notas finais baixas do período vigente são coloridas e cada PDF recebe proteção AES-128.
7. Todos os PDFs individuais transformados são produzidos em área temporária privada. Erro estrutural, tabela não reconhecida ou falha de extração/colorização/criptografia impede persistência parcial e limpa os artefatos da operação.
8. O Curso extraído é procurado pelo nome normalizado. Se existir, é reutilizado; se não existir, é criado automaticamente na mesma transação do lote. Um lote rejeitado desfaz também o Curso criado nessa tentativa.
9. Depois do processamento integral, arquivos, Curso e metadados são persistidos atomicamente e disponibilizados imediatamente.
10. O endpoint retorna um resumo do lote. O frontend consulta separadamente os alunos, incluindo o ID do boletim individual, para preencher o formulário de envio.
11. O lote fica disponível imediatamente após o cadastro integral; não há etapa de revisão visual.

Dados acadêmicos são conferidos nas extremidades conforme a premissa de que o documento institucional contém uma só turma e período.

## Duplicidade e período corrente

- A identidade do conjunto de boletins é curso, turma, ano letivo e período (1, 2 ou 3); uma segunda carga para a mesma combinação é rejeitada como duplicada, sem substituir dados ou arquivos.
- A combinação deve ser única também no banco, protegendo contra uploads concorrentes.
- O primeiro upload de um Curso ainda não cadastrado cria o Curso; não é mais necessário cadastrá-lo previamente. A criação automática é auditada com origem `batch_import`.
- A configuração persistida de período corrente fornece o ano/período padrão para listagens que omitam ambos. Upload sempre usa ano e período extraídos do PDF; mudar o período corrente não altera registros existentes.
- Listagens do formulário de envio exigem curso e turma, além de Ano e período. Caso o Superusuário não tenha definido período corrente, o formulário não exibe boletins.

## Fluxo de envio implementado

1. O formulário carrega as opções autenticadas do período corrente; qualquer conta autenticada recebe todos os cursos com boletins disponíveis.
2. O usuário escolhe curso, turma e aluno. O formulário guarda o ID inteiro do boletim individual, pois nome de exibição pode se repetir.
3. Qualquer conta autenticada pode solicitar envio para qualquer boletim disponível; não há restrição por Curso ou turma. Pareamento, status e ping (teste de conectividade para o WhatsApp) permanecem exclusivos do Superusuário.
4. Cada solicitação tem um único PDF e um único destinatário. O formulário usa apenas o DDD e o número local do Responsável; não existe envio para o próprio usuário.
5. O frontend envia somente dígitos em E.164 brasileiro, por exemplo `5511999999999`; o backend valida e normaliza o telefone. A validação de interface exige DDD de dois dígitos e número local de oito ou nove dígitos.
6. `POST /api/v1/whatsapp/send-pdf` recebe `report_card_id` e `phone`. O backend consulta o registro e resolve o arquivo pelo caminho privado construído no servidor.
7. O `service` coordena o envio dos bytes do PDF a um único destino pelo cliente Neonize, com a legenda `Olá! 👋 Segue o boletim escolar do aluno *{nome}*. 📄 Para abrir o arquivo, consulte a senha com alguém da secretaria. 🔒`. A legenda usa o nome de exibição original, preserva acentos e sufixos de duplicidade e nunca inclui a senha. Se exceder 1024 caracteres, a operação falha sem truncar o nome e sem enviar o documento.
8. A API só responde sucesso após confirmação positiva da operação Neonize; isso confirma apenas a aceitação do envio, não a entrega nem a leitura do arquivo.
9. A tentativa é registrada na auditoria depois da chamada externa: `success` na aceitação, `failure` em falhas conhecidas e `uncertain` quando o provedor não confirma o resultado. Se apenas a gravação da auditoria falhar, o envio aceito é preservado e o erro vai para o log.
10. Em falha ou timeout sem confirmação, a API retorna erro/resultado incerto e não repete automaticamente. Não há histórico de entrega; a interface mantém o formulário preenchido para decisão manual do usuário.
11. O nome do anexo enviado usa o nome de exibição sanitizado do aluno e a extensão `.pdf`; o arquivo privado continua armazenado como `<ID_do_boletim>.pdf`.

## Dados principais

| Registro | Responsabilidade |
| --- | --- |
| Usuário | Nome opcional, credenciais, indicador de Superusuário e estado ativo. |
| Curso | Unidade canônica cadastrada pelo Superusuário ou criada automaticamente no upload e associada aos lotes. |
| Turma | Agrupamento de alunos dentro de curso e período letivo. |
| Período corrente | Ano e período usados como padrão em consultas sem período explícito. |
| Lote | Agrupamento de boletins individuais de um curso, turma e ano/período, criado por uma carga única. |
| Boletim individual | Nome original e nome de exibição do aluno, metadados acadêmicos e referência privada ao PDF de duas páginas. |
| Envio | Operação síncrona de encaminhamento de um boletim individual; a tentativa é auditada, mas não há tabela de entrega ou histórico de status. |
| Auditoria | Evento append-only com ator, ação, alvo, resultado, data/hora e metadados sanitizados. |

## Auditoria

- A tabela `audit_events` é append-only; `UPDATE` e `DELETE` são bloqueados por trigger no PostgreSQL.
- Ações de gestão gravam o evento na mesma transação da alteração; falhas são registradas em transação separada, depois do rollback. O envio é registrado depois da chamada externa.
- O ator e o alvo são snapshots por ID e rótulo, preservados após exclusões.
- Login, logout, falhas de autenticação e leitura/download de PDFs não são registrados.
- Senhas, tokens, telefone completo, conteúdo de PDF e stack traces não entram nos metadados; telefones são mascarados.

## Armazenamento privado

```text
files/                         # volume privado e persistente controlado pelo servidor
  <ID_do_boletim>.pdf
```

O caminho de armazenamento é construído exclusivamente pelo servidor com o ID do boletim individual; não usa nome do aluno nem caminho fornecido pelo cliente. O nome do anexo enviado por WhatsApp usa o nome de exibição sanitizado e não altera o nome interno do arquivo. Matrícula não é usada como dado de domínio ou nome de arquivo. Arquivos permanecem inacessíveis por URL estática. Nesta etapa, somente PDFs individuais são mantidos; o PDF original do lote é descartado após processamento bem-sucedido.
