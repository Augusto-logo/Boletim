# Integração WhatsApp com Neonize

## Escolha

Usar **Neonize**, cliente Python não oficial de WhatsApp multi-device, em processo/container separado do Django. Não usar `whatsapp-web.js`; ele é uma biblioteca Node.js diferente. Neonize permite pareamento por código telefônico, persistência de sessão e envio de documentos PDF segundo a documentação do projeto.

Neonize não é a WhatsApp Business Platform oficial. É uma dependência sensível a mudanças do protocolo e dos termos/plataforma; a conta e compatibilidade precisam ser monitoradas. A decisão institucional de autorizar a integração já foi declarada pelo usuário.

Fontes do projeto: [repositório Neonize](https://github.com/krypton-byte/neonize), [autenticação](https://github.com/krypton-byte/neonize/blob/master/docs/getting-started/authentication.md), [sessões/armazenamento](https://github.com/krypton-byte/neonize/blob/master/docs/core-concepts/sessions-and-storage.md), [envio de mensagens](https://github.com/krypton-byte/neonize/blob/master/docs/guides/sending-messages.md), [mídia](https://github.com/krypton-byte/neonize/blob/master/docs/guides/media-handling.md).

## Container e dependências

- Container Python independente chamado, por exemplo, `whatsapp`.
- Processo FastAPI apresenta apenas interface de rede privada Compose.
- Processo mantém uma instância Neonize por sessão institucional; não iniciar múltiplas cópias usando o mesmo banco de sessão.
- Volume persistente privado para SQLite/estado de sessão, montado somente nesse container.
- Health endpoint relata estados `não configurado`, `aguardando pareamento`, `conectado`, `desconectado/erro`, sem expor segredo.
- Django não monta o volume de sessão e o adaptador não monta o volume geral de PDFs.

## Pareamento e administração

1. Administrador autenticado configura no perfil da única conta Administrador o número remetente institucional em E.164.
2. A UI pede ao adaptador um código de pareamento.
3. Código é exibido somente a administrador e digitado no fluxo WhatsApp de aparelhos conectados, “conectar com número de telefone”. Não é SMS nem mensagem enviada ao número.
4. Após vincular, a UI mostra estado conectado e permite revelar o número cadastrado por ação explícita.
5. O número da sessão conectada deve corresponder ao perfil do Administrador; se o telefone for alterado, envios ficam bloqueados até novo pareamento. Teste de conexão envia mensagem de teste para o próprio número somente após confirmação do administrador.

## Interface privada FastAPI

Pydantic define request/response models. Endpoints conceituais:

- `GET /health`: estado do processo e conexão, sem credenciais.
- operação protegida para solicitar/exibir código de pareamento.
- operação protegida para enviar um documento: bytes PDF, nome de arquivo amigável e lista de destinatários já normalizados/autorizados.
- resposta com resultado independente por destinatário.

O contrato exato e autenticação entre processos serão definidos na implementação. A interface não fica publicada no host nem acessível por navegador.

## Envio de mídia

- Django confirma autorização e busca os bytes do PDF pelo ID interno.
- O request interno inclui o PDF e, no máximo, dois destinos: telefone do Responsável e telefone de cópia do usuário solicitante (Professor ou Administrador).
- O nome da mídia WhatsApp é `<nome-aluno>.pdf`, sem UUID e sem matrícula.
- O número remetente é o E.164 do perfil da conta Administrador e deve ser igual ao da conta institucional Neonize pareada. O número de perfil do Professor recebe cópia quando ele solicita; envio iniciado pelo Administrador também envia cópia ao telefone do Administrador, inclusive para o contato “EU”. O responsável recebe o outro envio.
- Sessão única significa serializar operações de envio no adaptador.

## Segurança e limitações

- Somente Django pode chamar a API; segredo de serviço não aparece no frontend nem em logs.
- Limites de tamanho e validação do MIME/PDF no Django e adaptador.
- Nunca aceitar caminho de arquivo de um request.
- Credenciais/session database tratados como capacidade de controlar a conta WhatsApp.
- Pode haver desconexão, re-pareamento, mudanças de versão ou bloqueio; textos de disponibilidade e retry serão especificados mais tarde.
- A ferramenta não garante leitura pelo destinatário; estado de aceitação/envio não deve ser apresentado como confirmação de leitura.
