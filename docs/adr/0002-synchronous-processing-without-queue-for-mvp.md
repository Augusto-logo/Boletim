# Processamento síncrono sem fila no MVP

O volume esperado é baixo (aproximadamente 40 boletins por lote) e o operador aceita aguardar cada operação; por isso o MVP processa uploads e envios de forma síncrona e serializada, sem Celery ou Redis. Se medições mostrarem gargalo ou necessidade de retomada de tarefas após reinício, reavaliar worker e broker como decisão arquitetural separada.
