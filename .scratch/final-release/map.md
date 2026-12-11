# Mapa: versão final do Boletim para o TCC

## Objetivo

Planejar e executar a versão final do Boletim para o TCC, sem antecipar implementação antes do fechamento das decisões.

## Decisões fechadas

- O repositório `Boletim` é a fonte de verdade; `uncommitted_docs/` permanece fora do Git.
- Requisitos curtos em `docs/requisitos/`, com IDs preservados e apenas RNF11–RNF13 novos.
- Curso criado automaticamente no upload; CRUD e exclusão em cascata mantidos; duplicidade continua `409`.
- Frontend envia um PDF por requisição, com até três concorrentes; cada lote é atômico.
- Seleção múltipla com `react-dropzone`: 20 arquivos, 20 MB cada, 200 MB por seleção, status ao vivo e modal-resumo; 20 arquivos e 200 MB são limites da interface, e o backend valida 20 MB por arquivo.
- Nginx com `NGINX_CLIENT_MAX_BODY_SIZE=25m` para cobrir o overhead do multipart.
- PDF com AES-128, senha `sje<ano><período>`, senha de proprietário aleatória não armazenada e sem coluna no banco.
- Senha exibida apenas na tabela/modal de lotes, nunca no envio, na legenda ou na auditoria.
- Estratégia de processamento PDF a confirmar pelo ticket 02, comparando extração, fatiamento, colorização, criptografia e preparação para persistência; PyMuPDF apenas teórico por licença AGPL.
- Legenda do WhatsApp com o nome de exibição e sem a senha.
- Auditoria append-only com ator, ação, alvo, resultado, data/hora e metadados; telefone mascarado.
- 21 lotes × 35 alunos = 735 alunos; 7 turmas por ano × 3 anos; cursos 6/6/6/3.
- Proporções de notas baixas: 4 lotes em 90%, 4 em 70%, 4 em 50%, 4 em 30%, 4 em 10% e 1 em 0%.
- Harness Python/httpx sobre o Compose, cenários 1/3/5, aquecimento + três medições, CPU/RAM e comparação com/sem colorização e senha.
- Cliente WhatsApp simulado para 735 envios, com ~5 s entre entregas, sem envio real.
- Processamento síncrono por lote; fila/worker apenas se os testes indicarem necessidade.
- Fixtures com `reportlab`, exemplo anonimizado em `docs/exemplos/`, lotes em `uncommitted_docs/lotes/`.
- Branch `feat/implement-colored-pdf` mantida como referência; implementação em nova branch.

## Tickets

### Fase 0 — Base de dados de teste e requisitos

- [11 — Refatoração curta de RF, RNF e RP](issues/11-requirements-refactor.md) — sem bloqueio.

### Fase 1 — Spike e implementação do PDF

- [03 — Colorização e senha no processamento](issues/03-colorization-and-password.md) — bloqueio do estudo 02 removido por solicitação; validações finais incorporadas aos critérios deste ticket.
- [15 — Robustez da colorização de notas](issues/15-grade-colorization-robustness.md) — pendências de implementação extraídas do ticket 03.
- [16 — Testes de integração da correção de colorização](issues/16-grade-colorization-integration-tests.md) — bloqueado por 15; complementa o ticket 09.
- [14 — Senha na listagem e nos detalhes do lote](issues/14-batch-password-ui.md) — bloqueado por 03.

### Fase 2 — Funcionalidades independentes

- [04 — Upload múltiplo no frontend](issues/04-multiple-upload.md) — sem bloqueio técnico; integra com 03 e 05. Resolvido no commit `484022d`.
- [05 — Criação automática de Curso](issues/05-auto-course.md) — sem bloqueio. Resolvido nesta sessão.
- [06 — Legenda no envio por WhatsApp](issues/06-whatsapp-caption.md) — sem bloqueio. Resolvido nesta sessão.
- [07 — Persistência e instrumentação da auditoria](issues/07-audit-persistence.md) — sem bloqueio; integra com 03, 05 e 06. Resolvido nesta sessão.

### Fase 3 — Consulta e verificação

- [08 — Página e API de auditoria](issues/08-audit-page.md) — sem bloqueio (07 resolvido). Resolvido nesta sessão.
- [09 — Testes de integração com a pilha completa](issues/09-integration-tests.md) — bloqueado por 03, 04, 05, 06 e 07; ampliar pelos cenários específicos do 16.
- [10 — Harness de desempenho](issues/10-performance-harness.md) — bloqueado por 03, 05, 06, 07 e 09.

### Fase 4 — Documentação e fechamento

- [12 — ER e documentação viva](issues/12-er-and-living-docs.md) — bloqueado por 03–11 e 14.
- [13 — Verificação final da release](issues/13-release-verification.md) — bloqueado por 03–14.

## Estado real

- Tickets 01 e 02 removidos do scratch a pedido do usuário; o estudo comparativo feito nesta sessão permanece em `uncommitted_docs/spikes/colorization.md`.
- Ticket 03 foi revisado: as pendências de robustez e integração foram separadas nos tickets 15 e 16; a decisão sobre colorir colunas finais de outros períodos continua em aberto.
- A branch `feat/implement-colored-pdf` contém uma tentativa de colorização com coordenadas fixas; o teste do fixture real falha em `Unable to locate the N1E cell for table row 8784`.
- O ticket `.scratch/grade-note-highlighting/issues/01-highlight-grade-cells.md` afirmava implementação concluída; foi marcado como superado por este plano.
- O RF/RNF longo em `uncommitted_docs/` será substituído pelos arquivos curtos de `docs/requisitos/`.
- `docs/decisions.md` e `docs/pdf-processing.md` ainda têm trechos da versão anterior; o ticket 12 fará a atualização completa.
- Ticket 05 resolvido: Curso é criado automaticamente no upload quando o nome normalizado não existe, com savepoint e auditoria `batch_import`; upload e Curso compartilham a transação.
- Ticket 07 resolvido: `audit_events` append-only, instrumentação de gestão e envios, sanitização e testes em SQLite/PostgreSQL. O ticket 08 pode consumir a tabela.
- Ticket 08 resolvido: API de consulta paginada exclusiva do Superusuário e página `/auditoria` com filtros e metadados sanitizados.
- Ticket 06 resolvido: envios incluem legenda com nome de exibição, sem senha, com limite de 1024 caracteres.
- O teste PostgreSQL opt-in usa `TEST_POSTGRES_URL`; o ticket 09 deve integrá-lo à suíte completa com banco de teste dedicado.

## Ordem de execução recomendada

1. 11.
2. 15, concluindo a implementação pendente do ticket 03.
3. 04, 05, 06, 07 e 14 em paralelo, com revisão de integração.
4. 08.
5. 09 e 16, depois 10.
6. 12 e 13.
