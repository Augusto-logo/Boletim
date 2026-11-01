# Vocabulário do domínio

- **Curso**: unidade acadêmica que organiza os alunos e delimita quais boletins um professor pode acessar. Um professor pode ter acesso a um ou mais cursos, conforme definido pelo administrador.
- **Administrador**: conta única de gestão do MVP, com acesso administrativo ao sistema e permissão para enviar qualquer boletim disponibilizado e não arquivado, independentemente do curso ou turma.
- **Área operacional do Administrador**: interface de trabalho cotidiano para gerenciar Professores, atribuições de Curso, boletins e configurações administrativas do sistema.
- **Professor**: usuário do sistema com permissão de solicitar envios de boletins disponibilizados e não arquivados dos cursos atribuídos ao seu perfil. Pode existir sem cursos atribuídos, caso em que ainda não tem boletins disponíveis para enviar.
- **Turma**: agrupamento de alunos dentro de um curso, extraído do PDF de boletim em lote.
- **Período letivo**: combinação de ano letivo e período numerado (1, 2 ou 3) à qual os boletins pertencem.
- **Boletim em lote**: PDF padronizado enviado pelo administrador, identificado como documento SJIT e contendo duas páginas por aluno. Curso, turma e período letivo são extraídos do conteúdo do PDF, não informados no formulário de upload.
- **Boletim individual**: PDF resultante da separação de duas páginas do boletim em lote para um aluno. O nome do aluno é extraído do documento e associado ao curso, turma e período letivo.
- **Lote em revisão**: boletins individuais gerados a partir de um boletim em lote, ainda não disponibilizados aos professores e aguardando conferência do administrador.
- **Lote disponibilizado**: lote conferido e liberado pelo administrador para que professores autorizados possam selecionar e enviar seus boletins individuais.
- **Lote arquivado**: lote oculto das operações correntes, mas preservado até que o administrador solicite sua exclusão permanente.
- **Conferência do lote**: revisão visual após persistir os boletins individuais, mostrando curso, turma e amostras dos boletins. O administrador confirma os dados ou exclui o lote se identificar erro.
- **Lote com divergência acadêmica**: PDF em que curso, turma ou período extraídos da primeira e da última dupla de páginas não coincidem; o administrador é notificado e nenhum lote ou boletim individual é persistido.
- **Disponibilização**: ação do administrador que torna os boletins individuais de um lote elegíveis para consulta e envio pelos professores autorizados.
- **Responsável**: destinatário do boletim pelo WhatsApp; não possui conta no sistema na primeira versão.
- **Número remetente institucional**: número E.164 associado ao perfil do Administrador, pareado com o sistema e usado para enviar boletins aos destinatários.
- **Número do professor**: número WhatsApp cadastrado no perfil do professor e usado como destinatário da cópia do envio; não é o número remetente institucional.
- **Envio**: solicitação de encaminhamento de um boletim individual iniciada por um usuário autorizado (Professor ou Administrador) ao WhatsApp do Responsável e, como cópia, ao telefone associado ao usuário solicitante.
