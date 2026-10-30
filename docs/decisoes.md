# Decisões propostas e pontos em aberto

Este documento separa o que já foi informado pelo usuário, o que está recomendado e o que ainda precisa ser decidido. As recomendações não significam que a implementação atual do repositório já tenha esses recursos.

## Decisões orientadoras recebidas

- Sistema usado apenas na rede privada da escola, com página web para computador e celular.
- Administrador cadastra professores e boletins.
- Professor inicia o envio usando dados do aluno e o telefone do responsável.
- Cada operação deve enviar o PDF tanto ao responsável quanto ao número WhatsApp fixo do professor.
- O professor usa credenciais locais na primeira versão.
- A preferência inicial de integração é WhatsApp Web, sem excluir comparar alternativas.
- Host inicial ainda não definido.

## Recomendações

| Tema | Recomendação | Impacto/justificativa |
|---|---|---|
| Backend | Django em Python | Reúne autenticação, permissões, sessões, formulários e admin num único projeto. Reduz o número de sistemas a manter. |
| FastAPI | Não usar como padrão desta primeira versão | Excelente para API-first, mas será necessário implementar ou integrar autenticação e painel administrativo. Reavaliar se clientes separados ou API externa se tornarem prioridade. |
| Interface | Web responsiva servida no mesmo host/origem | Acessível no navegador mobile pela LAN, sem distribuição de app e sem API pública/CORS desnecessária. |
| App Expo | Adiar | Formulário único não justifica o custo de builds e distribuição, salvo requisito de recursos nativos/offline. |
| Banco | PostgreSQL | Guarda metadados, usuários, estados e auditoria; permite o banco ser o registro consistente das operações. |
| PDFs | Filesystem privado persistente | Adequado para um único host e evita inflar/acoplar o banco. Exige backup conjunto, proteção de volume e acesso autenticado. |
| Processamento | Validar e transformar antes de publicar o arquivo | Impede boletim parcialmente processado de aparecer como disponível. Versão original só deve ser mantida se houver necessidade e política definida. |
| WhatsApp | Adaptador Node.js isolado usando `whatsapp-web.js`, apenas para piloto/teste | Compatível com preferência, mas não oficial; sessão local, dependência de Internet, fragilidade e risco de bloqueio. Não tratar como entrega garantida. |
| Deploy | Docker Compose num host; Make como conveniência | Reprodutibilidade e serviços locais. Make não substitui instalação segura, permissões, backup, monitoramento ou suporte aos sistemas operacionais. |
| Fila de tarefas | Não adicionar Celery/Redis antes de medir, mas criar estado durável para cada envio | Worker/Redis aumentam serviços. Se processamento ou envio bloquear requisições, ou forem necessários retries confiáveis, adicionar worker e broker explicitamente. |

## WhatsApp Web versus Cloud API

### WhatsApp Web (`whatsapp-web.js`)

- **Vantagens:** familiar para prototipagem; reaproveita um número pareado por QR code; envio de arquivo pode ser controlado pelo servidor.
- **Custos e riscos:** projeto de terceiros e não oficial; usa internals do WhatsApp Web; sessão precisa persistir; navegador/WhatsApp podem exigir novo pareamento ou mudar comportamento; a própria biblioteca não garante evitar bloqueio de conta. Uma indisponibilidade da integração interrompe a entrega.
- **Separação recomendada:** conta institucional controlada pela escola, não a conta pessoal do professor. O envio duplo significa que a conta institucional manda o mesmo boletim ao responsável e ao número fixo do professor.
- **Limite de rede:** interface fica na LAN, mas o host precisa de acesso externo ao WhatsApp. Portanto, o sistema não é totalmente offline nem estritamente isolado da Internet.

### WhatsApp Business Platform / Cloud API

- **Vantagens:** integração oficial, interface documentada e melhor base para um serviço de entrega mantido.
- **Custos e riscos:** exige configuração de ativos/conta de negócio, tokens, webhooks e conectividade externa. Aplicam-se termos, regras de mensagens e obrigações da plataforma; há processamento pela Meta e possíveis custos/limites que devem ser verificados no momento da implantação.

### Recomendação prática

