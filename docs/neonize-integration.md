# Integração WhatsApp com Neonize

> **Arquitetura vigente:** o processo FastAPI privado continua sendo um adaptador próprio em torno da biblioteca Neonize. A API principal também é FastAPI; ela consulta/autorizada os dados e chama este adaptador. Neonize não fornece, por si só, um servidor HTTP de envio.

## Escolha

Usar **Neonize**, cliente Python não oficial de WhatsApp multi-device, em processo/container separado da API principal. Não usar `whatsapp-web.js`; ele é uma biblioteca Node.js diferente. Neonize permite pareamento por código telefônico, persistência de sessão e envio de documentos PDF segundo a documentação do projeto.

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
- resposta de sucesso somente após a operação Neonize concluir positivamente; isso não é confirmação de entrega ou leitura.

O contrato exato e autenticação entre processos serão definidos na implementação. A interface não fica publicada no host nem acessível por navegador.

## Envio de mídia

- FastAPI principal autentica/autoriza e resolve os bytes do PDF a partir de dados acadêmicos validados.
- O request interno inclui o PDF e, no máximo, dois destinos: telefone do Responsável e telefone de cópia do usuário solicitante (Professor ou Administrador).
- O nome da mídia WhatsApp é `<nome-aluno>.pdf`, sem UUID e sem matrícula.
- O número remetente é o E.164 do perfil da conta Administrador e deve ser igual ao da conta institucional Neonize pareada. O número de perfil do Professor recebe cópia quando ele solicita; envio iniciado pelo Administrador também envia cópia ao telefone do Administrador, inclusive para o contato “EU”. O responsável recebe o outro envio.
- Sessão única significa que o adaptador pode serializar operações de envio. Não há promessa de paralelismo mesmo com vários requests chegando simultaneamente.

## Segurança e limitações

- Somente a API principal pode chamar a interface do adaptador; segredo de serviço não aparece no frontend nem em logs.
- Limites de tamanho e validação do MIME/PDF na API principal e no adaptador.
- Nunca aceitar caminho de arquivo de um request; o backend principal resolve o arquivo usando os dados do formulário e uma regra controlada.
- Credenciais/session database tratados como capacidade de controlar a conta WhatsApp.
- Pode haver desconexão, re-pareamento, mudanças de versão, timeout ou resultado incerto. Não repetir automaticamente no MVP; o professor fará verificação manual. Textos e limites de timeout serão definidos na implementação.
- A ferramenta não garante leitura pelo destinatário; estado de aceitação/envio não deve ser apresentado como confirmação de leitura.
