# Processamento síncrono por lote sem fila

> **Status: implementado.** Cada lote é processado sincronamente no ciclo da requisição. O frontend pode manter até três requisições de upload independentes em andamento; essa concorrência no cliente não torna assíncrono o processamento de cada lote. Envios WhatsApp também aguardam o resultado da chamada externa.

Cada upload representa um lote independente e atômico. O backend conclui validação, extração, transformação e persistência antes de responder; qualquer falha rejeita aquele lote e limpa os artefatos parciais. Não há fila, worker ou estado de tarefa recuperável. O cliente limita a três o número de requisições de upload simultâneas; a API continua processando cada requisição sincronamente.

Essa escolha mantém o fluxo operacional direto e a semântica de sucesso/falha por lote explícita. A alternativa de fila e workers foi rejeitada para esta versão porque ainda não há evidência de que a complexidade de execução assíncrona seja necessária.

Reavaliar a decisão se o harness de desempenho mostrar que o tempo excede os limites operacionais/proxy, ou se houver necessidade de retomar tarefas após reinício. A concorrência limitada do cliente não substitui essa avaliação. A operação também depende dos limites de execução e da disponibilidade do Neonize.
