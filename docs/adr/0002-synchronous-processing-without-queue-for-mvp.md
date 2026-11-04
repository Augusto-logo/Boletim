# Processamento síncrono sem fila no MVP

> **Status: implementado no backend.** Esta decisão orienta os fluxos síncronos de lote e envio; a operação ainda deve observar limites de execução e disponibilidade do Neonize.

O volume esperado é baixo (aproximadamente 40 boletins por lote) e o operador aceita aguardar cada operação; por isso a proposta para o MVP é processar uploads e envios de forma síncrona e serializada, sem Celery ou Redis. Se medições mostrarem gargalo ou necessidade de retomada de tarefas após reinício, reavaliar worker e broker como decisão arquitetural separada.
