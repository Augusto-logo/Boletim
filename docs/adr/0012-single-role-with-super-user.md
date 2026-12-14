# 0012 — Superusuário (Administrador) e Usuário (servidor)

## Status

Aceito.

## Contexto

O sistema é operado por uma conta única de gestão — o **Superusuário**, também chamado de **Administrador** — e pelas contas dos servidores que consultam e enviam boletins — os **Usuários**. A gestão de contas, Cursos, lotes, período letivo e número institucional de WhatsApp é centralizada nessa conta; a consulta e o envio de boletins são atividades operacionais distribuídas entre os servidores. Não há cadastro público.

## Decisão

- Existem exatamente dois tipos de conta: **Superusuário** (único, provisionado por comando de CLI) e **Usuário** (servidor). O tipo é representado apenas por `is_super_user`, única fonte de verdade; não existe campo `role`.
- O Superusuário acumula as capacidades de Usuário e as operações exclusivas de gestão.
- A autorização de envio é plana: qualquer conta autenticada pode consultar e enviar qualquer boletim disponível. Não há escopo por Curso ou turma nem atribuição de Cursos a contas.
- As operações de gestão são restritas ao Superusuário por `require_super_user`: cadastro e ciclo de vida de contas, escrita de Cursos, upload e exclusão de lotes e boletins, configuração do período letivo e gestão do número institucional de WhatsApp. A leitura de Cursos e de boletins é aberta a contas autenticadas.
- O envio usa somente o DDD e o número local informados no formulário. O perfil não armazena telefone e não há atalho de envio para o próprio usuário.
- A proteção da conta do Superusuário — não desativar nem excluir a própria conta nem a do Superusuário — permanece no service.

## Alternativas rejeitadas

- **Adotar escopo por Curso/turma por conta**: exigiria atribuições, filtros de acesso e uma tela de vínculos, sem caso de uso que justificasse a restrição; também bloquearia o envio quando a atribuição não existisse.
- **Criar papéis adicionais de gestão**: duplicaria telas e permissões para um público atendido por uma única conta de gestão.
- **Adotar telefone no perfil e envio para o próprio usuário**: o destino do envio é sempre o responsável informado; um número próprio no perfil não é requisito.

## Consequências

- O esquema é criado por uma única migração inicial, `0001_initial_schema`; ambientes de desenvolvimento podem ser recriados do zero.
- O esquema não possui a coluna `role` nem a tabela `user_course_assignments`.
- Os comandos de CLI são `create-super-user` e `seed-users` (`make seed_users`).
- A API expõe o painel no módulo `dashboard/` e na rota `/dashboard`.
- A ADR [0007 — identidade do boletim](0007-report-card-identity.md) continua válida: o boletim individual é identificado por Curso, turma, período e aluno, sem depender de atribuições por conta.
- A ADR [0010 — desativação e exclusão permanente](0010-account-deactivation-and-permanent-deletion.md) continua válida; as proteções de conta se apoiam em `is_super_user`.
