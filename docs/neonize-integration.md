# Integração WhatsApp com Neonize

> **Arquitetura vigente:** Neonize é inicializado como integração da aplicação FastAPI. Services do módulo WhatsApp acessam o client único diretamente; não existe serviço HTTP interno entre FastAPI e Neonize. Neonize é uma biblioteca, não um servidor HTTP.

## Escolha

Usar **Neonize**, cliente Python não oficial de WhatsApp multi-device, integrado ao mesmo processo backend ASGI. Não usar `whatsapp-web.js`; ele é uma biblioteca Node.js diferente. Neonize permite pareamento por código telefônico, persistência de sessão e envio de documentos PDF segundo a documentação do projeto.

Neonize não é a WhatsApp Business Platform oficial. É uma dependência sensível a mudanças do protocolo e dos termos/plataforma; a conta e compatibilidade precisam ser monitoradas. A decisão institucional de autorizar a integração já foi declarada pelo usuário.

Fontes do projeto: [repositório Neonize](https://github.com/krypton-byte/neonize), [autenticação](https://github.com/krypton-byte/neonize/blob/master/docs/getting-started/authentication.md), [sessões/armazenamento](https://github.com/krypton-byte/neonize/blob/master/docs/core-concepts/sessions-and-storage.md), [envio de mensagens](https://github.com/krypton-byte/neonize/blob/master/docs/guides/sending-messages.md), [mídia](https://github.com/krypton-byte/neonize/blob/master/docs/guides/media-handling.md).

## Container e dependências

- Um serviço backend Python compõe FastAPI, Django e Neonize.
- O processo mantém uma instância Neonize por sessão institucional.
- Executar apenas um processo/worker ASGI e uma réplica backend para manter um dono exclusivo da sessão.
- Volume persistente privado para SQLite/estado de sessão, montado somente no serviço backend.
- Health endpoint relata estados `não configurado`, `aguardando pareamento`, `conectado`, `desconectado/erro`, sem expor segredo.
- O volume de sessão é montado somente no serviço backend; o banco de sessão é separado do armazenamento geral de PDFs.

## Pareamento e administração

1. Administrador autenticado configura no perfil da única conta Administrador o número remetente institucional em E.164.
2. A UI pede à API backend um código de pareamento.
3. Código é exibido somente a administrador e digitado no fluxo WhatsApp de aparelhos conectados, “conectar com número de telefone”. Não é SMS nem mensagem enviada ao número.
4. Após vincular, a UI mostra estado conectado e permite revelar o número cadastrado por ação explícita.
5. O número da sessão conectada deve corresponder ao perfil do Administrador; se o telefone for alterado, envios ficam bloqueados até novo pareamento. Teste de conexão envia mensagem de teste para o próprio número somente após confirmação do administrador.

## Implementação backend: pareamento e teste de conexão

O primeiro incremento operacional inclui apenas o pareamento, consulta de estado e mensagem de teste. O envio dos boletins PDF permanece fora deste incremento.

- FastAPI expõe endpoints sob `/api/v1/admin/whatsapp` para status, código de pareamento, mensagem de teste e reset; somente Administrador autenticado pode chamá-los. As mutações preservam a proteção CSRF e podem ser exercitadas via Swagger em `/api/docs`.
- O perfil do Administrador é a única fonte do número. O endpoint não aceita telefone arbitrário do Swagger. Sem telefone configurado não há pareamento nem ping.
- A integração usa `PairPhone` e suprime callback/saída de QR. O código de pareamento é devolvido somente ao Administrador com validade de cinco minutos; solicitações repetidas para o mesmo número reutilizam o código dentro desse prazo. Trocar o número enquanto há código pendente exige reset; o código é descartado ao parear, expirar ou resetar.
- `GET /status` informa estado sem revelar telefone conectado. O Administrador pode ver se a sessão corresponde ao perfil; o ping só é permitido com sessão conectada e número correspondente.
- O ping exige `{ "confirm": true }` e envia o texto fixo “Teste de conexão do sistema Boletim.” ao número institucional. HTTP 200 significa aceitação pela operação Neonize, nunca confirmação de entrega/leitura.
- `/reset` exige `{ "confirm": true }`, desconecta/desvincula quando possível e remove somente a base de sessão Neonize para novo pareamento. Teste/reset não geram auditoria; auditoria de envio pertence ao módulo de envios.
- A sessão SQLite é montada no volume exclusivo `neonize_session`; ao reiniciar, o backend tenta reconectar se houver sessão persistida.
- Operações síncronas do client são executadas fora do event loop e serializadas por lock; requisições aguardam sua vez e resultado, sem fila separada.
- O código de pareamento pendente pode se perder durante uma reinicialização; uma sessão pareada já persistida permanece e a conexão é restabelecida no startup.
- Testes usam runtime Neonize falso e não conectam a uma conta real. O pareamento e a mensagem reais são uma verificação manual pelo Swagger.

## Envio de mídia

- O service de envios autentica/autoriza e resolve os bytes do PDF a partir de dados acadêmicos validados.
- A chamada à integração inclui o PDF e, no máximo, dois destinos: telefone do Responsável e telefone de cópia do usuário solicitante (Professor ou Administrador).
- O nome da mídia WhatsApp é `<nome-aluno>.pdf`, sem UUID e sem matrícula.
- O número remetente é o E.164 do perfil da conta Administrador e deve ser igual ao da conta institucional Neonize pareada. O número de perfil do Professor recebe cópia quando ele solicita; envio iniciado pelo Administrador também envia cópia ao telefone do Administrador, inclusive para o contato “EU”. O responsável recebe o outro envio.
- Sessão única: lock serializa operações; cada request concorrente aguarda a sua vez e o resultado, sem fila separada.

## Segurança e limitações

- As rotas administrativas usam sessão, autorização e CSRF; os services validam alvos de envio e limites de tamanho/MIME/PDF.
- Nunca aceitar caminho de arquivo de um request; o backend principal resolve o arquivo usando os dados do formulário e uma regra controlada.
- Credenciais/session database tratados como capacidade de controlar a conta WhatsApp.
- Pode haver desconexão, re-pareamento, mudanças de versão, timeout ou resultado incerto. Não repetir automaticamente no MVP; o professor fará verificação manual. Textos e limites de timeout serão definidos na implementação.
- A ferramenta não garante leitura pelo destinatário; estado de aceitação/envio não deve ser apresentado como confirmação de leitura.
