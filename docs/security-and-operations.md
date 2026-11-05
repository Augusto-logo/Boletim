# Segurança e operação

## Escopo desta etapa

O projeto é executado manualmente no ambiente de desenvolvimento documentado em [development-environment.md](development-environment.md). Implantação e operação de produção não serão implementadas neste momento.

O ambiente atual usa HTTP e não deve ser exposto à Internet nem usado com dados reais ou sensíveis. O healthcheck `/api/v1/health` confirma somente que a aplicação responde; não atesta disponibilidade do banco ou do WhatsApp.

## Autenticação

A autenticação local, autorização, sessões e renovação estão implementadas conforme [authentication-authorization.md](authentication-authorization.md), incluindo expiração por inatividade, limitação de tentativas e revogação das sessões da conta quando um Administrador redefine sua senha. Não há revogação administrativa manual geral.

## Dados e operação

PDFs ficam em armazenamento privado e não são servidos por caminhos públicos. A aplicação valida o tipo e o tamanho do upload e executa o processamento de forma síncrona.

TLS, implantação de produção, backup operacional e monitoramento externo não fazem parte da etapa atual. Não há auditoria persistente nesta versão.
