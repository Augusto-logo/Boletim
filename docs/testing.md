# Estratégia de testes

> O código inclui testes Django de modelos/bootstrap, testes de endpoints FastAPI com TestClient e testes de interface React com Vitest/Testing Library. Os fluxos de boletins e envio Neonize seguem como critérios de trabalho futuro, não como capacidades disponíveis.

## Ferramentas

- `pytest` e `pytest-django` como runner principal.
- Testes de unidade para parser pypdf, extração de curso/turma/período/nome, organização dos arquivos, normalização de telefone e regras de versão/estado.
- Testes de integração Django para autenticação, autorização por curso, upload, lote atômico, revisão, prévia protegida, arquivamento, restauração e exclusão.
- Adaptador/client Neonize falso em testes; CI não usa conta real nem envia mensagens reais.
- Testes de interface/API interna do adaptador com responses determinísticas sem sessão conectada real.
- Frontend: testes Vitest + React Testing Library para submissão do formulário, feedbacks, cliente Axios/interceptors e erros/timeout.
- Os testes do frontend ficam em `frontend/src/test/` e espelham as áreas/páginas de `frontend/src/` (por exemplo, `src/pages/profile/ProfilePage.tsx` corresponde a `src/test/pages/profile/ProfilePage.test.tsx`); o setup compartilhado fica em `frontend/src/test/setup.ts`.
- API: testes de endpoints FastAPI, validação Pydantic, sessão/identidade Django, autorização por curso e localização autorizada do PDF.

## Fixtures PDF

- PDFs sintéticos pequenos gerados para cobrir 2+ páginas por aluno, layout esperado e casos inválidos.
- PDF real de exemplo pode ser usado apenas localmente, sem versionar; nunca exigir que CI ou outro desenvolvedor tenha acesso a dados pessoais.
- Não incluir nomes, notas ou telefones reais em logs de teste, snapshots ou artefatos CI.

## Casos centrais

### Parser e lote

- número par/ímpar de páginas;
- leitura de primeira e penúltima páginas como início da última dupla;
- comparação de curso, turma, ano/período das extremidades;
- divergência: notificação, sem persistência;
- extração de nomes em cada primeira página de dupla;
- nome ausente: falha sem lote parcial;
- nome Unicode/acento e sanitização de caminho;
- duplicidade de nome e complemento de exibição;
- lote de uma turma/curso/período;
- curso/turma/período válido, período 1–3;
- falha após gerar alguns arquivos: cleanup e rollback compensatório;
- reenvio como nova versão, manter vigente até confirmação, arquivar anterior ao confirmar.

### Autenticação e autorização

- professor sem cursos não acessa recursos;
- professor de um curso não enumera/abre IDs de outro curso;
- lote pendente/arquivado não aparece nem é enviável;
- usuário inativo não opera;
- troca obrigatória de senha bloqueia demais views;
- bootstrap cria somente um Administrador, e primeira autenticação dele exige troca de senha;
- username duplicado sem distinção de caixa é rejeitado inclusive para contas inativas;
- telefone de Professor duplicado é rejeitado inclusive para contas inativas, mas não conflita com o telefone remetente do Administrador;
- Professor não acessa `/core/admin/`, páginas técnicas ou endpoints administrativos por URL direta;
- login comum direciona cada papel para sua área; Administrador usa a área operacional própria para gerenciar Professores, atribuições, perfil e boletins, mantendo acesso complementar ao Django Admin;
- Administrador pode selecionar qualquer curso/turma na área operacional, mas apenas boletins disponibilizados e não arquivados;
- Administrador redefine senha de Professor pela área operacional e invalida todas as sessões; desativação também invalida sessões, e reativação preserva atribuições de curso;
- alteração de senha do Administrador invalida outras sessões e mantém a sessão atual;
- envio usa o remetente E.164 do perfil Admin e fica bloqueado se telefone e sessão Neonize não corresponderem; alteração de telefone exige novo pareamento;
- endpoints JSON e prévias autenticados/autorizados.

### Envio

- confirma origem do número remetente e da cópia no backend para solicitações de Professor e Administrador;
- validação/normalização de telefone brasileiro;
- request Neonize recebe bytes e destinos autorizados, não caminho;
- chamada ao adaptador só retorna sucesso após confirmação da operação Neonize, sem alegar entrega/leitura;
- múltiplas requisições concorrentes sem exigir paralelismo do adaptador;
- timeout/resultado incerto não aciona retry automático nem grava status de envio no MVP.

## Verificações de implantação

- `manage.py check --deploy` em configuração de produção.
- Compose healthchecks e dependências prontas.
- Nginx serve estáticos e encaminha HTTPS; volume de PDF não tem rota pública.
- `.env` e sessão WhatsApp não aparecem em imagem ou logs.
- Teste manual de pareamento e envio de prova é separado de CI e requer confirmação do administrador.
