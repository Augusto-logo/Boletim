# Requisitos não funcionais

Qualidades e restrições de qualidade do sistema Boletim. Os IDs são estáveis; as descrições são curtas e não prescrevem bibliotecas ou algoritmos. Decisões técnicas ficam na documentação de arquitetura e nas specs dos tickets.

**Status:** `Implementado` (há evidência no código), `Parcial` (parte do comportamento existe) ou `Pendente` (não implementado).
**Prioridade:** `Essencial` ou `Desejável`.

| ID | Módulo | Requisito | Descrição | Prioridade | Status |
|---|---|---|---|---|---|
| RNF01 | Arquitetura | Arquitetura desacoplada | Separar a interface e a API, de modo que a interface consuma a API por HTTP e não acesse diretamente o banco de dados nem o armazenamento de arquivos. | Essencial | Implementado |
| RNF02 | Armazenamento | Armazenamento privado | Restringir o acesso aos PDFs armazenados, sem URL estática ou caminho previsível; o acesso ocorre apenas por operações autenticadas do backend. | Essencial | Implementado |
| RNF03 | Envio | Controle de taxa nos envios | Reduzir o risco de restrições pela frequência de disparo da conta institucional; nesta versão, a cadência de aproximadamente 5 segundos é operacional e não imposta pelo sistema. | Essencial | Pendente |
| RNF04 | Autenticação | Autenticação com token expirável | Autenticar as requisições a recursos protegidos com tokens de prazo limitado. | Essencial | Implementado |
| RNF05 | Autenticação | Controle de acesso e privilégio mínimo | Restringir funcionalidades e dados conforme as permissões do tipo de conta, validando cada operação no servidor; a interface não é a única barreira de autorização. | Essencial | Implementado |
| RNF06 | Segurança | Proteção de dados pessoais | Adotar mecanismos de segurança e tratamento de dados compatíveis com a LGPD e o ECA, considerando nomes de estudantes e telefones de responsáveis. A auditoria cobre ações de gestão e tentativas de envio, mas não leitura ou download de PDFs. | Essencial | Parcial |
| RNF07 | Interface | Usabilidade e responsividade | Disponibilizar uma interface organizada e adaptável, que facilite o atendimento presencial pelos servidores da instituição. | Desejável | Parcial |
| RNF08 | Autenticação | Armazenamento seguro de senhas | Armazenar senhas apenas como hash forte, nunca em texto claro, e nunca devolvê-las pela API. | Essencial | Implementado |
| RNF09 | API | Padronização de erros da API | Retornar erros da API em formato padronizado, com informação suficiente para o frontend identificar o campo ou a causa da falha. | Desejável | Implementado |
| RNF10 | Banco de dados | Versionamento do esquema do banco | Versionar a evolução do esquema do banco por migrações controladas, permitindo reproduzir a estrutura em novos ambientes. | Desejável | Implementado |
| RNF11 | Qualidade | Desempenho | Medir o processamento de lotes representativos e os envios simulados, registrando duração e uso de recursos em condições reproduzíveis. | Essencial | Pendente |
| RNF12 | Documentação | Documentação viva e rastreabilidade | Manter requisitos, ER, ADRs e o mapa requisito → ticket → teste atualizados e coerentes. | Desejável | Parcial |
| RNF13 | Qualidade | Dados de teste anonimizados | Usar dados de teste sintéticos, sem dados reais de estudantes ou da instituição, e manter os lotes gerados fora do Git. | Essencial | Parcial |
