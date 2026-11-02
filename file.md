Os diretórios de módulos ainda futuros — como boletins e envios — seguiriam o mesmo padrão, criando apenas os arquivos necessários.
O papel dos arquivos
- entrypoints/asgi.py: ponto de entrada do servidor; configura o ambiente Django, inicializa o Django antes de importar módulos que usam ORM e monta a aplicação combinada. Sem rotas de produto.
- api/v1/app.py: expõe a aplicação pronta; sem definições de rotas, middleware ou lógica de inicialização espalhadas nele.
- api/v1/application.py: compõe FastAPI, registra middlewares, rotas e ciclo de vida.
- api/v1/routes.py: registra os routers dos módulos da API.
- middleware/: contém somente middlewares. Separar sessão Django de CSRF permite testar e entender cada responsabilidade isoladamente.
- system/: endpoints e schemas transversais, como documentação Swagger, health e CSRF; seus serviços cuidam das operações correspondentes.
- <modulo>/endpoints.py: somente declaração de endpoints, dependências e conexão com o service apropriado.
- <modulo>/schemas.py: modelos Pydantic, validações, sanitizações e verificadores de entrada/saída.
- <modulo>/services.py: lógica de aplicação do módulo, incluindo chamadas aos modelos Django ou a integrações.
- <modulo>/config.py: constantes, enums e mensagens específicas do módulo, quando necessárias. Configuração global continua em core/config/settings.py.
- integrations/neonize/: detalhes específicos da biblioteca e do client. O módulo WhatsApp não deve conhecer o ciclo de vida interno do Neonize; seu service chama essa integração.
- core/accounts/: modelos, migrations e administração Django permanecem nessa camada. As operações de negócio de contas que forem chamadas pela API podem ser extraídas para services.py; schemas Pydantic continuam na camada API.
Assim, por exemplo, os endpoints de WhatsApp deixam de falar com um client HTTP privado. whatsapp/endpoints.py valida o request e chama whatsapp/services.py; o service verifica o perfil do Administrador e usa a integração Neonize. O pareamento, status, teste e reset permanecem; teste e reset não geram auditoria. Auditoria para envio de boletins pertence ao futuro módulo de envios.
Inicialização combinada
A ideia é servir FastAPI e Django pelo mesmo servidor ASGI: FastAPI responde às rotas /api/... e o Django ASGI atende o Django Admin sob /core/.... O ponto de entrada organiza a ordem de inicialização; a montagem das aplicações fica na composição, não dentro dos arquivos de endpoints.
O ciclo de vida da aplicação inicia um único client Neonize e o encerra no shutdown. Para garantir que não surjam clients duplicados, a configuração também não poderá iniciar múltiplos workers da aplicação.
Documentação e impacto
Registraria a estrutura duradoura em docs/backend-structure.md e deixaria uma instrução breve em AGENTS.md apontando para esse guia. A reorganização também exige atualizar compose.yaml, as dependências do backend, o roteamento Nginx, testes e documentação de arquitetura.
Há uma decisão antiga em docs/architecture.md e docs/neonize-integration.md que especifica o adaptador Neonize isolado. A nova proposta a substitui; não devemos deixar a documentação antiga descrevendo uma topologia que já não existe.