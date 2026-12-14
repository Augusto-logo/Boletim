# Estratégia de testes

## Testes automatizados

O backend possui testes unitários e de API com ASGI e bancos SQLite isolados para regras de negócio, persistência e autorização. Eles não iniciam containers nem dependem de serviços externos. O frontend usa Vitest e React Testing Library, além de verificações de lint e TypeScript via os alvos de projeto.

## Ferramentas

- Backend: `pytest` e `TestClient` do FastAPI/Starlette.
- Frontend: Vitest e React Testing Library.
- Dependências externas futuras devem ser substituídas por doubles/fakes nos testes automatizados; testes de CI não devem operar serviços ou contas reais.
- Os testes de processamento de lotes e rotas de importação usam `lote.pdf`, um PDF institucional local que não deve ser versionado. `make test` verifica sua existência: quando presente, executa todos os testes; quando ausente, omite os casos marcados como dependentes desse arquivo e continua com os demais.

## Desempenho

O harness de desempenho é separado dos testes automatizados. O plano vigente prevê 21 lotes sintéticos (735 alunos), cenários de 1/3/5 uploads concorrentes, aquecimento e três medições, uso de recursos e comparação com/sem colorização e senha; envios WhatsApp são simulados. Resultados e medições só devem ser descritos como concluídos quando houver relatório correspondente em `uncommitted_docs/testes/`.

Dados de auditoria de teste devem ser sintéticos e não conter dados pessoais reais. `lote.pdf` é um documento sensível local necessário para executar integralmente os testes de processamento e importação. A cobertura detalhada permanece nos testes unitários, nas verificações dos tickets e nos relatórios de desempenho.
