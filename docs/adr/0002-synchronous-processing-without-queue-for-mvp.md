# Processamento síncrono sem fila no MVP

> **Status: requisito futuro, não implementado.** Esta decisão orienta o desenho futuro dos fluxos de lote e envio. Nenhum processamento de negócio ou integração Neonize está implementado nesta etapa.

O volume esperado é baixo (aproximadamente 40 boletins por lote) e o operador aceita aguardar cada operação; por isso a proposta para o MVP é processar uploads e envios de forma síncrona e serializada, sem Celery ou Redis. Se medições mostrarem gargalo ou necessidade de retomada de tarefas após reinício, reavaliar worker e broker como decisão arquitetural separada.
