# Requisitos funcionais

Lista das funcionalidades principais do Boletim, agrupadas por módulo. Cada linha é um comportamento verificável do sistema e não um detalhe de implementação.

Os termos usados seguem o [CONTEXT.md](../CONTEXT.md): **Superusuário** é a conta única provisionada para administrar o sistema e **Usuário** é o servidor que envia boletins. Não existem papéis de Professor ou Administrador.

> Estado dos checklists: a marcação foi feita na análise retroativa descrita em `.scratch/administrator-and-user-roles/issues/07`. Itens marcados têm evidência no código e nos testes; itens desmarcados estão pendentes.

## 1. Autenticação e sessão

- [x] Login com username e senha, com sessão em cookie/token e logout.
- [x] Troca obrigatória da senha inicial no primeiro acesso.
- [x] Bloqueio de rotas e endpoints para usuários não autenticados.
- [x] Restrição das operações de administração (contas, cursos, boletins, WhatsApp) ao Superusuário.
- [x] Controle de tentativas de login e expiração de sessão.

## 2. Painel do Superusuário

- [x] Exibe o formulário de envio de boletins, o acesso ao gerenciamento de boletins e o gerenciamento de Usuários com a contagem de usuários cadastrados.
- [x] Exibe aviso quando a senha inicial ainda não foi alterada.
- [x] Exibe o estado do número institucional de WhatsApp.

## 3. Painel do Usuário

- [x] Exibe o acesso ao formulário de envio de boletins.
- [x] Exibe aviso quando a senha inicial ainda não foi alterada.
- [x] Não expõe as telas de administração.

## 4. Tela de gerenciamento de Usuários

- [x] Lista, busca, cadastra e edita Usuários.
- [x] Desativa, reativa e exclui permanentemente Usuários.
- [x] Redefine a senha temporária de um Usuário.
- [x] Protege a conta do Superusuário contra desativação e exclusão.

## 5. Tela de gerenciamento de Cursos

- [x] Lista, cria, renomeia e exclui Cursos.
- [x] Exclui Curso somente com a confirmação dos impactos em lotes, boletins e arquivos.

## 6. Importação e fatiamento de lote de boletins

- [x] Recebe o PDF de lote e o vincula a Curso, turma e período letivo.
- [x] Gera um PDF individual por aluno e descarta o PDF do lote.
- [x] Rejeita o lote inteiro quando algum registro não pode ser processado.
- [x] Lista e exclui lotes e boletins individuais.

## 7. Consulta de boletins e período letivo corrente

- [x] Lista boletins individuais com filtros por Curso, turma e período.
- [x] Permite consultar o PDF individual de um aluno.
- [x] Mantém um período letivo corrente configurável pelo Superusuário.
- [x] Impede o envio quando não há período letivo corrente configurado.

## 8. Formulário de envio de boletins

- [x] Seleciona Curso, turma e aluno do período corrente.
- [x] Recebe DDD e número local do responsável e valida o formato.
- [x] Envia o boletim somente quando há aluno selecionado e número válido.
- [x] Preserva o DDD ao limpar o formulário e limpa os campos após envio bem-sucedido.
- [x] Exibe o resultado do envio por tempo limitado, sem reenvio automático.

## 9. Conexão com Neonize + WhatsApp

- [x] Exibe o estado da conexão com o WhatsApp institucional.
- [x] Pareia o número institucional por código e verifica a conexão.
- [x] Altera e remove o número institucional.

## 10. Envio de PDF por WhatsApp

- [x] Envia o PDF individual do boletim ao número informado.
- [x] Informa falha de envio sem perder a seleção nem reenviar sozinho.

## 11. Perfil do usuário

- [x] Exibe e atualiza nome de exibição e username (username do Superusuário é fixo).
- [x] Altera a senha com confirmação.
- [x] Permite ao Superusuário configurar o período letivo corrente.

## 12. Bloqueio de PDF por senha

- [ ] Pendente — sem ticket nesta etapa.

## 13. Coloração de notas

- [ ] Em implementação na branch `feat/implement-colored-pdf`. Regra em [`.scratch/grade-note-highlighting/spec.md`](../.scratch/grade-note-highlighting/spec.md).
- [ ] Grifa as células `N1E`, `N2E` e `N3` com notas estritamente entre `0,0` e `5,9` no modelo SUAP.
- [ ] Mantém sem grifo células vazias, `-`, médias e recuperação.
- [ ] Rejeita o lote quando o layout ou um valor preenchido não puder ser interpretado.
