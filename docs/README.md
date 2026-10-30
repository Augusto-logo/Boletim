# Proposta do sistema de boletins

Este diretório organiza uma proposta de arquitetura e os fluxos para um sistema interno de cadastro, processamento e envio de boletins escolares.

## Documentos

- [Visão de arquitetura](arquitetura.md) — módulos, tecnologias recomendadas e como se comunicam.
- [Fluxos e dados](fluxos-e-dados.md) — o que acontece no cadastro, processamento, consulta e envio.
- [Segurança e operação](seguranca-e-operacao.md) — autenticação, proteção dos PDFs, instalação, execução e recuperação.
- [Decisões e alternativas](decisoes.md) — escolhas propostas, impactos e decisões ainda em aberto.

## Resumo da recomendação

Para a primeira versão, recomenda-se uma aplicação web responsiva e monolítica em **Django**, com **PostgreSQL** para contas e metadados, e PDFs em um diretório privado e persistente no servidor. O Django atende páginas, autenticação, permissões e operações administrativas. O PDF deve ser validado e anotado no servidor antes de ficar disponível para envio.

Como a preferência informada é usar WhatsApp Web, a integração deve ficar isolada em um adaptador **Node.js com `whatsapp-web.js`**, acessível apenas pela aplicação e persistido em volume próprio. Essa opção é não oficial, depende de uma sessão ativa do WhatsApp Web e tem risco de interrupção ou bloqueio. Não deve ser tratada como integração garantida. A opção oficial é a WhatsApp Business Platform/Cloud API, que traz configuração e políticas comerciais próprias.

O sistema web pode ser servido pela LAN e usado pelo navegador do computador ou celular. Para um formulário único, um aplicativo Expo não é necessário inicialmente. Docker Compose pode padronizar a execução em um único host; `make` pode oferecer atalhos de instalação, inicialização, status, backup e parada, mas não substitui segurança nem plano de recuperação.

## Escopo desta proposta

Os documentos descrevem uma arquitetura sugerida, não funcionalidades já implementadas. Algumas regras de negócio precisam ser confirmadas antes do desenvolvimento, principalmente os critérios para marcar notas, o formato dos PDFs, a retenção dos arquivos e o modelo da conta WhatsApp.
