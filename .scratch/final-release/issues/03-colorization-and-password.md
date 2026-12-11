Type: task
Status: split

# Colorização e senha no processamento do lote

## Objetivo

Integrar ao processamento de cada lote a colorização das notas baixas e a proteção AES-128 dos PDFs individuais, mantendo o lote atômico e sem persistir a senha.

## Escopo

- Implementar a colorização com base no estudo exploratório disponível em `uncommitted_docs/spikes/colorization.md`, que compara extração, fatiamento, transformação e criptografia; a recomendação provisória é `pdfplumber` para análise e `pypdf` para preencher, dividir e gravar, ainda dependente das validações deste ticket.
- Adicionar `pdfplumber` às dependências de runtime (licença MIT) e `cryptography` caso o `pypdf` exija para AES-128.
- Processar as duas páginas do aluno; quando a tabela continuar na página 2, usar o cabeçalho repetido.
- Ignorar a linha `Total`, a legenda e qualquer conteúdo que não seja célula de nota.
- Aplicar preenchimento vermelho claro atrás do texto nas notas finais do período acadêmico vigente indicado no PDF, quando `0,0 < nota < 5,9`. A decisão sobre colorir também colunas de outros períodos permanece em aberto. Não colorir notas intermediárias (por exemplo, `N1E`, `R1E`, `N2E`, `R2P`, `N3`).
- Aceitar vírgula e ponto; tratar célula vazia e `-` como ausência de nota.
- Rejeitar o lote se a tabela/cabeçalho não for reconhecida ou se o aluno precisar de mais de duas páginas. A rejeição por valor de nota inválido fica fora desta etapa.
- Criptografar cada PDF individual com AES-128 depois da colorização.
- Usar senha de abertura `sje<ano><período>` (prefixo minúsculo) e senha de proprietário aleatória, gerada em tempo de execução e nunca armazenada ou registrada.
- Liberar permissões de impressão, cópia e acessibilidade.
- Não adicionar coluna de senha ao banco.
- Expor a senha derivada na listagem de lotes para o Superusuário; não incluí-la na tela de envio, na legenda, na auditoria ou em logs.
- Medições de processamento e ajuste de timeout ficam adiados para uma etapa futura.
- O caso de tabela vazada fica adiado por indisponibilidade de um PDF de teste.
- Atualizar `docs/pdf-processing.md` para remover a seção de “implementação futura” e registrar o pipeline real.

## Implementação sugerida

1. Criar um módulo de transformação de PDF com funções puras:
   - `find_low_grade_cells(page, ...)` → retângulos;
   - `apply_cell_fills(page, rectangles)`;
   - `encrypt_pdf(pdf_bytes, user_password)`.
2. Integrar em `process_batch_pdf`:
   - extrair o período acadêmico;
   - derivar a senha;
   - para cada aluno, montar o PDF de duas páginas;
   - colorir as duas páginas;
   - criptografar;
   - devolver os bytes finais.
3. Manter `persist_processed_batch` sem conhecer a senha; ele recebe apenas os bytes já protegidos.
4. Adicionar um helper de senha derivada, usado tanto no processamento quanto na resposta da listagem.
5. Tratar falhas de colorização/criptografia como `PdfProcessingError`, garantindo rollback e limpeza.

## Critérios de aceite

- [ ] Os lotes são divididos em PDFs individuais de duas páginas, colorizados e criptografados; a medição de 35 alunos fica adiada.
- [x] Cada PDF abre com a senha `sje<ano><período>` e não abre sem senha.
- [x] A senha de proprietário é aleatória e não é armazenada em banco, arquivo, log ou auditoria.
- [ ] As notas finais (`NF1`, `NF2`, `F3` e `MFD/Conceito`) do período vigente são coloridas quando `0,0 < nota < 5,9`; `0,0`, notas `>= 5,9`, vazias e `-` não são coloridas. Colunas intermediárias ficam sem cor. A eventual inclusão de colunas de outros períodos ainda será decidida.
- [x] A tabela na página 2, com cabeçalho repetido, é colorida corretamente quando aplicável.
- [x] A linha `Total` e a legenda não são coloridas.
- [ ] Uma tabela não reconhecida rejeita o lote inteiro, sem PDFs ou registros parciais. Rejeição por valor inválido não faz parte desta etapa.
- [x] A listagem de lotes exibe a senha derivada para o Superusuário.
- [x] A senha não aparece em `GET /report-cards/options`, na resposta do envio, na legenda ou nos eventos de auditoria.
- [ ] Medição do lote e ajuste do timeout ficam adiados para etapa futura.
- [ ] Os testes de processamento e de API passam.
- [x] `pdfplumber` e `cryptography` estão declarados no grupo correto e no lockfile, sem dependência AGPL no runtime.

## Testes

- Casos de notas finais: 0,0; 4,9; 5,0; 5,8; 5,9; 6,0; vírgula; ponto; vazio; `-`. Cobrir também que as colunas intermediárias não são coloridas. Texto inválido não será usado para rejeição nesta etapa.
- Tabela sem notas baixas, tabela inteira baixa e tabela que continua na página 2.
- Cabeçalho ausente ou tabela não reconhecida → lote rejeitado. Teste de tabela vazada adiado por falta de fixture.
- PDF individual com senha correta abre e mantém o texto e os retângulos de preenchimento; sem senha, a leitura falha.
- Verificação de que a senha não está no JSON de opções, na legenda, na auditoria ou nos logs.
- Teste de regressão do fixture real e dos lotes sintéticos.
- Medição de desempenho e teste de tabela vazada adiados para etapa futura.
- A regra de colorir colunas finais de períodos anteriores/posteriores ao período vigente permanece em aberto; até nova decisão, somente o período do boletim cadastrado deve ser colorido.

## Notas

- A branch `feat/implement-colored-pdf` não deve ser mesclada; usar uma branch nova.
- A fórmula da senha é imutável nesta versão; registrar essa limitação na documentação.
- A colorização deve ocorrer antes da criptografia, porque o conteúdo precisa ser editável.
- O lote original continua sendo descartado após o processamento.
- O trabalho remanescente de implementação foi separado para [15 — Robustez da colorização de notas](15-grade-colorization-robustness.md); a verificação ponta a ponta foi separada para [16 — Testes de integração da correção de colorização](16-grade-colorization-integration-tests.md).
