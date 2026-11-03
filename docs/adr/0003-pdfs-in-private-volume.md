# PDFs em volume privado

> **Status: parcialmente implementado.** O backend persiste PDFs individuais em volume privado; operações de envio e gestão do ciclo de vida continuam futuras.

Metadados e relações ficam em PostgreSQL, enquanto PDFs individuais ficam em volume Docker privado persistente, não em coluna do banco nem em diretório público. O backend usa `/data/report-cards` por padrão, configurável por `REPORT_CARD_STORAGE_DIR`. Isso mantém o banco menor e permite ao backend controlar a autorização por documento; Nginx não serve os PDFs diretamente e uma futura integração de envio receberá somente os bytes necessários. O PDF original do lote é descartado após a separação nesta etapa.
