# Formulário de envio de boletins

## Objetivo

Permitir que Administradores e Professores enviem um boletim individual cadastrado a si mesmos ou a um Responsável, a partir do cartão “Formulário de envio de boletins” no painel.

## Comportamento

- Curso, turma e aluno são seletores dependentes, preenchidos com os boletins disponíveis no período corrente. A seleção identifica o boletim individual pelo ID persistido.
- O seletor de aluno exibe o nome de exibição. Quando nomes extraídos iguais sem distinção entre maiúsculas e minúsculas aparecem no mesmo lote, eles recebem sufixos numéricos para distingui-los (por exemplo, “Ana (1)” e “ana (2)”), preservando a grafia original em cada rótulo. A regra também deve valer para boletins já cadastrados.
- Administradores veem todos os cursos com boletins no período; Professores veem somente cursos atribuídos. O backend continua verificando a autorização no envio.
- Alterar curso limpa turma e aluno; alterar turma limpa aluno. Se não houver opções, o seletor exibe `-`.
- Uma consulta autenticada retorna as opções dos seletores, limitadas ao período corrente e às permissões do usuário. Se o período corrente não estiver configurado, o formulário informa que está indisponível até o Administrador configurá-lo.
- “Enviar para mim” envia ao telefone do perfil autenticado e ignora os campos de telefone do Responsável. Se o perfil não tiver telefone, não envia e orienta o usuário a cadastrá-lo.
- “Enviar para responsável” usa os campos DDD e telefone local. O frontend exige DDD de 2 dígitos e número local de 8 ou 9 dígitos; o backend valida e normaliza o telefone.
- “Limpar” limpa seleções e número local, preservando o DDD enquanto o formulário permanece montado. O DDD não é salvo entre visitas.
- O envio ocorre sem confirmação intermediária. Após sucesso, curso, turma, aluno e número local são limpos, preservando o DDD. Em erro, os dados permanecem para correção/retentativa manual.
- O documento anexado ao WhatsApp usa o nome `<nome_do_aluno>.pdf`; o nome interno no armazenamento privado permanece `<ID_do_boletim>.pdf`.
- O nome do anexo usa o nome de exibição do aluno. Acentos e espaços são preservados; caracteres de controle e separadores de caminho são substituídos por `_`, e espaços ou pontos no fim do nome são removidos antes de acrescentar `.pdf`.
- O resultado de sucesso ou erro desaparece após 5 segundos; um resultado novo reinicia esse prazo.

## Limites e APIs

- Não há upload de PDF no formulário; o sistema envia o PDF privado associado ao boletim individual selecionado.
- O endpoint autenticado existente `GET /api/v1/report-cards/options` oferece as opções para Administradores e Professores, respeitando as atribuições de curso.
- O envio usa `POST /api/v1/whatsapp/send-pdf` com o ID do boletim e um telefone em dígitos no padrão esperado pela API.
- Usuários que ainda precisam trocar a senha inicial são redirecionados para a troca antes de acessar o formulário, conforme o bloqueio atual da API.

## Implementação

1. A geração de nomes de exibição agrupa nomes após normalizar espaços e ignorar maiúsculas/minúsculas, preservando a grafia original nos rótulos numerados.
2. A migration Alembic `0012_casefold_display_names` recalcula `display_name` dos boletins já cadastrados a partir de `student_name`, por lote, sem alterar IDs ou nomes originais.
3. O nome de envio vem do `display_name` saneado com `.pdf`; a busca do arquivo privado continua usando exclusivamente o ID do boletim e não renomeia o arquivo armazenado.
4. O select continua usando as opções autenticadas e mostra os nomes de exibição dos lotes novos e existentes.

## Validação

- Cobrir o contrato HTTP de opções com Admin e Professor, período não configurado e filtragem por atribuição.
- Cobrir no frontend carregamento/seleção dependente, envio para perfil ou Responsável, validação de formato, limpeza com DDD preservado e feedback temporário.
- Cobrir nomes repetidos ignorando maiúsculas/minúsculas, inclusive boletins já cadastrados, e verificar os rótulos “(1)”, “(2)” no select.
- Verificar que o anexo enviado ao WhatsApp usa o nome de exibição sanitizado com `.pdf`, preservando acentos e espaços, enquanto o PDF privado continua sendo lido pelo ID do boletim.
