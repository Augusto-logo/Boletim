# PDFs em volume privado

Metadados e relações ficam em PostgreSQL, enquanto PDFs individuais ficam em volume privado persistente, não em coluna do banco nem em diretório público. Isso mantém o banco menor e dá ao Django controle de autorização por documento; Nginx nunca serve os PDFs diretamente e o adaptador Neonize recebe somente os bytes necessários ao envio.
