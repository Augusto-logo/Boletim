# Módulo `accounts`

> Requisitos funcionais preservados da arquitetura inicial. Na arquitetura atual, a experiência administrativa é fornecida pelo frontend React e pela API FastAPI; modelos, autenticação e Admin Django permanecem no `src/core`. Referências abaixo a “área operacional” descrevem capacidades de produto, não páginas Django.

## Estado de implementação

Os fluxos de autenticação, senha inicial, perfil de Administrador e gestão de Professores estão implementados na API FastAPI e frontend React. Lotes, cursos, atribuições e boletins ainda não existem no produto.

## Objetivo

Gerenciar as identidades locais, autenticação e autorização de Administrador e Professores. O módulo define quem pode entrar e quais operações pode solicitar; não é dono dos dados acadêmicos nem dos boletins.

Este documento especifica o escopo funcional do módulo para o MVP. A organização de classes, campos físicos e nomes finais fica para a implementação, respeitando os contratos e limites descritos aqui.

## Papéis e permissões

### Administrador

- Existe uma única conta Administrador no MVP, criada por bootstrap explícito somente se nenhuma conta Administrador já existir, mesmo que inativa.
- É superusuário Django: pode acessar o Django Admin e a área operacional web administrativa, inclusive o formulário de envio. A área operacional própria é a interface habitual para o trabalho do sistema; o Django Admin é complementar.
- Na área operacional própria, cadastra, edita, desativa e reativa Professores; define senhas temporárias; mantém nome e telefone remetente; e administra as atribuições de Curso aos Professores.
- Pode usar o formulário web para enviar qualquer boletim disponibilizado e não arquivado, independentemente de curso ou turma.
- Pode alterar a própria senha após concluir a troca obrigatória do primeiro acesso. A perda da senha exige procedimento operacional autorizado, fora do autoatendimento web.

Não há criação de outro Administrador pelo painel no MVP. Substituição da pessoa responsável pela conta não tem fluxo definido nesta versão.

### Professor

- É uma conta local comum, sem `staff`, superuser ou permissões administrativas Django. Não acessa `/core/admin/`, páginas técnicas ou dados internos do framework.
- Usa somente as páginas necessárias à autenticação, à conta e ao fluxo de consulta/envio de boletins.
- Pode consultar e solicitar envio apenas de boletins disponibilizados, não arquivados, pertencentes a cursos atribuídos ao seu perfil.
- Pode existir sem cursos atribuídos; nesse caso, autentica, mas não tem boletins para consultar ou enviar.
- Não cria contas, não altera o telefone associado à conta, não escolhe o número remetente e não altera a própria senha depois da troca inicial. A redefinição é feita pelo Administrador.

### Matriz resumida

| Capacidade | Administrador | Professor |
|---|---:|---:|
| Acessar Django Admin | Sim | Não |
| Gerenciar contas de Professor na área operacional | Sim | Não |
| Gerenciar atribuições de curso na área operacional | Sim | Não |
| Acessar páginas técnicas/administrativas | Sim | Não |
| Consultar/envio em boletim disponibilizado e não arquivado | Qualquer curso/turma | Apenas cursos atribuídos |
| Alterar própria senha após o primeiro acesso | Sim | Não |
| Definir telefone remetente institucional | Sim, pelo perfil | Não |

## Identidade e perfis

- Autenticação local pelo Django, sem cadastro público, email de login ou integração institucional no MVP.
- Username é obrigatório e único entre todas as contas, ativas ou inativas, sem distinção entre maiúsculas e minúsculas.
- O perfil do Professor contém nome flexível e telefone WhatsApp obrigatório. O telefone é único entre os Professores, inclusive contas inativas; essa unicidade não se aplica ao telefone remetente do Administrador, que tem finalidade diferente.
- O cadastro e a edição do Professor usam um único campo de telefone brasileiro: DDD seguido do número, digitados somente com números ASCII (10 ou 11 dígitos). O backend valida e persiste em E.164 (`+55`). O seletor de DDD pertence ao formulário de envio para informar o telefone do Responsável, não ao cadastro do Professor.
- O perfil da única conta Administrador contém username, nome flexível e o número remetente institucional. O remetente é obrigatório para habilitar envios, mas pode ficar sem configuração durante o bootstrap.
- O telefone remetente é informado como E.164. Deve corresponder à sessão institucional pareada no Neonize; alterar o número invalida a correspondência e bloqueia envios até novo pareamento.
- O telefone do Professor é destinatário da cópia nos envios solicitados por ele. Em envio iniciado pelo Administrador, a cópia vai para o número do Administrador, inclusive seu próprio contato “EU” no WhatsApp.
- Os telefones são dados pessoais. Não incluí-los completos em registros de auditoria ou logs técnicos.

`accounts` mantém a atribuição que liga Professor a Curso para autorização. `academics` continua dono de Curso, Turma, Aluno e Período letivo. `accounts` não cria, importa ou modifica essas entidades acadêmicas.

## Autenticação e ciclo de credenciais

