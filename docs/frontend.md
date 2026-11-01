# Frontend

## Decisão

Interface web responsiva feita com **Django templates, HTML, CSS vanilla e JavaScript vanilla**. Não haverá SPA, React, Expo ou Vite no MVP. A mesma origem fornece páginas, sessão, endpoints JSON internos e arquivos estáticos.

CSS vanilla é deliberado: pequena quantidade de páginas e interação limitada não justificam ferramenta ou dependência adicional. Django não prescreve framework CSS. Uma biblioteca como Bootstrap/Tailwind pode ser reconsiderada se o design crescer; Tailwind exigiria build adicional e não é adotado agora.

## Estrutura visual proposta

- `base.html`: navegação, mensagens, sessão de usuário e layout compartilhado.
- uma página de login comum, com redirecionamento conforme o papel autenticado, e fluxos de troca de senha;
- área operacional própria do Administrador, com entradas para **Gerenciar Professores** e **Gerenciar Boletins**;
- gerenciamento de Professores: cadastro/edição, ativação/desativação, atribuição de cursos e redefinição de senha;
- gerenciamento de boletins: upload, conferência, disponibilização, listagem, arquivamento e restauração;
- perfil/configuração do Administrador, incluindo estado WhatsApp, número remetente institucional, cursos e períodos;
- Django Admin disponível ao Administrador como ferramenta técnica complementar, não como interface operacional principal;
- upload de PDF e feedback síncrono.
- revisão do lote com dados, nomes e prévias.
- página principal do Professor para envio: curso → turma → aluno pesquisável → DDD/número do Responsável → confirmação. A troca de senha e outras tarefas rápidas podem ser modais; fluxos mais longos podem usar páginas próprias.
- o Administrador pode iniciar envios a partir da área operacional própria; não precisa acessar o Django Admin para o fluxo de boletins.
- status/resultados de envio.

## Formulário de envio

1. Cursos carregados do servidor, limitados aos cursos atribuídos ao usuário.
2. Selecionar curso habilita e carrega turmas com boletins disponíveis.
3. Selecionar turma habilita busca/autocomplete de alunos.
4. Selecionar aluno mostra resumo do boletim/período.
5. Número do responsável: seletor de DDD brasileiro (por padrão 33) + número local.
6. O número remetente vem do perfil do Administrador e precisa corresponder à sessão WhatsApp pareada. Destinatário da cópia vem do perfil do solicitante (Professor ou Administrador); não é editável no envio.
7. Botão de envio só fica ativo com dados válidos e lote disponível.
8. Confirmação visual mostra aluno, curso/turma/período e ambos os destinatários.
9. Após submissão, mostrar o resultado da operação e habilitar ação de limpar para iniciar o próximo formulário.

A validação visual melhora a experiência, mas o servidor repete validação e autorização. O browser não é fonte confiável para cursos, números, destinatário da cópia ou ID do boletim. A interface do Professor não apresenta páginas administrativas ou técnicas e não acessa o Django Admin.

O fluxo principal do Professor é concentrado numa página de envio; isso não obriga todas as necessidades futuras a serem modais. A área do Administrador tem uma entrada com seções de Professores e Boletins, mas tarefas com várias etapas, como conferência de lote, podem ter páginas próprias em vez de serem forçadas a uma única tela ou modal.

## Formulário de cadastro de lote

- Upload recebe apenas PDF; curso, turma e período são extraídos do documento.
- Enquanto o request síncrono roda, mostrar progresso indeterminado/estado de aguardo e desabilitar nova submissão.
- Ao terminar, mostrar resultado; lote válido persiste como pendente de conferência.
- Estados de processamento são resposta da operação atual, não uma fila Celery no MVP.

## Conferência administrativa

Mostrar curso, turma, período, quantidade de páginas e alunos, lista completa de nomes, avisos e prévias inline autenticadas dos três primeiros e três últimos boletins, com possibilidade de abrir outros. Ações principais: **Confirmar e disponibilizar** e **Excluir lote**. O botão de exclusão deixa explícito que lote pendente é removido permanentemente.

## Seleção e interação

- Controles dependentes carregam dados por endpoints JSON Django da mesma origem.
- Busca por aluno deve lidar com nomes duplicados por complemento de exibição adicionado durante revisão administrativa.
- Estados vazios indicam a causa: professor sem curso associado, curso sem turma disponível, turma sem lote disponibilizado.
- Mensagens de sistema são visíveis, acessíveis e não revelam caminhos do filesystem, stack traces ou segredos.
- Formulários de mutação incluem CSRF; sessão usa cookies seguros em HTTPS.

## Arquivos estáticos e PDF

Django usa seu mecanismo staticfiles para CSS/JS da interface; no deploy, `collectstatic` coloca os arquivos estáticos na localização servida pelo Nginx. PDFs escolares não são static files: a prévia/download é uma resposta privada autorizada pelo Django, com cabeçalhos que evitam cache compartilhado.

## Referências

- [Django templates](https://docs.djangoproject.com/en/6.0/topics/templates/)
- [Django static files](https://docs.djangoproject.com/en/6.0/howto/static-files/)
