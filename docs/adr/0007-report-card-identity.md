# ADR 0007: Identificação provisória de boletins individuais

- **Status:** Decisão provisória aceita; identidade para obtenção do PDF pendente
- **Data:** 2026-11-02

## Contexto

Um lote pode conter alunos homônimos. A interface precisa distinguir os nomes ao listar boletins, mas o fluxo atual ainda não inclui a rota que obtém ou envia o PDF individual. Usar apenas curso, turma e nome pode ser ambíguo, inclusive quando existem boletins de períodos diferentes.

## Decisão provisória

Preservar o nome extraído do documento e criar um nome de exibição com sufixos numéricos para homônimos no mesmo lote, como `Nome (1)` e `Nome (2)`. A listagem atual usa o nome de exibição e não define ainda o identificador da requisição futura para obter o PDF.

## Consequências

- A desambiguação de apresentação não altera o dado original extraído.
- O endpoint futuro não deve assumir que nome de exibição é uma identidade estável ou globalmente única.
- Antes de implementar a obtenção/envio do PDF individual, decidir o identificador do boletim e atualizar esta ADR; opções incluem ID opaco do registro ou uma identidade acadêmica estável, caso disponível e autorizada.
- Matrícula não será adotada como identificador de domínio nesta decisão.
