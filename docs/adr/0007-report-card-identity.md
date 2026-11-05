# ADR 0007: Identificação provisória de boletins individuais

- **Status:** Decisão aceita
- **Data:** 2026-11-02

## Contexto

Um lote pode conter alunos homônimos. A interface precisa distinguir os nomes ao listar boletins. Nome, curso, turma e período são dados de apresentação/filtro e podem não identificar unicamente um boletim.

## Decisão provisória

Preservar o nome extraído do documento e criar um nome de exibição com sufixos numéricos para nomes iguais sem distinção entre maiúsculas e minúsculas no mesmo lote, como `Ana (1)` e `ana (2)`. A grafia original permanece em cada rótulo. A API identifica o boletim individual pelo ID inteiro do registro persistido; a listagem retorna esse ID para uso nas requisições de envio.

## Consequências

- A desambiguação de apresentação não altera o dado original extraído.
- O cadastro e os lotes já existentes precisam seguir a comparação de nomes sem distinção entre maiúsculas e minúsculas.
- O endpoint não assume que nome de exibição é uma identidade estável ou globalmente única.
- O ID inteiro é a identidade do registro do boletim individual nas operações da API; não é uma identidade de domínio do aluno e pode mudar se o registro for recriado.
- Nomes de exibição podem repetir entre lotes e não devem ser usados como identificador para obter ou enviar o PDF.
- Matrícula não será adotada como identificador de domínio nesta decisão.
