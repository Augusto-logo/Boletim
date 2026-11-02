# PDFs em volume privado

> **Status: requisito futuro, não implementado.** O armazenamento privado é uma diretriz para a implementação futura; não há persistência de boletins nesta etapa.

Metadados e relações deverão ficar em PostgreSQL, enquanto PDFs individuais deverão ficar em volume privado persistente, não em coluna do banco nem em diretório público. Isso mantém o banco menor e permite ao backend controlar a autorização por documento; Nginx não deverá servir os PDFs diretamente e a integração de envio receberá somente os bytes necessários.
