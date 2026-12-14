# Processamento e armazenamento de PDFs

## Biblioteca

O projeto usa `pdfplumber` para extrair texto ordenado e localizar geometricamente a tabela e as células das notas finais do período acadêmico vigente (`NF1`, `NF2`, `F3` e `MFD/Conceito`, conforme o boletim); `pypdf` mantém o fatiamento, aplica o preenchimento por trás do texto, cifra os arquivos individuais com AES-128 e grava os bytes finais. Nenhuma biblioteca faz OCR; PDFs sem camada de texto suficiente são rejeitados.

Referências: [documentação pypdf](https://pypdf.readthedocs.io/en/stable/), [extração de texto](https://pypdf.readthedocs.io/en/stable/user/extract-text.html), [merge/split e append de páginas](https://pypdf.readthedocs.io/en/stable/user/merging-pdfs.html), [anotações](https://pypdf.readthedocs.io/en/stable/user/adding-pdf-annotations.html).

## Contrato assumido do documento de entrada

- PDF institucional digital, com texto selecionável.
- Duas páginas consecutivas por aluno.
- Um único curso, turma e período por arquivo de entrada.
- Dados acadêmicos são extraídos da primeira dupla e da última dupla para comparação.
- Nome de cada aluno é extraído de cada dupla de página enquanto ela é separada.
- É extraído o período anual no formato `YYYY` e um de três períodos (1, 2, 3).

## Algoritmo conceitual

1. Validar formato, limite de upload e contagem de páginas par.
2. Abrir o documento com `pypdf` para validação/fatiamento e com `pdfplumber` para extração ordenada, reconhecimento de tabela/cabeçalho e coordenadas de notas.
3. Extrair curso/turma/período e comparar as referências de início e fim.
4. Em caso de divergência: informar o Superusuário de que o PDF contém dados de alunos/turmas incompatíveis; não persistir metadados nem PDFs individuais.
5. Se coincidir, percorrer os índices `0, 2, 4, ...`; montar um PDF individual de cada par e extrair o nome do aluno.
6. Reconhecer as colunas finais do período vigente (`NF1`, `NF2`, `F3` e `MFD/Conceito`, conforme aplicável) nas duas páginas. Colorir com vermelho claro somente células cujo valor satisfaça `0 < nota < 5,9`; vírgula e ponto são aceitos. Vazio, hífen, zero, notas ≥ 5,9 e colunas intermediárias não recebem cor. Tabela continuada na página 2 usa cabeçalho repetido; linha `Total` e legenda são ignoradas.
7. Falhar o lote se nome/cabeçalho/tabela não for reconhecido ou se houver mais de duas páginas por aluno; nenhuma publicação parcial. Valores preenchidos inválidos não são uma regra adicional de rejeição nesta versão, salvo quando impedem reconhecer corretamente a tabela/célula.
8. Criptografar cada PDF após a colorização com AES-128, senha de abertura `sje<ano><período>` e senha de proprietário aleatória não persistida. Impressão, cópia e acessibilidade ficam permitidas.
9. Produzir todos os arquivos temporários em área privada.
10. Resolver o curso cadastrado pelo nome normalizado (caixa e espaços); não há aproximação ortográfica. Persistir todos os arquivos e registros com limpeza compensatória se uma etapa falhar.
11. Disponibilizar os boletins após o processamento integral, sem etapa de revisão visual.

A biblioteca lê a estrutura PDF, mas o arquivo não possui necessariamente uma camada semântica formal. Extração e parsing de labels têm de ser testados contra o formato institucional real. Não codificar posição de lista arbitrária sem testes que detectem mudança de template.

## Consistência dos metadados

Curso/turma/período da primeira e última dupla devem coincidir. A regra assume que todo documento pertence a uma turma. A comparação de extremidades é uma validação de consistência acordada, não prova formal sobre cada página intermediária.

## Persistência

Banco armazena ID do curso, turma, ano/período, nomes original e de exibição do aluno, lote e referência ao PDF. Binários individuais vivem num volume Docker privado persistente, fora do Nginx static root e sem URL previsível. O backend usa `/data/report-cards` por padrão, configurável por `REPORT_CARD_STORAGE_DIR`. O PDF original do lote não é mantido.

```text
<volume>/<ID_do_boletim>.pdf
```

O caminho usa ID interno único e não incorpora nome do aluno ou dados recebidos do cliente. Nome de download/envio não inclui matrícula. Nomes homônimos iguais sem distinção entre maiúsculas e minúsculas recebem sufixos numéricos no nome de exibição (por exemplo, `Ana (1)` e `ana (2)`), preservando a grafia original extraída. A regra deve ser aplicada também aos boletins já cadastrados.

## Disponibilização, duplicidade e exclusão

- Não há revisão visual nem confirmação explícita de disponibilização; o lote válido fica disponível após persistência integral.
- Uma segunda carga para curso/turma/ano/período já existente é rejeitada com conflito; não há versionamento ou substituição nesta etapa.
- O Superusuário pode excluir lotes individualmente. Não há arquivamento de lotes; excluir um curso também remove seus lotes, boletins e PDFs, e a resposta informa contagens e falhas parciais.

## Listagem e período corrente

- A listagem exige curso e turma. Ano e período são aceitos em conjunto; se omitidos, o período corrente persistido é usado.
- A configuração do período corrente é administrada por endpoint protegido. Uma consulta sem ano/período falha se a configuração inicial ainda não tiver sido definida.
- Qualquer conta autenticada pode listar boletins de qualquer Curso.
- A listagem retorna ID do boletim, nome de exibição, curso, turma, ano e período. O PDF individual é armazenado como `<ID_do_boletim>.pdf`.

## Transformação e proteção

O pipeline híbrido transforma cada par antes da persistência: `pdfplumber` detecta cabeçalhos, conteúdo e coordenadas nas duas páginas; `pypdf` insere o preenchimento atrás do texto, fatia e aplica AES-128. A senha de abertura é `SJE<ano><período>`, derivada do período do lote e não armazenada; a senha de proprietário aleatória só existe durante a geração. Nenhuma senha é registrada em log ou auditoria. A listagem administrativa de lotes deriva novamente a senha de abertura a partir do ano e período persistidos. O processamento ocorre antes da persistência integral; qualquer falha de processamento rejeita o lote e limpa os artefatos temporários.
