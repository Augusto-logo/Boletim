Type: task
Status: resolved

# Legenda no envio por WhatsApp

## Objetivo

Enviar cada boletim com uma mensagem de acompanhamento padronizada, usando o nome de exibição do aluno e sem incluir a senha do PDF.

## Escopo

- Estender a interface `WhatsAppClient.send_document` para aceitar `caption`.
- Repassar a legenda ao `NeonizeClient`, que já suporta `caption` no `send_document`.
- Atualizar o fake de testes e todos os chamadores.
- Montar a legenda no `WhatsAppService` a partir do nome de exibição do boletim.
- Reutilizar `ReportCardPdf.display_name` já devolvido por `get_report_card_pdf`, sem duplicar a busca e sem usar o nome sanitizado do anexo como nome da legenda.
- Texto exato: `Olá! 👋 Segue o boletim escolar do aluno *{nome}*. 📄 Para abrir o arquivo, consulte a senha com alguém da secretaria. 🔒`.
- Validar o limite de 1024 caracteres; se exceder, falhar com mensagem clara, sem truncar o nome.
- Garantir que a senha não seja incluída na legenda.
- Atualizar a documentação da integração Neonize e o fluxo de envio.
- Registrar a tentativa de envio na auditoria quando o ticket 07 estiver integrado.

## Critérios de aceite

- [x] O cliente Neonize recebe e envia a legenda.
- [x] A legenda contém o nome de exibição correto.
- [x] A legenda não contém a senha em nenhum caso.
- [x] O envio sem legenda continua funcionando quando o parâmetro não é informado.
- [x] O limite de 1024 caracteres é validado.
- [x] Os testes existentes de envio continuam passando.
- [x] A documentação descreve a legenda e a ausência da senha.

## Testes

- Fake captura `(phone, pdf_bytes, filename, caption)` e verifica o texto exato.
- Nome com acentos e espaços é preservado.
- Nome duplicado com sufixo “(1)” aparece corretamente na legenda.
- Nome no limite e acima do limite de 1024 caracteres.
- Verificação de que a senha `SJE...` não aparece na legenda.
- Teste de API `POST /whatsapp/send-pdf` com fake.

## Notas

- O nome do anexo continua sendo o nome de exibição sanitizado com `.pdf`.
- A legenda é do documento, não uma mensagem separada; não enviar duas mensagens.
- O usuário pode enviar para qualquer número informado; a legenda não depende do telefone.

## Answer

- Implementada a legenda padrão no `WhatsAppService` e repassada ao `NeonizeClient` como caption do documento, não como mensagem separada.
- O texto usa `display_name` original, preservando acentos e sufixos de duplicidade; o nome do anexo continua sanitizado. A senha do PDF não é incluída.
- Legendas acima de 1024 caracteres retornam `422` com mensagem clara, sem truncar o nome e sem chamar o cliente WhatsApp.
- O protocolo mantém `caption=None` como padrão para usos sem legenda.
- Documentação atualizada em `docs/neonize-integration.md`, `docs/flows-and-data.md` e `docs/modules/report-cards.md`.
- `make check` passou: Ruff, Mypy e `83 passed, 4 skipped`.
