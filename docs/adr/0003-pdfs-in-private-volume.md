# PDFs em volume privado

> **Status: princípio preservado; detalhes revisáveis.** O armazenamento privado continua sendo o design desejado. A organização física e a regra de caminho/nome serão redefinidas na implementação para atender a estrutura de busca escolhida, mantendo a regra de não aceitar caminhos arbitrários do cliente.

Metadados e relações ficam em PostgreSQL, enquanto PDFs individuais ficam em volume privado persistente, não em coluna do banco nem em diretório público. Isso mantém o banco menor e dá ao backend controle de autorização por documento; Nginx nunca serve os PDFs diretamente e a integração Neonize recebe somente os bytes necessários ao envio.
