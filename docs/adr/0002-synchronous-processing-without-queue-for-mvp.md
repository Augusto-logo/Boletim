# Processamento síncrono sem fila no MVP

> **Status: parcialmente substituído.** FastAPI aguarda a resposta positiva da operação Neonize, serializada pelo lock do client único, antes de responder ao cliente. Não há Celery/Redis, fila separada, tabela de status ou retry automático no MVP. A regra de cadastro/processamento síncrono de lotes permanece. Consulte `../architecture.md`.

O volume esperado é baixo (aproximadamente 40 boletins por lote) e o operador aceita aguardar cada operação; por isso o MVP processa uploads e envios de forma síncrona e serializada, sem Celery ou Redis. Se medições mostrarem gargalo ou necessidade de retomada de tarefas após reinício, reavaliar worker e broker como decisão arquitetural separada.