Não investir muito no acoplamento ao WhatsApp Web antes de confirmar que a escola aceita esse risco. Construir uma pequena interface interna de entrega (por exemplo, `send(document_id, recipients)` e `health()`), com o adaptador isolado, permite trocar a implementação. Para uso crítico ou institucional, fazer prova de conceito e avaliação formal da Cloud API antes de decidir.

## PDF e marcações

A escolha da biblioteca depende de como os boletins são produzidos. Antes da implementação, obter amostras anonimizadas de cada formato e confirmar:

1. O PDF tem texto selecionável ou é digitalização?
2. Onde aparecem aluno, turma, curso, período e notas?
3. O que significa “nota a partir de certos parâmetros”: limite inferior, faixa, disciplina específica ou outra regra?
4. A marcação deve ser um retângulo/comentário vermelho por cima do texto, ou uma alteração do conteúdo visual?
5. Como tratar boletins com nota ausente, recuperação, conceito ou mudança no layout?

O processamento precisa reconhecer o formato e falhar de modo seguro se não reconhecer. Não enviar um arquivo alterado com aluno errado ou marcação incerta. OCR deve ser uma decisão consciente, pois acrescenta custo e risco de erro.

## Segurança e privacidade

- O fato de o site estar na LAN não autentica os usuários e não impede acesso por dispositivo comprometido na rede.
- Criptografia de disco protege contra exposição de mídia desligada, não contra acesso a um host aberto. Backups devem ser protegidos e a restauração testada.
- PDF com senha não substitui controle de autorização, armazenamento privado e chaves bem geridas.
- Definir prazo de retenção, acesso a boletins, política de consentimento/aviso ao responsável, auditoria e procedimento de exclusão antes do uso real.
- Não assumir que a rede interna pode acessar WhatsApp sem regras de firewall, proxy ou DNS adicionais.

## Decisões ainda necessárias antes de produção

1. **Host e sistema operacional:** servidor Linux dedicado, VM ou PC do administrador? Deve ficar ligado 24/7? Há Windows a suportar?
2. **Conta WhatsApp:** número institucional separado? Quem será responsável pelo aparelho/SIM e pelo pareamento? A escola aceita o risco de ferramenta não oficial?
3. **Critério das marcações:** quais notas devem ser destacadas e em que posição/formatos?
4. **PDFs:** quantos por ano, tamanho/páginas máximos, modelos diferentes e presença de documentos digitalizados?
5. **Política de dados:** por quanto tempo manter PDF, dados escolares, número do responsável e histórico de envio? Quem autoriza a operação e a comunicação ao responsável?
6. **Identidade da escola:** existe LDAP, Active Directory, SSO ou diretório institucional documentado para integração futura?
7. **Operação:** quem fará backups, atualizações, restauração, troca de senha e re-pareamento do WhatsApp?
8. **Entrega:** precisa de confirmação de leitura/entrega ou basta registrar que a plataforma aceitou o envio? Como agir se apenas um dos dois números receber?

## Referências primárias

- [Django autenticação](https://docs.djangoproject.com/en/6.0/topics/auth/default/) e [Django admin](https://docs.djangoproject.com/en/6.0/ref/contrib/admin/)
- [FastAPI recursos](https://fastapi.tiangolo.com/features/) e [segurança](https://fastapi.tiangolo.com/tutorial/security/)
- [`whatsapp-web.js` projeto](https://github.com/wwebjs/whatsapp-web.js) e [autenticação](https://wwebjs.dev/guide/creating-your-bot/authentication.html)
- [WhatsApp Cloud API](https://developers.facebook.com/docs/whatsapp/cloud-api/), [configuração inicial](https://developers.facebook.com/documentation/business-messaging/whatsapp/get-started) e [termos da Business Platform](https://www.whatsapp.com/legal/WhatsApp-Terms-for-WhatsApp-Business-Platform)
- [Django storage](https://docs.djangoproject.com/en/6.0/topics/files/), [PostgreSQL criptografia](https://www.postgresql.org/docs/current/encryption-options.html)
- [Docker Compose em produção](https://docs.docker.com/compose/how-tos/production/) e [Expo Web](https://docs.expo.dev/workflow/web/)
