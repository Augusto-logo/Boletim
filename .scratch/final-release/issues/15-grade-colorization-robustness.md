Type: task
Status: open
Blocked by: 02

# Robustez da colorização de notas

## Objetivo

Completar o ticket 03 corrigindo a localização geométrica das notas e garantindo falha atômica quando a tabela de notas não puder ser reconhecida, sem regredir colorização, divisão em PDFs de duas páginas ou criptografia AES-128.

## Contexto

- O código atual localiza células de nota com geometria extraída pelo `pdfplumber` em `backend/src/report_cards/services.py`.
- O ticket 03 continua sem aceite em: colorização de todas as células finais do período vigente (incluindo casos e limites requeridos) e rejeição do lote quando cabeçalho/tabela não é reconhecido.
- O teste do fixture institucional `docs/SJIT-Nutrition.pdf` falha atualmente ao localizar a célula `N1E` da linha 8784. Não usar coordenadas fixas específicas do fixture como solução geral.
- O ticket 03 observou que a eventual colorização de colunas finais de outros períodos continua uma decisão aberta; manter apenas o período do boletim cadastrado até decisão explícita.

## Escopo

- Investigar a falha de localização do fixture institucional e corrigir o reconhecimento de colunas/linhas para geometrias reais, sem regredir os PDFs sintéticos.
- Aplicar o preenchimento somente às notas finais do período acadêmico vigente (`NF1`, `NF2`, `F3` e `MFD/Conceito`, conforme aplicável) quando `0,0 < nota < 5,9`.
- Cobrir valores com vírgula e ponto, limites `0,0`, `4,9`, `5,0`, `5,8`, `5,9` e `6,0`, vazio e `-`; não colorir colunas intermediárias.
- Rejeitar, como `PdfProcessingError`, tabela/cabeçalho não reconhecido ou aluno que exija mais de duas páginas; preservar rollback e limpeza, sem registros ou PDFs parciais.
- Manter a linha `Total` e legendas sem preenchimento e aceitar cabeçalho repetido quando a tabela continua na segunda página.
- Preservar a sequência de colorização antes da criptografia e todas as garantias atuais de AES-128, senha derivada e senha de proprietário aleatória não persistida.
- Atualizar `docs/pdf-processing.md` somente quanto às regras e limitações que a correção alterar; a atualização geral de documentação permanece no ticket 12.

## Fora de escopo

- Testes pela pilha Compose/PostgreSQL/Nginx e fluxos HTTP: ticket 16.
- Medições de desempenho e lote de 35 alunos estão fora do escopo deste ticket e aguardam planejamento próprio.
- Decidir colorização de períodos diferentes do vigente.
- Rejeitar valores de nota inválidos, salvo se necessário para impedir interpretação incorreta; qualquer ampliação deve ser justificada e documentada.

## Critérios de aceite

- [ ] O fixture institucional e os lotes sintéticos são processados sem erro de localização de coluna/linha.
- [ ] As notas finais aplicáveis do período vigente recebem preenchimento somente quando `0,0 < nota < 5,9`; limites, ausências e colunas intermediárias permanecem sem preenchimento.
- [ ] Tabela na segunda página com cabeçalho repetido, linha `Total` e legenda mantêm o comportamento esperado.
- [ ] Cabeçalho/tabela não reconhecido e aluno com mais de duas páginas rejeitam o lote inteiro, sem estado persistido parcial.
- [ ] PDFs individuais continuam com duas páginas, texto preservado, colorização antes da cifra e senha AES-128 correta; sem senha não abrem.
- [ ] Testes unitários/de processamento e de API relevantes passam; não se introduzem coordenadas fixas específicas de um documento.
- [ ] As decisões e limitações atualizadas são registradas na documentação de processamento.

## Testes

- Reproduzir e corrigir a falha do fixture real `docs/SJIT-Nutrition.pdf` quando disponível; o teste não deve ser silenciosamente pulado em ambiente de desenvolvimento que possua o fixture.
- Ampliar os PDFs sintéticos para exercer posicionamento variável, cabeçalho ausente, colunas deslocadas, notas de limite e aluno excedendo duas páginas.
- Verificar cores/retângulos geometricamente, texto, páginas, senha correta e falha de leitura sem senha.
- Testar endpoint de upload para confirmar `422` e ausência de lote/arquivos parciais nos casos de processamento inválido.
- Executar a suíte rápida do backend.

## Dependências

- O spike 02 e o ticket 03 existentes dão contexto; a dependência do estudo 02 pode ser removida se a decisão técnica já documentada bastar.
- Ticket 16 depende deste ticket e cobre a confirmação por integração.

## Notas

- A tentativa anterior com coordenadas fixas não deve ser usada como base sem corrigir a generalização; ver o estado descrito em `.scratch/final-release/map.md`.
- Não commitar sem solicitação explícita.
