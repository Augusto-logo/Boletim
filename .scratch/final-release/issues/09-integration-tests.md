Type: task
Status: open
Blocked by: 03, 04, 05, 06, 07

# Testes de integração com a pilha completa

## Objetivo

Validar o fluxo completo da versão final contra PostgreSQL real, Nginx e backend em containers, cobrindo upload, curso automático, colorização, senha, legenda, auditoria e autorização.

## Escopo

- Criar uma suíte de integração separada da suíte rápida.
- Usar um projeto Compose isolado (`boletim-test`) com portas, banco e volumes próprios.
- Criar `compose.test.yaml` com:
  - banco de teste;
  - volume de PDFs de teste;
  - porta do Nginx diferente da de desenvolvimento;
  - timeout de upload compatível com o processamento;
  - `NGINX_CLIENT_MAX_BODY_SIZE=25m` para o multipart.
- Adicionar alvo `make test-integration` na raiz.
- A suíte deve:
  1. subir a pilha limpa;
  2. aplicar migrações;
  3. criar o Superusuário;
  4. executar os cenários;
  5. derrubar a pilha e remover volumes.
- Usar `httpx` contra o Nginx, autenticando com o Superusuário.
- Usar um cliente WhatsApp falso; nenhum envio real.
- Criar um cliente falso mínimo e um ponto de injeção no app de teste; o harness de desempenho (ticket 10) reutiliza e estende esse cliente.
- O backend de teste usa um entrypoint ASGI de teste que injeta o cliente falso; o código de produção não ganha condicionais de teste.
- Usar fixtures sintéticas do ticket 01 ou fixtures pequenas equivalentes.
- Incorporar os cenários HTTP/PostgreSQL de regressão de colorização especificados no ticket [16](16-grade-colorization-integration-tests.md), depois da correção do ticket 15.

## Cenários mínimos

1. **Upload e curso automático**
   - Enviar um lote de Curso inexistente → `201`, Curso criado, 35 boletins.
   - Enviar outro lote do mesmo Curso → reutiliza o Curso.
   - Enviar o mesmo lote novamente → `409`.
   - Enviar três lotes concorrentes de turmas diferentes do mesmo Curso novo → todos concluem, sem duplicata de Curso.

2. **PDF protegido e colorido**
   - Baixar um PDF individual.
   - Verificar que sem senha não abre.
   - Abrir com `SJE<ano><período>` e conferir texto e preenchimentos.
   - Verificar nota 5,9, vazia e `-` sem preenchimento.
   - Verificar tabela na página 2.

3. **Envio e legenda**
   - Enviar um boletim para telefone sintético.
   - Verificar a legenda exata, o nome do anexo e a ausência da senha.
   - Verificar o evento de auditoria com telefone mascarado.

4. **Auditoria**
   - Consultar eventos como Superusuário.
   - Verificar filtros, paginação e ordenação.
   - Verificar `403` para usuário comum.
   - Verificar que não há rota de alteração/exclusão.
   - No PostgreSQL, tentar `UPDATE`/`DELETE` direto e confirmar bloqueio.

5. **Falhas e atomicidade**
   - PDF inválido → `422`, sem lote parcial.
   - Tabela não reconhecida → `422`, sem lote parcial.
   - Valor de nota inválido → `422`, sem lote parcial.
   - Falha simulada do WhatsApp → resposta de erro/incerto, auditoria registrada, sem reenvio automático.

6. **Autorização**
   - Usuário comum não faz upload, não acessa auditoria e não gerencia Cursos.
   - Usuário comum envia boletim normalmente.

## Critérios de aceite

- [ ] `make test-integration` sobe a pilha limpa, executa a suíte e limpa tudo.
- [ ] A suíte não depende de dados reais nem de WhatsApp real.
- [ ] Os cenários acima passam de forma repetível.
- [ ] Os testes usam PostgreSQL real, não SQLite.
- [ ] A suíte rápida `make test` continua independente e não sobe containers.
- [ ] O tempo total da suíte é documentado.
- [ ] Falhas deixam logs suficientes para diagnóstico, sem expor senhas ou telefones completos.

## Testes

- Testes de integração marcados com `@pytest.mark.integration`.
- Script de preparação e limpeza da pilha.
- Verificação de que os volumes são removidos ao final.
- Teste de repetição: rodar a suíte duas vezes seguidas sem resíduos.

## Notas

- A suíte de integração pode usar 3 lotes sintéticos; os 21 lotes ficam no harness de desempenho.
- O cliente WhatsApp falso deve implementar a mesma interface usada em produção.
- O `make test-integration` não deve ser executado no `make check` padrão.
