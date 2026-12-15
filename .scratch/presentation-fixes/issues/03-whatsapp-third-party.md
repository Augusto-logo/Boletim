Type: task
Status: done

# Envio para terceiros no WhatsApp

## Objetivo

Fazer o envio de boletim para um número diferente do número institucional pareado.

## Sintoma

- Ping para o número institucional funciona.
- Envio para o próprio número institucional cadastrado funciona.
- Envio para um número Y, brasileiro e com WhatsApp, não funciona.

## Fatos do código

- O fluxo ativo `POST /api/v1/whatsapp/send-pdf` usa o telefone do payload; não há comparação com o número pareado.
- O ping é o único fluxo que envia sempre para o número institucional.
- Existe um adaptador antigo compilado em `neonize-adapter/__pycache__/` com uma checagem "destinatário == número conectado", mas ele não é usado pelo backend atual nem pelo compose.
- O frontend aceita alguns formatos que o backend rejeita; o backend exige DDD oficial e número local fixo de 8 dígitos ou celular de 9 dígitos começando em 9.

## Diagnóstico

1. Reproduzir pelo formulário "Enviar boletins" para Y e registrar:
   - status HTTP e corpo da resposta;
   - mensagem exibida na UI;
   - log do backend, se houver.
2. Se o status for `422`, o problema é validação/formatação do telefone. Alinhar o frontend ao backend e exibir a mensagem exata.
3. Se o status for `502`, capturar a exceção do Neonize e o JID de destino.
4. Se o status for `200`/`sent`, o provedor aceitou o envio:
   - testar uma mensagem de texto para Y;
   - testar o envio manual pelo aplicativo institucional para Y;
   - testar um segundo número Y2.
5. Comparar os resultados:
   - manual funciona e API não: foco no JID/documento do Neonize;
   - texto funciona e documento não: foco no envio de documento;
   - nenhum funciona: foco em restrição da conta WhatsApp.
6. Adicionar log temporário do JID de destino e da resposta do provedor, sem expor telefone completo em produção.

## Correção mínima

- Corrigir a causa encontrada no diagnóstico.
- Alinhar a validação do telefone no frontend com o backend.
- Não alterar o adaptador legado, a menos que ele esteja realmente em execução no ambiente.
- Não criar fila, retry automático ou histórico de entrega.

## Critérios de aceite

- Enviar um boletim para Y (diferente do número institucional) entrega o PDF.
- Enviar para o número institucional continua funcionando.
- Número inválido mostra erro claro na UI.
- Teste com cliente falso cobre o destino do payload; teste manual real com X e Y confirma a entrega.

## Pendência de informação

- Confirmar se a UI mostra sucesso ou erro ao enviar para Y. O ticket cobre os dois caminhos, mas o diagnóstico começa por esse dado.
- O usuário tem vários números brasileiros com WhatsApp disponíveis para o teste real; podem ser incluídos no chat quando o teste for executado.

## Resultado

- Logs do backend para o boletim 375 registraram duas falhas `no LID found` para o destinatário, ambas com resultado de envio incerto.
- No Neonize 0.10.0, `is_on_whatsapp()` consulta o destinatário e o whatsmeow grava o mapeamento PN↔LID retornado pelo WhatsApp. O adaptador passou a resolver o JID antes do envio e não envia quando a consulta não retorna um destinatário válido.
- Testes isolados cobrem JID LID resolvido e ausência de resultado; 11 testes WhatsApp passaram.
- O usuário implantou a alteração e confirmou envio bem-sucedido para diferentes números de telefone pelo formulário. Não houve reenvio diagnóstico dos boletins anteriores.
- A validação visual de número inválido no frontend e seu alinhamento com o backend permanecem como melhoria separada.
