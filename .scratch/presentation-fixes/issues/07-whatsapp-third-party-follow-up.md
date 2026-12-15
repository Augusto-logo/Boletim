Type: task
Status: resolved
Blocked by: 03

# Alinhar validação de telefone do envio de boletins

## Objetivo

Evitar que o formulário aceite números que o backend rejeitará e apresentar uma mensagem clara quando o destino não puder ser resolvido no WhatsApp.

## Contexto

- O ticket 03 confirmou envio bem-sucedido para números diferentes do institucional após a resolução do JID no Neonize.
- O diagnóstico do ticket 03 identificou uma divergência restante: o frontend aceita alguns formatos que a normalização brasileira do backend rejeita.
- O backend valida DDD oficial e números locais de 8 dígitos ou celulares de 9 dígitos iniciados por 9.
- A consulta `is_on_whatsapp()` pode não retornar um contato válido; nesse caso o adaptador não envia o documento.

## Plano

1. Revisar `frontend/src/pages/send-report-card/utils.ts` e `backend/src/core/phone_numbers.py` para documentar a matriz exata de entradas aceitas e normalizadas.
2. Ajustar validação/feedback do formulário para espelhar as regras do backend, sem impedir digitação progressiva.
3. Traduzir a falha de resolução do destino em uma resposta segura e acionável na API/UI, sem expor JID, telefone completo ou detalhes do provedor.
4. Adicionar testes frontend para formatos aceitos/rejeitados e teste de endpoint para destino não resolvido.
5. Verificar casos de 8 dígitos, celular de 9 dígitos, DDD inválido, DDD com zero à esquerda, prefixo internacional e caracteres de formatação.

## Critérios de aceite

- Todo número aceito pelo formulário passa pela mesma regra de negócio do backend.
- Números inválidos recebem feedback antes do envio e uma mensagem de API permanece clara para clientes não-browser.
- Destino não encontrado no WhatsApp não gera tentativa de envio nem resposta genérica de falha externa.
- Testes frontend e backend cobrem os casos-limite acordados.

## Fora de escopo

- Retry automático ou garantia de entrega.
- Histórico de entrega, filas ou alteração do protocolo Neonize.
- Reenviar boletins cujo resultado anterior foi incerto.

## Answer

- Frontend e backend agora compartilham os mesmos critérios para DDD e número local; o formulário mostra feedback para entradas completas inválidas sem bloquear a digitação progressiva.
- O lookup sem destinatário (inclusive erro de resolução do Neonize) evita o envio e retorna orientação segura e acionável. Resultado de envio incerto continua distinguido e não recomenda retry automático.
- Testes focados de telefone, formulário, adaptador Neonize e endpoint passaram. ESLint, TypeScript, Prettier, Ruff e Mypy também passaram.
- Verificações finais executadas em 2026-12-15.
