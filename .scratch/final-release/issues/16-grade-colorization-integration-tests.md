Type: task
Status: open
Blocked by: 15

# Testes de integração da correção de colorização

## Objetivo

Atualizar a suíte de integração com a pilha completa para validar a correção do ticket 15 através das rotas reais, contra PostgreSQL, backend e Nginx em containers, sem depender de WhatsApp real ou dados acadêmicos reais.

## Escopo

- Atualizar o ticket 09 e sua implementação de integração para usar fixtures sintéticas que cubram as regras e falhas corrigidas pelo ticket 15.
- Cobrir upload de lote válido com colorização e criptografia, além de falhas de reconhecimento de tabela e aluno com mais de duas páginas.
- Verificar que falhas retornam `422` e não deixam lote, boletins, arquivos ou Curso parcial (observando a semântica de Curso automático já implementada).
- Verificar em PDFs baixados que as notas finais elegíveis do período vigente estão coloridas, os limites/ausências e colunas intermediárias não estão, texto e duas páginas são preservados e a senha AES-128 abre o PDF.
- Cobrir o caso de tabela na segunda página com cabeçalho repetido, linha `Total` e legenda não coloridas.
- Manter a suíte rápida separada, sem exigir containers; nenhum envio real de WhatsApp.

## Pré-requisitos

- Ticket 15 resolvido e critérios de processamento estabilizados.
- Base de suíte de integração definida no ticket 09; se o ticket 09 ainda não estiver implementado, este ticket deve complementar seus requisitos, não duplicar configuração Compose, preparação ou limpeza.

## Critérios de aceite

- [ ] A suíte de integração executada por `make test-integration` cobre as correções e regressões do ticket 15 através da API/Nginx.
- [ ] Casos válido e inválidos deixam exatamente o estado e os arquivos esperados, sem resíduo parcial.
- [ ] PDF final é validado por conteúdo, páginas, preenchimentos e senha; nenhum caso usa documentos acadêmicos reais.
- [ ] Testes são repetíveis contra PostgreSQL real e não enviam mensagens por WhatsApp real.
- [ ] A suíte rápida continua independente da pilha de integração.
- [ ] Documentação do ticket 09 e do fluxo de teste identifica os cenários adicionados e seu tempo de execução.

## Testes

- Executar a suíte de integração completa pelo alvo oficial após duas execuções consecutivas, verificando isolamento e limpeza.
- Executar a suíte rápida e confirmar que não requer os serviços Compose.
- Confirmar que logs de falha são suficientes para diagnóstico e não expõem senhas ou dados pessoais.

## Notas

- O ticket 09 permanece responsável pela infraestrutura geral da suíte completa; o ticket 16 é apenas a extensão específica de regressão de colorização do ticket 15.
- Não commitar sem solicitação explícita.
