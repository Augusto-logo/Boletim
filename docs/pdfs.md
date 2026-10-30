# Processamento e armazenamento de PDFs

## Biblioteca

Usar **pypdf** no MVP para ler metadados/texto, contar páginas e separar páginas em PDFs individuais. Não usar OCR inicialmente. Se um PDF tiver apenas imagens e não oferecer camada de texto suficiente, rejeitar a importação com indicação de que OCR não faz parte da primeira versão.

O mesmo pypdf pode ser avaliado para futura marcação de texto/retângulos quando regras e layout das notas forem definidos. A marcação não faz parte do MVP; qualquer mudança visual futura exige protótipo e validação nos leitores de PDF usados pela instituição.

Referências: [documentação pypdf](https://pypdf.readthedocs.io/en/stable/), [extração de texto](https://pypdf.readthedocs.io/en/stable/user/extract-text.html), [merge/split e append de páginas](https://pypdf.readthedocs.io/en/stable/user/merging-pdfs.html), [anotações](https://pypdf.readthedocs.io/en/stable/user/adding-pdf-annotations.html).

## Contrato assumido do documento de entrada

- PDF institucional digital, com texto selecionável.
- Duas páginas consecutivas por aluno.
- Um único curso, turma e período por arquivo de entrada.
- Dados acadêmicos são extraídos da primeira dupla e da última dupla para comparação.
- A primeira página da última dupla corresponde ao índice `page_count - 2` quando se usa indexação iniciada em zero; a página final é complementar.
- Nome de cada aluno é extraído de cada dupla enquanto ela é separada.
- Período anual tem um ano e um de três períodos (1, 2, 3).
- Matrícula é ignorada no domínio e nos nomes de arquivos.

## Algoritmo conceitual

1. Validar formato, limites configuráveis e contagem de páginas par.
2. Abrir o documento com pypdf e extrair texto necessário da primeira e da penúltima páginas, além de conferir a segunda/última como parte das duplas.
3. Extrair curso/turma/período e comparar as referências de início e fim.
4. Em caso de divergência: informar administrador de que o PDF contém dados de alunos/turmas incompatíveis; não persistir metadados nem PDFs individuais.
5. Se coincidir, percorrer os índices `0, 2, 4, ...`; montar um PDF individual de cada par de páginas e extrair o nome do aluno da primeira página da dupla.
6. Falhar o lote se o nome não for identificado em qualquer dupla; nenhuma publicação parcial.
7. Produzir todos os arquivos temporários em área privada.
8. Persistir todos os arquivos e registros como lote pendente de conferência, com limpeza compensatória se uma etapa de persistência falhar.
9. Exibir resumo e amostra para o administrador; só a confirmação disponibiliza o lote.

A biblioteca lê a estrutura PDF, mas o arquivo não possui necessariamente uma camada semântica formal. Extração e parsing de labels têm de ser testados contra o formato institucional real. Não codificar posição de lista arbitrária sem testes que detectem mudança de template.

## Consistência dos metadados

Curso/turma/período da primeira e última dupla devem coincidir. A regra assume que todo documento pertence a uma turma. A comparação de extremidades e a conferência visual são checks acordados; não inspecionam semanticamente cada página intermediária para provar curso/turma.

## Persistência

Banco armazena curso, turma, ano/período, aluno, lote, versão, estado e referência ao PDF. Binários vivem num volume privado, fora do Nginx static root e sem URL previsível. Hierarquia inicial:

```text
<volume>/<curso>/<ano>/<período>/<turma>/<UUID>.<nome-aluno>.pdf
```

Curso/turma/nome são sanitizados para uso no filesystem; UUID previne colisão. Nome de download/envio remove UUID e não inclui matrícula.

## Revisão, versão e exclusão

- Lote válido é persistido em estado pendente, invisível a professores.
- Tela mostra metadados, contagens, lista completa de alunos, warnings e amostras inline autenticadas.
- Confirmar libera os boletins; excluir lote pendente apaga os arquivos e metadados permanentemente.
- Upload para combinação já existente gera nova versão pendente; versão vigente permanece; confirmação da nova arquiva a anterior.
- Soft delete de lotes confirmados é reversível; hard delete exige confirmação explícita e remove documentos e metadados relacionados.

## Futuro: grifo de notas

Grifo está fora do MVP e depende de regras acadêmicas ainda não especificadas. pypdf suporta highlight annotation e rectangle annotation, mas ambas dependem de coordenadas conhecidas; localizar uma célula de tabela automaticamente exige entender o layout e pode demandar outra ferramenta. Para marcação futura:

- identificar notas e áreas/células por texto e coordenadas;
- decidir entre anotação de destaque no texto, borda de célula ou preenchimento transparente;
- verificar que anotações são renderizadas pelos leitores e no PDF recebido pelo WhatsApp;
- guardar original/versão transformada conforme política que será decidida nesse momento.
