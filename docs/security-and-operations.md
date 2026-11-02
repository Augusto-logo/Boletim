# Segurança e operação

## Estado atual

O backend inicial expõe apenas Swagger/OpenAPI e um healthcheck de processo. Não há autenticação, dados de negócio, uploads ou integração externa implementados. O ambiente Compose destina-se ao desenvolvimento e usa HTTP.

## Princípios para o produto futuro

- A restrição à LAN não substitui autenticação, autorização, TLS e segurança do host.
- Autorização é sempre validada no servidor, não apenas na interface.
- Segredos e dados pessoais não devem aparecer em logs, imagens ou respostas desnecessárias.
- Documentos escolares devem permanecer em armazenamento privado e não ser servidos por caminhos públicos.
- Operações com arquivos devem validar conteúdo e limites e evitar publicação parcial.
- Integrações externas devem ficar encapsuladas e não aceitar caminhos de filesystem arbitrários enviados pelo cliente.

## Ambiente de desenvolvimento

- Apenas Nginx publica porta no host; PostgreSQL fica limitado a loopback do host.
- O ambiente usa HTTP sem TLS e não deve receber dados reais ou sensíveis.
- Não configurar encaminhamento da porta de desenvolvimento para a Internet.
- O healthcheck `/api/v1/health` atesta somente que a aplicação responde; não implica disponibilidade do banco ou de serviços externos.

## Decisões futuras

TLS, gestão de segredos, política de sessão, proteção CSRF, limites de upload, logs, backup, retenção, monitoramento e segurança de integrações serão especificados antes do uso de dados reais.
