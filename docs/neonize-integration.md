# Integração WhatsApp com Neonize

## Estado

Neonize é usado pelo backend para parear e enviar mensagens da conta institucional. O protocolo é não oficial e pode mudar ou sofrer restrições do WhatsApp.

## Intregração

A integração fica encapsulada em `backend/src/integrations/neonize/`; `backend/src/whatsapp/services.py` coordena o uso e endpoints não conhecem detalhes do cliente. A sessão SQLite e os metadados de telefone ficam no diretório persistente `WHATSAPP_SESSION_DIR` (padrão `/data/whatsapp`). Além disso, o Neonize execute uma única instância por conta institucional.

Fontes para avaliação: [repositório Neonize](https://github.com/krypton-byte/neonize), documentação de [autenticação](https://github.com/krypton-byte/neonize/blob/master/docs/getting-started/authentication.md), [sessões](https://github.com/krypton-byte/neonize/blob/master/docs/core-concepts/sessions-and-storage.md), [mensagens](https://github.com/krypton-byte/neonize/blob/master/docs/guides/sending-messages.md) e [mídia](https://github.com/krypton-byte/neonize/blob/master/docs/guides/media-handling.md).

## Endpoints

- `POST /api/v1/whatsapp/pairing`: recebe telefone E.164 e retorna o código temporário de pareamento.
- `GET /api/v1/whatsapp/status`: consulta `not_configured`, `pairing`, `connected` ou `disconnected` e o número vinculado (ou em pareamento) em `phone_number`, sem enviar mensagens.
- `DELETE /api/v1/whatsapp/registration`: desvincula o número institucional. Com a sessão conectada, invalida as credenciais via logout e apaga os arquivos locais; desconectada, apaga os arquivos locais e informa que o dispositivo pode continuar listado no WhatsApp. Retorna `204`.
- `POST /api/v1/whatsapp/ping`: envia exatamente `ping` ao telefone vinculado somente quando conectado.
- `POST /api/v1/whatsapp/send-pdf`: envia o PDF associado ao ID inteiro de um boletim individual a um único telefone brasileiro informado como dígitos E.164. O anexo usa o nome de exibição sanitizado do aluno mais `.pdf`; o arquivo armazenado continua sendo `<ID_do_boletim>.pdf`. A rota recebe ID e telefone, nunca caminho de arquivo. Qualquer conta autenticada pode enviar qualquer boletim; não há destinatário implícito nem envio para o próprio usuário.

O PDF é enviado como documento com uma legenda padronizada: `Olá! 👋 Segue o boletim escolar do aluno *{nome}*. 📄 Para abrir o arquivo, consulte a senha com alguém da secretaria. 🔒`. A legenda usa o nome de exibição original (inclusive sufixos de nomes duplicados), enquanto o nome do anexo continua sanitizado. A senha do PDF nunca é inserida na legenda. O limite é de 1024 caracteres medidos em unidades UTF-16, como no JavaScript; quando o nome não cabe, a API retorna `422` sem truncá-lo e sem chamar o provedor. A interface do cliente permite omitir a legenda em outros usos.

Pareamento, estado, desvinculação e ping exigem o Superusuário. O código só é retornado na resposta do pareamento e os callbacks não o registram em logs. Testes automatizados usam doubles, sem conta real. O envio de documento recebe bytes e legenda através da abstração da integração; resposta positiva confirma aceitação, não entrega ou leitura. Falha/timeout não deve provocar repetição automática.
