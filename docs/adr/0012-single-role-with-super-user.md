# 0012 — Um único tipo de conta: Superusuário e Usuário

## Status

Aceito.

## Contexto

O sistema tinha dois papéis (`professor` e `administrator`), controle de acesso por Curso/turma via `user_course_assignments` e um telefone no perfil usado pelo atalho "Enviar para mim". Na prática, o público é composto por uma única conta de gestão — o **Superusuário** — e pelos servidores que enviam boletins. A distinção Professor/Administrador adicionava telas, filtros, atribuições e testes sem atender a um caso de uso real, e o controle por curso criava bloqueios que impediam o envio de qualquer boletim.

## Decisão

- Existem exatamente dois tipos de conta: **Superusuário** (conta única, provisionada por comando de CLI) e **Usuário** (servidor). O tipo é representado apenas por `is_super_user`; o campo `role` foi removido e `is_super_user` é a única fonte de verdade.
- A autorização de envio é plana: qualquer conta autenticada pode enviar qualquer boletim, e o Superusuário também envia. Não há escopo por Curso ou turma; a tabela `user_course_assignments` foi eliminada.
- Operações de gestão ficam restritas ao Superusuário por `require_super_user`: cadastro e ciclo de vida de contas, escrita de Cursos, upload/exclusão de lotes e boletins, configuração do período letivo e gestão do número institucional de WhatsApp. A leitura de Cursos e de boletins é aberta a contas autenticadas.
- O telefone do perfil foi removido, assim como o atalho "Enviar para mim". O envio usa somente o DDD e o número local informados no formulário.
- A proteção da conta do Superusuário (não desativar nem excluir a própria conta nem a do Superusuário) permanece no service.

## Alternativas rejeitadas

- **Manter escopos por Curso/turma por conta**: exigia atribuições, filtros de acesso e uma tela de vínculos, sem caso de uso que justificasse a restrição; também bloqueava o envio quando a atribuição não existia.
- **Manter Professor e Administrador como papéis distintos**: duplicava telas e permissões para um público de uma conta de gestão.
- **Manter o telefone no perfil e o envio para o próprio usuário**: o destino do envio é sempre o responsável informado; um número próprio no perfil não é requisito.

## Consequências

- A linha de base do banco foi colapsada em uma única migração `0001_initial_schema`; ambientes de desenvolvimento podem ser recriados do zero.
- Os comandos de CLI passam a ser `create-super-user` e `seed-users` (`make seed_users`).
- O módulo de API `admin/` foi renomeado para `dashboard/` e a rota `/admin/dashboard` virou `/dashboard`.
- A ADR [0007 — identidade do boletim](0007-report-card-identity.md) continua válida: o boletim individual segue identificado por Curso, turma, período e aluno, sem depender de atribuições por conta.
- A ADR [0010 — desativação e exclusão permanente](0010-account-deactivation-and-permanent-deletion.md) continua válida; as proteções antes ligadas ao papel agora se apoiam em `is_super_user`.
