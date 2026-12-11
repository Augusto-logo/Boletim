# Testes de integração

## Propósito

A suíte de integração exercita a aplicação real pela rota HTTP completa: cliente `httpx` → Nginx → backend ASGI → PostgreSQL. Ela verifica comportamentos que os testes unitários não cobrem bem, como configuração do proxy, migrações, persistência e restrições do banco.

A pilha é descartável e separada da pilha de desenvolvimento: o projeto Compose usa o nome `boletim-test`, portas próprias, banco e volumes de teste. O cliente WhatsApp é substituído pelo fake de `backend/src/entrypoints/integration_asgi.py`; não há conexão nem envio real.

## Executar

Na raiz do repositório, execute:

```bash
make test-integration
```

O alvo faz, em ordem:

1. remove uma pilha de teste anterior, incluindo os volumes;
2. prepara o diretório local usado pelo fake WhatsApp e inicia PostgreSQL e frontend;
3. aguarda o PostgreSQL e aplica as migrações Alembic;
4. inicia o backend de integração e cria o Superusuário e o usuário comum sintético;
5. inicia Nginx e aguarda os healthchecks;
6. define as URLs e o caminho de estado temporário, então executa `backend/tests/integration` com a marca `integration`;
7. ao terminar — com sucesso ou erro — derruba os containers e remove os volumes e arquivos temporários do fake.

O alvo é intencionalmente independente de `make test` e não faz parte de `make check`. Para executar a suíte diretamente, configure `BOLETIM_INTEGRATION_BASE_URL` e `TEST_POSTGRES_URL`; sem essas variáveis, os testes são pulados. A execução direta pressupõe que a pilha já esteja inicializada.

## Isolamento e dados de teste

`compose.test.yaml` substitui portas, banco, volumes e redes da configuração normal. O Nginx de teste usa `NGINX_CLIENT_MAX_BODY_SIZE=25m` e timeout de proxy adequado ao processamento de uploads. PDFs e nomes são sintéticos, gerados com a fixture compartilhada `backend/tests/pdf_fixtures.py`.

O fake WhatsApp guarda apenas um outbox local com metadados de documentos e legendas. O arquivo `fail-next-document` faz a próxima tentativa falhar para validar o caminho de erro incerto. Os dados do fake ficam no diretório ignorado `backend/.integration-state` e são removidos pelo alvo Make.

## Cenários cobertos

Os testes em `backend/tests/integration/test_full_stack.py` cobrem atualmente:

- upload HTTP, criação automática de Curso e rejeição de lote duplicado;
- download de PDF protegido por senha, leitura de texto e verificação de colorização;
- envio pelo fake WhatsApp, legenda e nome do anexo;
- autorização de Superusuário, usuário comum e cliente anônimo;
- falhas de processamento e eventos de auditoria, com telefone mascarado;
- imutabilidade de eventos de auditoria, tentando `UPDATE` e `DELETE` diretamente no PostgreSQL.

Os casos de regressão HTTP da colorização pertencem ao ticket 16 e dependem da robustez implementada no ticket 15. A suíte atual não deve ser considerada completa até que todos os cenários do ticket 09 passem, incluindo repetição consecutiva e concorrência de uploads.

## Diagnóstico de falhas

O alvo Make usa `set -e` e um `trap` de limpeza, então a primeira falha interrompe a sequência e remove a pilha. O pytest mostra a resposta HTTP e o teste que falhou; senhas e telefones completos não devem ser incluídos em mensagens de erro ou logs.

Para investigar preservando logs antes da limpeza automática, execute a preparação da pilha manualmente com os comandos Compose presentes no alvo `test-integration`, depois consulte `docker compose -p boletim-test -f compose.yaml -f compose.test.yaml logs`. Ao terminar o diagnóstico, remova a pilha descartável com `docker compose -p boletim-test -f compose.yaml -f compose.test.yaml down --volumes --remove-orphans`.

## Critério de conclusão

Uma execução válida termina com todos os testes aprovados e sem containers, volumes ou arquivos temporários restantes. Para demonstrar repetibilidade, execute `make test-integration` duas vezes seguidas; cada rodada precisa partir de banco e volumes limpos.
