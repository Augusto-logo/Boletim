# Formulário de envio de boletins

## Decisions-so-far

- O cartão do painel abre o formulário para Administradores e Professores.
- O envio seleciona boletim individual por ID, no período corrente, com autorização de curso respeitada no backend.
- “Enviar para mim” usa o telefone do perfil; “Enviar para responsável” usa DDD e número local digitados.
- Limpar preserva o DDD durante a montagem do formulário; o resultado some após cinco segundos.
- Contas que ainda precisam trocar a senha inicial são encaminhadas para a troca antes de abrir o formulário.

## Tickets

- [01 — Implementar formulário e opções da API](./issues/01-implement-sending-form.md)
