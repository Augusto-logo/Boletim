# Módulo `report-cards`

## Objetivo e escopo atual

O módulo cadastra boletins individuais a partir de um PDF institucional em lote e fornece metadados para consulta e envio por WhatsApp.

## Carga de boletins

- Somente o Superusuário pode enviar um PDF de até 20 MB; a interface aceita seleção de até 20 arquivos/200 MB e mantém no máximo três requisições concorrentes. A falha de um arquivo não cancela os demais.
- O PDF contém duas páginas por aluno; curso, turma, ano e período são extraídos do documento, não do formulário.
- O processamento de cada lote é síncrono e atômico: PDF inválido, dados acadêmicos inconsistentes ou falha em extração, colorização ou criptografia rejeitam aquele lote sem persistência parcial.
- Um lote identifica curso, turma, ano e período. Uma segunda carga para a mesma combinação retorna `409 Conflict` com `Dados duplicados, lote já enviado`; não há substituição ou versionamento.
- O Curso extraído é reutilizado quando o nome normalizado já existe; caso contrário, é criado automaticamente na mesma transação do lote. Um lote rejeitado não deixa Curso órfão.
- O cadastro persiste um registro por boletim individual. O PDF original é descartado após sucesso; os PDFs individuais ficam em volume privado persistente.
- Notas finais baixas do período vigente são coloridas antes da proteção AES-128; a senha derivada é mostrada somente na gestão do lote e não é persistida. Consulte [processamento de PDFs](../pdf-processing.md).
- O volume é montado no backend em `/data/report-cards` por padrão; `REPORT_CARD_STORAGE_DIR` permite configurar outro caminho dentro do container.
- Boletins são disponibilizados imediatamente após o processamento completo, sem etapa de conferência visual. Não há arquivamento: o Superusuário pode excluir lotes cadastrados; a exclusão também remove os boletins individuais e seus PDFs, sem excluir o Curso.
- Se um PDF não puder ser removido, os registros correspondentes permanecem no lote. A resposta informa as remoções e pendências, permitindo nova tentativa; PDFs já ausentes não impedem a exclusão do registro correspondente.
- Como o filesystem e o banco não compartilham uma transação, uma falha ao remover registros após apagar arquivos pode deixar boletins sem PDF. A resposta sinaliza o erro e mantém os registros pendentes para nova tentativa.
- A importação bem-sucedida registra `batch.import` com o lote como alvo e a contagem de boletins. A exclusão registra `batch.delete` com `success` ou `failure`, incluindo contagens e erros; exclusões parciais não apagam eventos anteriores.

## Consulta e período corrente

- Qualquer conta autenticada pode listar boletins por ID de curso e turma, sem restrição por Curso.
- A listagem retorna ID inteiro do boletim individual, nome canônico atual do curso, turma, ano, período e nome de exibição do aluno; não expõe caminhos de filesystem nem PDF. Nomes podem se repetir, por isso não identificam boletins de forma estável.
- Ano e período devem ser informados juntos ou omitidos juntos. Quando omitidos, a listagem usa o período corrente persistido.
- O Superusuário consulta e altera o período corrente; qualquer conta autenticada pode consultá-lo. Até sua configuração inicial, consultas sem período retornam erro claro. Upload sempre usa os dados extraídos do PDF, independentemente do período corrente.
- Alterar o período corrente não modifica boletins já cadastrados.

## Endpoints

- `POST /api/v1/report-cards/batches`: upload multipart de `file` PDF, somente Superusuário; retorna `201` com resumo do lote. O primeiro upload de um Curso ainda não cadastrado cria o Curso automaticamente.
- `GET /api/v1/report-cards/batches`: lista todos os lotes, incluindo lotes sem boletins individuais, com contagem de boletins; somente Superusuário.
- `DELETE /api/v1/report-cards/batches/{batch_id}`: exclui um lote e os boletins individuais/PDFs associados, somente Superusuário; retorna contagens e erros caso a exclusão fique parcial.
- `GET /api/v1/report-cards/options`: requer autenticação; retorna cursos, turmas e alunos com boletins no período corrente, sem restrição por Curso. Retorna `409` se o período corrente não estiver configurado.
- `GET /api/v1/report-cards?course_id=…&class_name=…&academic_year=…&academic_term=…`: requer usuário autenticado. Curso e turma são obrigatórios; ano e período devem ser fornecidos juntos ou omitidos juntos.
- `GET /api/v1/report-cards/current-period`: consulta autenticada da configuração corrente; retorna `404` se ainda não configurada.
- `PUT /api/v1/report-cards/current-period`: cria ou atualiza o período corrente, somente Superusuário, com `academic_year` e `academic_term` no corpo.
- Upload de lote duplicado retorna `409`; arquivo maior que 20 MB retorna `413`; tipo de conteúdo inválido retorna `415`; PDF ou dados acadêmicos inválidos retornam `422`.
- Não há mais rejeição por “curso não cadastrado”: o nome extraído é normalizado para reutilizar um Curso existente ou criar um novo. A comparação ignora caixa e espaços, mas não diferenças ortográficas.
- Lotes usam FK de curso e a combinação `(course_id, class_name, academic_year, academic_term)` é única.

## Identidade do aluno

O nome extraído é preservado. Para nomes iguais sem distinção entre maiúsculas e minúsculas dentro do lote, nomes de exibição recebem sufixos numéricos, por exemplo `Ana (1)` e `ana (2)`. A regra vale também para lotes já cadastrados. A API usa o ID inteiro do registro do boletim individual para obter/enviar o PDF, conforme a ADR 0007.

## Formulário de envio

- Os cartões “Formulário de envio de boletins” nos painéis do Superusuário e do Usuário abrem o formulário de envio.
- Os seletores de curso, turma e aluno são dependentes e usam as opções da consulta autenticada. A seleção do aluno guarda o ID do boletim individual.
- O único botão “Enviar” usa DDD e número local digitados; não existe envio para o próprio usuário. O frontend exige DDD com 2 dígitos e telefone local com 8 ou 9; a validação final permanece no backend.
- O nome do PDF anexado ao envio por WhatsApp usa o nome de exibição sanitizado do aluno mais `.pdf`, preservando acentos e espaços, substituindo caracteres de controle e separadores de caminho por `_`, e removendo espaços ou pontos no fim. O nome do arquivo no armazenamento privado continua sendo `<ID_do_boletim>.pdf`.
- Não há histórico de entrega nem status de leitura nesta versão. A auditoria registra a tentativa de envio como `success`, `failure` ou `uncertain`, com o telefone mascarado; resposta positiva do WhatsApp indica aceitação, não entrega ou leitura.
- O envio inclui uma legenda com o nome de exibição do aluno e instrução para consultar a senha na secretaria. A senha do PDF não é enviada na legenda; nomes que excedem o limite de 1024 caracteres são rejeitados sem truncamento.
- O Superusuário consulta essas tentativas e as demais ações de gestão pela tela “Auditoria” (`/auditoria`), com filtros por ator, ação, resultado, tipo de alvo, intervalo de datas e busca textual.
- “Limpar” remove seleções e número local, mas preserva o DDD enquanto o formulário estiver montado. Após sucesso, o formulário é limpo pela mesma regra. Erros mantêm os dados preenchidos.
- O resultado de sucesso ou erro some após cinco segundos.
