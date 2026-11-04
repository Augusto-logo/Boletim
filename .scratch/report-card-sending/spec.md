# Formulário de envio de boletins

## Objetivo

Permitir que Administradores e Professores enviem um boletim individual cadastrado a si mesmos ou a um Responsável, a partir do cartão “Formulário de envio de boletins” no painel.

## Comportamento

- Curso, turma e aluno são seletores dependentes, preenchidos com os boletins disponíveis no período corrente. A seleção identifica o boletim individual pelo ID persistido.
- Administradores veem todos os cursos com boletins no período; Professores veem somente cursos atribuídos. O backend continua verificando a autorização no envio.
- Alterar curso limpa turma e aluno; alterar turma limpa aluno. Se não houver opções, o seletor exibe `-`.
- Uma consulta autenticada retorna as opções dos seletores, limitadas ao período corrente e às permissões do usuário. Se o período corrente não estiver configurado, o formulário informa que está indisponível até o Administrador configurá-lo.
- “Enviar para mim” envia ao telefone do perfil autenticado e ignora os campos de telefone do Responsável. Se o perfil não tiver telefone, não envia e orienta o usuário a cadastrá-lo.
- “Enviar para responsável” usa os campos DDD e telefone local. O frontend exige DDD de 2 dígitos e número local de 8 ou 9 dígitos; o backend valida e normaliza o telefone.
- “Limpar” limpa seleções e número local, preservando o DDD enquanto o formulário permanece montado. O DDD não é salvo entre visitas.
- O envio ocorre sem confirmação intermediária. Após sucesso, curso, turma, aluno e número local são limpos, preservando o DDD. Em erro, os dados permanecem para correção/retentativa manual.
- O resultado de sucesso ou erro desaparece após 5 segundos; um resultado novo reinicia esse prazo.

## Limites e APIs

- Não há upload de PDF no formulário; o sistema envia o PDF privado associado ao boletim individual selecionado.
- A API existente não oferece a lista de opções para ambos os papéis; adicionar endpoint autenticado no módulo `report_cards` e respeitar atribuições de curso para Professores.
- O envio usa `POST /api/v1/whatsapp/send-pdf` com o ID do boletim e um telefone em dígitos no padrão esperado pela API.
- Usuários que ainda precisam trocar a senha inicial são redirecionados para a troca antes de acessar o formulário, conforme o bloqueio atual da API.

## Validação

- Cobrir o contrato HTTP de opções com Admin e Professor, período não configurado e filtragem por atribuição.
- Cobrir no frontend carregamento/seleção dependente, envio para perfil ou Responsável, validação de formato, limpeza com DDD preservado e feedback temporário.
