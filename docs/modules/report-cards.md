# Módulo `report-cards`

## Objetivo e escopo atual

O módulo cadastra boletins individuais a partir de um PDF institucional em lote e fornece metadados para consulta e envio por WhatsApp.

## Carga de boletins

- Somente Administradores podem enviar um PDF de até 20 MB.
- O PDF contém duas páginas por aluno; curso, turma, ano e período são extraídos do documento, não do formulário.
- O processamento é síncrono e integral: PDF inválido, dados acadêmicos inconsistentes ou falha na extração de qualquer aluno rejeitam toda a carga.
- Um lote identifica curso, turma, ano e período. Uma segunda carga para a mesma combinação retorna `409 Conflict` com `Dados duplicados, lote já enviado`; não há substituição ou versionamento.
- O cadastro persiste um registro por boletim individual. O PDF original é descartado após sucesso; os PDFs individuais ficam em volume privado persistente.
- O volume é montado no backend em `/data/report-cards` por padrão; `REPORT_CARD_STORAGE_DIR` permite configurar outro caminho dentro do container.
- Boletins são disponibilizados imediatamente após o processamento completo. Revisão visual, arquivamento e exclusão individual de lotes são adiados.

## Consulta e período corrente

- Administradores e Professores autenticados podem listar boletins por ID de curso e turma. Professores só acessam cursos atribuídos.
- A listagem retorna ID inteiro do boletim individual, nome canônico atual do curso, turma, ano, período e nome de exibição do aluno; não expõe caminhos de filesystem nem PDF. Nomes podem se repetir, por isso não identificam boletins de forma estável.
- Ano e período devem ser informados juntos ou omitidos juntos. Quando omitidos, a listagem usa o período corrente persistido.
- Administradores consultam e alteram o período corrente. Até sua configuração inicial, consultas sem período retornam erro claro. Upload sempre usa os dados extraídos do PDF, independentemente do período corrente.
- Alterar o período corrente não modifica boletins já cadastrados.

## Endpoints

- `POST /api/v1/report-cards/batches`: upload multipart de `file` PDF, somente Administrador; retorna `201` com resumo do lote.
- `GET /api/v1/report-cards?course_id=…&class_name=…&academic_year=…&academic_term=…`: requer usuário autenticado. Curso e turma são obrigatórios; ano e período devem ser fornecidos juntos ou omitidos juntos.
- `GET /api/v1/report-cards/current-period`: consulta autenticada da configuração corrente; retorna `404` se ainda não configurada.
- `PUT /api/v1/report-cards/current-period`: cria ou atualiza o período corrente, somente Administrador, com `academic_year` e `academic_term` no corpo.
- Upload de lote duplicado retorna `409`; arquivo maior que 20 MB retorna `413`; tipo de conteúdo inválido retorna `415`; PDF ou dados acadêmicos inválidos retornam `422`.
- O curso extraído deve corresponder ao nome normalizado de um Curso cadastrado; comparação ignora caixa e espaços, mas não diferenças ortográficas. Curso inexistente rejeita o lote sem persistência.
- Lotes usam FK de curso e a combinação `(course_id, class_name, academic_year, academic_term)` é única.

## Identidade do aluno

O nome extraído é preservado. Para homônimos dentro do lote, nomes de exibição recebem sufixos numéricos, por exemplo `Nome (1)` e `Nome (2)`. A API usa o ID inteiro do registro do boletim individual para obter/enviar o PDF, conforme a ADR 0007.
