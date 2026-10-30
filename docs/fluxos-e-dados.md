# Fluxos e dados

## Papéis

### Administrador

- Faz login com conta local.
- Cadastra, desativa e redefine credenciais dos professores.
- Mantém cursos, turmas e alunos.
- Envia o PDF de origem, informa o período letivo e configura a política de retenção.
- Confere o resultado do processamento e a conexão do WhatsApp.

### Professor

- Faz login com credencial criada pelo administrador.
- Cadastra ou atualiza seu número WhatsApp fixo no perfil.
- Informa o número do responsável e seleciona/identifica turma, curso e aluno.
- Confere o boletim antes de solicitar o envio.
- Acompanha o resultado e limpa o formulário para o próximo envio.

### Responsável

- Não faz login na primeira versão.
- Recebe o PDF pelo WhatsApp após o professor confirmar o envio.

## Fluxo de cadastro e processamento do boletim

1. O administrador autentica-se e envia um PDF pelo navegador.
2. O backend verifica autenticação, permissão, tamanho máximo, tipo real do arquivo e limites de páginas.
3. O arquivo é colocado em área temporária privada. O nome enviado pelo cliente não é usado como caminho.
4. O processador confere se o documento tem estrutura reconhecida e extrai os dados necessários.
5. Aplica as regras definidas para as notas. Marcações são feitas apenas quando a nota e a regra puderem ser identificadas com segurança.
6. O administrador recebe um resumo: turma/ano identificados, alunos, páginas, avisos e falhas. Se houver inconsistência, o arquivo não é publicado como pronto para envio.
7. O PDF processado é salvo com identificador interno aleatório. O banco armazena metadados, estado, caminho interno controlado e prazo de exclusão.
8. O sistema confirma a publicação após persistir arquivo e registro. A versão original é descartada por padrão, a menos que exista motivo operacional e regra de retenção aprovada para mantê-la.

**Regra essencial:** determinar como as notas são extraídas e quais valores/condições recebem marcação vermelha exige exemplos reais anonimizados e uma especificação da escola. Posição fixa de texto em páginas não é uma base durável se o modelo do PDF mudar. PDFs escaneados precisam ser detectados e tratados explicitamente; OCR pode errar nota ou aluno.

## Fluxo de envio pelo professor

1. O professor autentica-se e escolhe turma/curso/aluno (ou usa um campo de busca controlado).
2. O backend verifica que existe um boletim processado para o aluno e ano letivo selecionado.
3. O professor informa o telefone do responsável e confirma o destinatário e aluno. Aplicar normalização internacional, por exemplo E.164, e validação de quantidade de dígitos; não assumir que qualquer texto é um telefone.
4. O backend obtém do perfil do professor o seu número WhatsApp fixo. O cliente não pode substituir esse destino enviando outro valor no formulário.
5. O backend cria um registro de solicitação com um envio individual para o responsável e outro para o professor. Cada tentativa tem estado próprio: aguardando, enviando, enviado ou falhou.
6. O adaptador WhatsApp envia o mesmo PDF aos dois números, usando a conta institucional vinculada ao WhatsApp Web. A aplicação não depende de um WhatsApp logado no aparelho do professor.
7. O backend registra os resultados. Se um destinatário falhar, isso não deve esconder o sucesso/falha do outro. O professor vê um estado compreensível e pode solicitar nova tentativa sem duplicar silenciosamente o envio já concluído.
8. O formulário é limpo após confirmação explícita/ação do professor. Para reduzir erro humano, não limpar enquanto a solicitação ainda estiver sem resultado ou antes do professor ter chance de conferir o estado.

O sistema não deve afirmar que uma mensagem foi entregue ao aparelho apenas porque a API local aceitou o pedido. Deve distinguir, na medida em que a biblioteca fornecer, pedido aceito, mensagem enviada e erro conhecido.

## Fluxo de consulta/retorno do PDF

- A página pede um boletim por identificador de aluno/turma/ano.
- O backend verifica login, papel e finalidade; retorna o arquivo processado somente se a autorização for válida.
- Usar resposta de download/visualização com cabeçalhos que evitem cache compartilhado. Não revelar caminho do filesystem.
- Para envio WhatsApp, fornecer ao adaptador um identificador de arquivo autorizado ou um fluxo interno controlado, não um caminho arbitrário recebido do navegador.

## Dados propostos

| Registro | Dados essenciais | Observações |
|---|---|---|
| Usuário | identificador, login, hash de senha, papel, estado | Não salvar senha em texto. Desativar contas quando o professor sair. |
| Professor | usuário associado, nome, número de destino | Número pode ser atualizado pelo professor e precisa ser confirmado. |
| Aluno | identificador interno, nome, turma/curso/ano | Usar identificadores internos; limitar dados visíveis a cada papel. |
| Boletim | aluno, período, estado, versão, referência privada ao arquivo, datas | Não colocar nome do aluno no nome físico do arquivo. |
| Envio | professor, boletim, data e estados por destinatário | Registrar o mínimo necessário para auditoria e diagnóstico. |
| Auditoria | ator, ação, registro afetado, horário e resultado | Não registrar conteúdo do PDF, senha, token ou telefone completo sem necessidade. |

## Retenção e exclusão

Definir prazo por período letivo e finalidade antes de produção. Ao expirar, excluir o PDF e os dados identificadores associados, considerando também cópias de segurança e logs. Definir se o registro de envio pode ser mantido de forma minimizada após a exclusão do PDF. O prazo deve ser validado com a escola e com quem responde por privacidade/compliance; não inferir prazo legal.

## Falhas que precisam de resposta visível

- PDF inválido, protegido por senha, escaneado ou de formato inesperado.
- Extração de aluno/turma/nota ambígua.
- PDF já cadastrado ou versão incompatível.
- Sessão WhatsApp desconectada ou QR code necessário.
- Falha de rede, erro de destinatário ou envio parcial (só um dos dois destinos).
- Falha de banco/armazenamento ou espaço em disco insuficiente.

Cada falha deve preservar estado suficiente para o administrador diagnosticar sem expor dados escolares desnecessariamente.
