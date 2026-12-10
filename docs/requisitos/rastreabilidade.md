# Rastreabilidade dos requisitos

Mapa entre cada requisito, os tickets que o implementam ou verificam e a evidência esperada. Os testes pendentes serão acrescentados conforme os tickets correspondentes forem concluídos.

| Requisito | Tickets | Evidência de teste ou verificação |
|---|---|---|
| RF01 | 04, 09, 10 | Upload de vários PDFs e limites por arquivo e seleção; integração e harness. |
| RF02 | 01, 03, 09 | Extração dos dados nas duas páginas e fixtures sintéticas. |
| RF03 | 01, 09 | Extração dos campos do cabeçalho e variações de layout. |
| RF04 | 03, 09 | Fatiamento por aluno e atomicidade do lote. |
| RF05 | 03, 07, 09 | Persistência de metadados, arquivos e eventos de importação. |
| RF06 | 06, 09 | Envio individual e validação de telefone sintético nos testes. |
| RF07 | 06, 09 | Legenda de acompanhamento no envio individual. |
| RF08 | 08, 09, 13 | Autorização por tipo de conta, inclusive nos novos recursos. |
| RF09 | 05, 09 | Criação automática de Curso e reutilização por nome normalizado. |
| RF10 | 06, 07, 09 | Estado do envio e registro da tentativa. |
| RF11 | 13 | Consulta de boletins e período corrente; verificação final. |
| RF12 | 07, 13 | Gestão da conexão institucional; verificação final. |
| RF13 | 13 | Perfil existente; verificação final. |
| RF14 | 03, 09, 14 | Proteção por senha e exibição na gestão do lote. |
| RF15 | 02, 03, 09 | Coloração das notas abaixo do limite institucional. |
| RF16 | 07, 08, 09 | Auditoria append-only das ações previstas e consulta pelo Superusuário. |
| RNF01 | 12, 13 | Documentação da arquitetura e fronteiras entre interface, API e persistência. |
| RNF02 | 03, 12 | Verificação do armazenamento privado dos PDFs. |
| RNF03 | 10 | Medição da cadência operacional dos envios. |
| RNF04 | 13 | Testes de autenticação e expiração de token. |
| RNF05 | 08, 09, 13 | Testes de autorização no servidor. |
| RNF06 | 03, 07, 10, 12 | Proteção de PDFs, auditoria e uso de dados sintéticos; leitura/download não auditados. |
| RNF07 | 04, 08 | Usabilidade, acessibilidade e responsividade dos fluxos. |
| RNF08 | 13 | Verificação do hash de senha e da ausência de senha clara nas respostas. |
| RNF09 | 13 | Testes do formato padronizado de erros da API. |
| RNF10 | 07, 12 | Migrações reproduzíveis do esquema, incluindo auditoria. |
| RNF11 | 09, 10 | Suíte de integração reproduzível e medições da pilha completa. |
| RNF12 | 11, 12, 13 | Revisão de requisitos, ER, ADRs e desta matriz. |
| RNF13 | 01, 09, 10 | Gerador e teste de fixtures sintéticas do ticket 01; uso nos testes de integração e harness. |
| RP01 | 03, 10 | Processamento síncrono por lote e limite de concorrência no cliente. |
