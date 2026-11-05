# Formulário de envio de boletins

## Decisions-so-far

- O cartão do painel abre o formulário para Administradores e Professores.
- O envio seleciona boletim individual por ID, no período corrente, com autorização de curso respeitada no backend.
- “Enviar para mim” usa o telefone do perfil; “Enviar para responsável” usa DDD e número local digitados.
- Limpar preserva o DDD durante a montagem do formulário; o resultado some após cinco segundos.
- Contas que ainda precisam trocar a senha inicial são encaminhadas para a troca antes de abrir o formulário.
- O anexo do WhatsApp usa o nome de exibição sanitizado do aluno; o PDF privado segue armazenado pelo ID do boletim.
- Nomes de alunos duplicados sem distinção entre maiúsculas e minúsculas recebem sufixos numéricos no select, inclusive em lotes já cadastrados.

## Tickets

- [01 — Implementar formulário e opções da API](./issues/01-implement-sending-form.md)
- [02 — Nome do aluno no anexo e rótulos sem ambiguidade](./issues/02-student-named-attachment.md)
