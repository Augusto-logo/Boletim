# Segurança e operação

> O desenho de rotas mudou: React/Vite consome a API FastAPI; Django Auth/ORM permanecem no núcleo e Django Admin é exceção administrativa. As políticas de identidade e autorização abaixo são requisitos, mas as referências a views/formulários Django pertencem ao plano inicial.

O sistema processa documentos escolares, nomes e telefones. Restrição à LAN é apenas uma camada e não substitui autenticação, autorização, TLS e proteção do host.

## Identidade, sessão e autorização

- Contas locais; sem cadastro público.
- Django Authentication para credenciais, hash de senha, sessão e permissões; FastAPI aplica autenticação/autorização no servidor em cada operação. A integração de sessão e CSRF será detalhada na implementação.
- Há uma única conta Administrador superusuária, criada por bootstrap condicional; primeiro login exige troca de senha.
- Administrador cadastra Professores pela área operacional própria com senha temporária; primeiro login também exige troca. Professor não altera a própria senha depois; Administrador redefine pela área operacional. O Administrador continua superusuário e pode usar o Django Admin como ferramenta complementar.
- Professor é usuário comum sem flags/permissões Django administrativas e não acessa `/core/admin/` ou páginas técnicas.
- Sessão expira após 30 minutos de inatividade, em política deslizante.
- Papéis do MVP: administrador e professor.
- Administrador administra contas, atribuições de cursos, lotes e WhatsApp. Pode enviar boletins disponibilizados e não arquivados de qualquer curso/turma.
- Professor só consulta/envia boletins disponibilizados e não arquivados dos cursos associados; autorização é sempre validada no backend, não apenas filtrada na interface.
- Professores sem curso atribuído podem entrar, mas não consultar nem enviar boletins.
- Telefone do Professor é alterado pelo Administrador; fica normalizado em E.164 e recebe cópia dos envios iniciados por Professor.
- Telefone remetente institucional E.164 fica no perfil da única conta Administrador. A sessão Neonize precisa corresponder ao telefone; mudança exige novo pareamento e bloqueia envios até lá.
- Envio iniciado pelo Administrador inclui cópia para seu próprio contato WhatsApp. Auditoria de envios não pertence a `accounts` e está fora do MVP.

## HTTPS e certificado

Autenticação responde “quem é o usuário”; HTTPS protege credenciais e documentos em trânsito e permite ao navegador verificar a identidade do servidor. Nginx termina TLS e redireciona HTTP para HTTPS. As opções `SESSION_COOKIE_SECURE` e `CSRF_COOKIE_SECURE` ficam habilitadas na implantação.

Para acesso sem alerta de certificado, a escola deve fornecer um nome interno e certificado cuja autoridade seja confiável pelos dispositivos dos professores, normalmente através da TI instalando a CA institucional. Certificado autoassinado sem distribuição de confiança não é uma solução adequada de produção. Configuração/distribuição de certificados pertence à operação da instituição, não ao escopo do Django.

## Documentos e armazenamento

- Volume privado, fora de `static` e fora de qualquer alias público do Nginx.
- Django autoriza cada prévia, download e uso pelo envio.
- A integração Neonize recebe bytes autorizados pelo service de envio; o client não decide caminhos no volume de boletins.
- UUID nos arquivos para evitar colisão; nome do aluno no armazenamento e nome amigável da mídia enviada, sem matrícula.
- Upload validado pelo conteúdo, com limite de tamanho/páginas configurável, paridade de páginas e extração esperada.
- Temporários privados removidos após conclusão/falha; nenhuma publicação parcial aos professores.
- PDF escaneado sem camada de texto é recusado no MVP; OCR poderá ser avaliado futuramente.

## Segredos e sessão Neonize

- `.env` local não versionado, permissões restritas e excluído de imagens.
- Não logar senha, segredo entre containers, código de pareamento, conteúdo de PDF ou telefone completo em log técnico.
- Sessão persistente Neonize é uma credencial: volume separado com acesso somente ao serviço backend e administradores autorizados.
- O painel mostra estado de pareamento/conexão; número conectado pode ser revelado por ação explícita. Teste de conexão envia mensagem ao próprio número apenas após confirmação.
- Operações Neonize ficam atrás das rotas administrativas protegidas por sessão, autorização e CSRF.
- Primeiro incremento tem endpoints Swagger protegidos por sessão de Administrador/CSRF para status, pareamento por código, ping ao telefone do perfil com confirmação explícita e reset confirmado; não implementa ainda envio PDF.

## Rede

- Só Nginx publica porta no host.
- Firewall Windows limita acesso ao host/sub-rede da LAN institucional; sem port forwarding para Internet.
- PostgreSQL não publica porta em redes externas; Neonize não tem serviço ou porta HTTP própria.
- O host tem saída de Internet necessária ao Neonize/WhatsApp; o sistema web continua acessível somente pela LAN.
- Compose usa redes internas e healthchecks para distinguir container iniciado de serviço pronto.

## Host inicial e criptografia em repouso

- Host inicial: Windows com Docker Desktop e integração WSL2; containers Linux.
- Recomendar BitLocker no host se disponível e permitido pela instituição. Isso protege mídia desligada, não um host desbloqueado ou processo comprometido.
- Não haverá criptografia de PDF por aplicação no MVP; adicionar gestão de chaves criaria complexidade de rotação e recuperação.
- Backups automatizados/manuais e política de retenção de cópias estão fora do MVP e precisam de planejamento posterior.

## Limites e operação

- Valores máximos de upload, páginas e timeout serão configuráveis e definidos após medir um lote representativo.
- Cadastro/importação permanece síncrono. A rota de envio aguarda resposta positiva do Neonize antes de responder; não há Celery/Redis, tabela de status ou retry automático no MVP.
- A integração Neonize mantém uma sessão única; operações são serializadas por lock e aguardam resposta, sem fila ou promessa de paralelismo.
- Servidor ASGI com um único processo/worker e uma réplica backend para garantir propriedade exclusiva do client Neonize.
- Comandos de implantação devem fornecer status de Nginx, Django, banco e conexão Neonize sem revelar segredos.
- Operações destrutivas de exclusão permanente mostram escopo/contagem e pedem confirmação explícita.

## Fora do MVP

- Backups e política automatizada de retenção.
- OCR, PDF escaneado e destaque automático de notas.
- Celery/Redis ou outra fila de tarefas.
- Login institucional/LDAP/AD/SSO.
- Aplicativo mobile nativo/PWA.
- Política definitiva de retenção escolar e eventuais requisitos legais, que devem ser definidos pela instituição antes do uso real.
