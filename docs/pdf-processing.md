# Processamento e armazenamento de PDFs

## Biblioteca

O projeto usa `pypdf` para processar PDFs, ler metadados, extrair texto, contar páginas e separar páginas em PDFs individuais. A biblioteca não faz OCR; PDFs sem camada de texto suficiente são rejeitados na importação.

Durante o fatiamento, o sistema identifica e colore as células de notas baixas no modelo institucional suportado. O preenchimento é incorporado ao conteúdo do PDF, antes do texto e das linhas originais da tabela.

Referências: [documentação pypdf](https://pypdf.readthedocs.io/en/stable/), [extração de texto](https://pypdf.readthedocs.io/en/stable/user/extract-text.html), [merge/split e append de páginas](https://pypdf.readthedocs.io/en/stable/user/merging-pdfs.html), [anotações](https://pypdf.readthedocs.io/en/stable/user/adding-pdf-annotations.html).

## Contrato assumido do documento de entrada

- PDF institucional digital, com texto selecionável.
- Duas páginas consecutivas por aluno.
- No modelo suportado, a primeira página de cada dupla contém a tabela de notas e a segunda contém sua legenda.
- A tabela de notas segue o modelo SUAP do arquivo de referência `docs/SJIT-Nutrition.pdf`, em página A4 paisagem e com colunas `N1E`, `N2E` e `N3`.
- Um único curso, turma e período por arquivo de entrada.
- Dados acadêmicos são extraídos da primeira dupla e da última dupla para comparação.
- Nome de cada aluno é extraído de cada dupla de página enquanto ela é separada.
- É extraido o período anual no formato `YYYY` e um de três períodos (1, 2, 3).

## Algoritmo conceitual

1. Validar formato, limites configuráveis e contagem de páginas par.
2. Abrir o documento com pypdf e extrair texto necessário da primeira e da penúltima página para identificar curso, turma e período do lote.
3. Extrair curso/turma/período e comparar as referências de início e fim.
4. Em caso de divergência: informar administrador de que o PDF contém dados de alunos/turmas incompatíveis; não persistir metadados nem PDFs individuais.
5. Se coincidir, percorrer os índices `0, 2, 4, ...`; montar um PDF individual de cada par de páginas e extrair o nome do aluno da primeira página da dupla.
6. Localizar as notas nas colunas `N1E`, `N2E` e `N3` da primeira página de cada dupla. Grifar a célula inteira com vermelho claro se o valor numérico for maior que `0,0` e menor que `5,9`; vírgula e ponto decimal são aceitos. Médias, recuperação e as demais notas ficam fora da regra.
7. Células vazias ou com `-` representam ausência de nota e ficam sem grifo. Um valor preenchido que não puder ser interpretado, uma célula ou uma estrutura de tabela não reconhecida faz o lote falhar sem persistência parcial.
8. Incorporar os preenchimentos no conteúdo da página para que o grifo faça parte do PDF entregue por WhatsApp e por download.
9. Falhar o lote se o nome não for identificado em qualquer dupla; nenhuma publicação parcial.
10. Produzir todos os arquivos temporários em área privada.
11. Resolver o curso cadastrado pelo nome normalizado (caixa e espaços); não há aproximação ortográfica. Persistir todos os arquivos e registros com limpeza compensatória se uma etapa falhar.
12. Disponibilizar os boletins após o processamento integral, sem etapa de revisão visual.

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

## Grifo de notas

A extração usa os operadores de texto e a geometria da tabela do modelo SUAP de referência. O suporte valida as dimensões da página e os cabeçalhos/posições esperados; outro layout é rejeitado em vez de produzir marcações potencialmente incorretas. O grifo é feito apenas nas notas `N1E`, `N2E` e `N3`, com intervalo estrito `0,0 < nota < 5,9`; a origem do lote continua sendo descartada após o processamento bem-sucedido e apenas os PDFs individuais marcados são mantidos.
