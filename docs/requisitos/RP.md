# Restrições de projeto

Restrições que orientam a solução e não descrevem funcionalidades nem qualidades do produto. RP01 é a restrição existente ajustada nesta versão; nenhuma outra é criada.

**Status:** `Implementado` (há evidência no código), `Parcial` (parte do comportamento existe) ou `Pendente` (não implementado).
**Classificação:** `Restrição de Projeto`.

| ID | Módulo | Requisito | Descrição | Classificação | Status |
|---|---|---|---|---|---|
| RP01 | Processamento | Processamento síncrono por lote | Processar cada lote de PDFs de forma síncrona, sem fila ou worker externo: o upload só retorna após a conclusão integral do processamento, e o lote fica disponível apenas se todas as etapas forem bem-sucedidas. | Restrição de Projeto | Parcial |

A restrição deve ser reavaliada se as medições de desempenho indicarem gargalo ou necessidade de retomada após reinício.
