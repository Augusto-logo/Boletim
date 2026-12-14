# Segurança e operação

## Escopo desta etapa

O projeto é executado manualmente no ambiente de desenvolvimento documentado em [development-environment.md](development-environment.md). Implantação e operação de produção não serão implementadas neste momento.

O ambiente atual usa HTTP e não deve ser exposto à Internet nem usado com dados reais ou sensíveis.

## Autenticação

A autenticação local, autorização, sessões e renovação estão implementadas conforme [authentication-authorization.md](authentication-authorization.md), incluindo expiração por inatividade, limitação de tentativas e revogação das sessões da conta quando o Superusuário redefine sua senha. Não há revogação administrativa manual geral.

## Dados e operação

PDFs ficam em armazenamento privado e não são servidos por caminhos públicos. A aplicação valida o tipo e o tamanho do upload e executa cada lote de forma síncrona e atômica. Os PDFs individuais são protegidos com AES-128; a senha é derivada do período do lote, não é armazenada e não é registrada em logs ou auditoria. Consulte [processamento de PDFs](pdf-processing.md) e [deploy](deployment.md) para os detalhes do pipeline e limites do proxy.

## Auditoria

As ações de gestão e as tentativas de envio de boletins são registradas na tabela append-only `audit_events`, com ator, alvo, resultado (`success`, `failure` ou `uncertain`), data/hora e metadados sanitizados. O ator e o alvo são snapshots: permanecem legíveis depois que a conta, o Curso ou o lote é excluído.

- A proteção de banco bloqueia `UPDATE` e `DELETE` em `audit_events`; no PostgreSQL, um trigger rejeita as duas operações.
- Ações de gestão gravam o evento na mesma transação da alteração. Quando a ação falha, o evento de falha é gravado em transação separada, depois do rollback.
- O envio por WhatsApp é registrado depois da chamada externa. Falha ambígua do provedor gera `uncertain`; se apenas a gravação da auditoria falhar, o envio aceito é preservado, o erro vai para o log e não há reenvio automático.
- Senhas, tokens, telefone completo, conteúdo de PDF e stack traces não são gravados. Telefones aparecem mascarados, por exemplo `5511*****9999`.
- Login, logout, falhas de autenticação e leitura/download de PDFs não geram eventos.
- A retenção é permanente nesta versão; o crescimento da tabela deve ser monitorado. O Superusuário pode consultar eventos pela tela “Auditoria” (`/auditoria`) ou pela API somente leitura `GET /api/v1/audit-events`; ambos oferecem filtros e paginação. Não existem operações de alteração ou exclusão.

TLS, implantação de produção, backup operacional e monitoramento externo não fazem parte da etapa atual.