1. O Administrador inicial é criado explicitamente por bootstrap com senha de pelo menos quatro caracteres fornecida pelo operador. A primeira autenticação também exige troca de senha.
2. O Administrador cria Professor pela área operacional própria e define uma senha temporária, comunicada ao Professor por canal seguro fora da aplicação.
3. A primeira autenticação de qualquer conta exige a troca da senha antes de acessar outras páginas. Enquanto a troca for obrigatória, o servidor permite apenas as páginas estritamente necessárias para concluir o fluxo, além do logout.
4. Não há prazo adicional para a senha temporária de Professor; ela permanece válida até uso ou redefinição.
5. Após a troca inicial, Professor não tem fluxo de alteração de senha própria. O Administrador redefine a senha pela área operacional, define nova senha temporária e o próximo login exige nova troca.
6. O Administrador autenticado pode alterar sua própria senha. A troca invalida suas outras sessões, mas mantém a sessão que realizou a operação.
7. Não existe recuperação web para a senha do Administrador. Um operador autorizado deve usar procedimento operacional controlado, fora da interface, para recuperar a conta; o acesso seguinte exige troca de senha.
8. Senhas nunca são armazenadas ou auditadas em texto claro; usar o mecanismo de hash do Django.

## Sessão e proteção de acesso

- Logout explícito e sessão com timeout deslizante de 30 minutos de inatividade.
- Cookies de sessão seguros, `HttpOnly` e `SameSite` apropriado; `Secure` habilitado em HTTPS. Operações mutáveis protegidas por CSRF.
- O servidor verifica conta ativa e papel em cada operação protegida. A autorização não depende de menus, selects, rotas ocultas ou valores enviados pelo navegador.
- Professor não pode acessar Django Admin ou endpoints administrativos mesmo que tente abrir a URL diretamente. As contas de Professor não recebem flags ou permissões Django administrativas.
- Login exige proteção configurável contra tentativas repetidas; os parâmetros variam por ambiente.
- Desativar Professor ou redefinir sua senha invalida imediatamente todas as sessões abertas. A conta desativada não pode autenticar ou operar.
- Reativar Professor restaura o acesso à conta e preserva as atribuições de curso existentes.

## Autorização e limites entre módulos

- Em toda leitura e mutação de Professor, validar conta ativa, papel Professor, atribuição do Curso e pertencimento do recurso ao Curso atribuído.
- Cursos, turmas, alunos e boletins oferecidos ao Professor são filtrados no servidor; endpoints JSON, prévias e URLs verificam a autorização novamente.
- Boletins pendentes de revisão ou arquivados não podem ser consultados ou enviados por Professor nem Administrador pelo formulário de envio. Administrador tem alcance global somente entre boletins disponibilizados e não arquivados.
- `accounts` é fonte das atribuições Professor–Curso; `academics` é fonte dos dados dos cursos. Regras sobre lote, disponibilidade e estado do boletim pertencem a `report_cards`; execução e resultado de envio pertencem a `deliveries`.
- A auditoria de contas não audita operações administrativas de conexão WhatsApp, como status, teste ou reset. Auditoria de envio de boletins, inclusive os iniciados por Administrador, pertence ao módulo `deliveries`.

## Auditoria de gestão de contas

Registrar operações administrativas concluídas com sucesso:

- criação, edição, desativação e reativação de Professor;
- redefinição de senha de Professor;
- alteração de atribuições Professor–Curso;
- alteração de dados do perfil Administrador, incluindo o número remetente.

O registro contém ator, ação, entidade, horário e resultado. Não contém senha, telefone completo, conteúdo de PDF ou segredo. Eventos de autenticação, tentativas recusadas/falhas, teste/reset de WhatsApp e envios não são registrados por este módulo no MVP. A política de retenção fica para decisão operacional futura.

## Fora do escopo

- Cadastro público, contas de Responsável e login institucional LDAP/AD/SSO.
- Criação de outros Administradores pelo painel e fluxo de substituição da pessoa responsável.
- Autoatendimento para recuperação da senha do Administrador ou alteração de senha própria por Professor.
- Propriedade de Curso, Turma, Aluno, Período letivo, lote ou boletim.
- Auditoria de eventos de autenticação e de envios; histórico de execução de Professor fica para uma implementação futura.
- Política de retenção dos eventos de auditoria.

## Critérios de aceitação e testes

- Bootstrap cria a única conta Administrador somente quando não existir nenhuma conta Administrador, mesmo inativa; a conta exige troca de senha no primeiro acesso.
- Username duplicado é rejeitado sem distinção de caixa, inclusive contra contas inativas. Telefone duplicado entre Professores é rejeitado, também para conta inativa.
- Professor precisa trocar senha inicial antes de abrir outras páginas; conta inativa não autentica nem opera.
- Professor sem curso não vê nem acessa boletins. Professor com um curso não consegue enumerar, abrir prévia ou enviar boletim de outro curso por URL ou endpoint.
- Professor não acessa Django Admin, páginas técnicas ou endpoints administrativos, inclusive por acesso direto.
- Administrador gerencia Professores, cursos, lotes e perfil na área operacional própria, pode acessar o Django Admin como ferramenta complementar, e pode selecionar boletim disponibilizado e não arquivado de qualquer curso/turma; não pode enviar lote pendente ou arquivado.
- Redefinir senha ou desativar Professor invalida sessões existentes; reativar preserva cursos atribuídos.
- O formulário de envio nunca define o remetente a partir do navegador: usa o E.164 do perfil Admin e bloqueia envio se a sessão pareada não corresponder. A alteração do remetente requer novo pareamento.
- Auditoria registra somente gestão administrativa concluída com sucesso e não expõe senhas ou telefones completos; eventos de login e envio não são produzidos por `accounts`.
