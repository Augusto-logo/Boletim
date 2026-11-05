# PDFs em volume privado

> **Status: implementado.** O backend persiste, envia e remove PDFs individuais em volume privado.

Metadados e relações ficam em PostgreSQL, enquanto PDFs individuais ficam em volume Docker privado persistente, não em coluna do banco nem em diretório público. O backend usa `/data/report-cards` por padrão, configurável por `REPORT_CARD_STORAGE_DIR`. O nome interno do arquivo usa o ID do boletim (`<ID_do_boletim>.pdf`), e o backend controla autorização e remoção por referência persistida; Nginx não serve os PDFs diretamente. O nome do anexo enviado pelo WhatsApp será `<nome_do_aluno>.pdf` e não altera o nome interno. O PDF original do lote é descartado após a separação.
