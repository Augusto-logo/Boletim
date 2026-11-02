# Decisões e pendências

> Este resumo agora registra o design de referência novo. As decisões da arquitetura inicial permanecem nos ADRs como histórico; quando conflitarem, prevalecem `architecture.md` e os requisitos deste documento.

## Acordado para o design atual

- **Frontend:** React, TypeScript, Vite, Axios/interceptors, Tailwind CSS, ESLint, Prettier e pnpm.
- **Testes frontend:** Vitest + React Testing Library.
- **API principal:** FastAPI/Pydantic, organizada em `src/api/v1/<módulo>` com endpoints, services, schemas e arquivos da API.
- **Django:** código sob `src/core`; ORM, migrations, autenticação/autorização e Django Admin. Sem templates ou views de produto; Admin permanece exceção administrativa.
- **Persistência:** PostgreSQL para metadados; volume privado para PDFs.
- **PDF:** pypdf, duas páginas por aluno, sem OCR no MVP; matrícula ignorada.
- **Autenticação:** identidade local do Django Auth, sem Keycloak ou identidade paralela. Frontend usa cookie de sessão Django `HttpOnly`; FastAPI valida identidade e permissões no servidor. Detalhes da integração concreta e CSRF serão decididos na implementação.
- **Autorização:** Professor limitado aos cursos atribuídos pelo Administrador; Administrador tem alcance global apenas sobre boletins disponibilizados e não arquivados.
- **Interfaces por papel:** uma página de login comum direciona cada papel à sua área. Professor usa uma página principal para o fluxo de envio, com modais para tarefas rápidas quando apropriado. Administrador usa uma área operacional própria, organizada em gerenciamento de Professores e gerenciamento de boletins; os fluxos podem ocupar páginas/etapas próprias quando necessário. O Administrador continua superusuário Django e mantém acesso ao Django Admin em `/core/admin/` como ferramenta complementar; Professor não acessa essa interface.
- **Módulo `accounts`:** área operacional própria é o caminho cotidiano para cadastrar, editar, ativar/desativar Professores, atribuir cursos, redefinir senhas e gerenciar perfil/configuração institucional. Telefone remetente E.164 fica no perfil Admin e deve corresponder à sessão pareada.
- **WhatsApp:** Neonize integrado diretamente ao backend ASGI, uma sessão institucional e um client iniciado no lifespan; services usam a integração sem HTTP interno.
- **Backend:** um serviço, um processo e um worker ASGI compõem FastAPI e Django Admin; PostgreSQL permanece serviço separado.
- **Desenvolvimento:** Nginx como entrada LAN por `http://<IP-do-host>:<porta>/`, encaminhando ao Vite e FastAPI. Não definir produção nesta etapa.
- **Envio:** sem Celery/Redis, fila durável, tabela de status ou retry automático no MVP. FastAPI aguarda confirmação Neonize antes de `200`; sucesso não prova entrega/leitura. Um lock serializa chamadas à sessão única.
- **Arquivos:** backend resolve caminho privado a partir dos dados autorizados; não aceitar caminho de filesystem do cliente. Validação/normalização final será especificada durante implementação.
- **Testes:** manter testes backend Django/Python e adotar Vitest + React Testing Library no frontend; runtime Neonize falso em testes.
- **Primeiro incremento Neonize:** backend-only para status, pareamento por código e ping no perfil do Administrador via Swagger; sem envio PDF nesta etapa. Sessão persistida em volume privado do backend.

## Regras arquiteturais do lote

- Curso, turma e ano/período são extraídos do PDF, não digitados pelo administrador.
- Primeira e última duplas são usadas para comparar metadados acadêmicos. A primeira dupla fornece a referência do lote.
- Divergência entre extremidades notifica o administrador e impede qualquer persistência do lote e dos PDFs individuais.
- Nome de cada aluno é extraído ao separar o respectivo par de páginas. Falha de extração ou erro estrutural impede lote parcial.
- Lote válido é persistido pendente de conferência; professores não o veem até confirmação administrativa.
- Conferência mostra curso/turma/período, contagens, lista, avisos e amostras (três primeiros e três últimos), com abertura autenticada de outras prévias.
- Excluir lote pendente é exclusão física/lógica definitiva, sem soft delete.
- Lotes confirmados podem ser arquivados/restaurados; hard delete é separado e pede confirmação do escopo.
- Uma versão nova não substitui a vigente antes de conferência; ao confirmar, versão anterior é arquivada.
- Caminho de armazenamento usa curso/ano/período/turma e `<UUID>.<nome>.pdf`; WhatsApp recebe nome legível sem UUID. Matrícula não é usada.

## ADRs

- [ADR-0001 — Monólito Django com adaptador WhatsApp isolado](adr/0001-django-monolith-with-isolated-whatsapp-adapter.md) — histórico, substituído quanto à API e frontend.
- [ADR-0002 — Processamento síncrono sem fila no MVP](adr/0002-synchronous-processing-without-queue-for-mvp.md) — histórico; envio atual aguarda confirmação da operação Neonize.
- [ADR-0003 — PDFs em volume privado](adr/0003-pdfs-in-private-volume.md) — princípio preservado; detalhes de caminho a definir.
- [ADR-0004 — Área operacional própria para o Administrador](adr/0004-operational-admin-interface.md) — histórico de interface; a aplicação passa a ter frontend React e API FastAPI.

## Adiados deliberadamente

- Celery/Redis se futuramente for necessário desacoplar respostas HTTP ou preservar tarefas através de reinícios.
- OCR para boletins escaneados.
- Destaque de notas; regras acadêmicas e célula-alvo ainda não fazem parte do MVP.
- Backup/restore, frequência, destino e retenção.
- Política definitiva de retenção de documentos escolares e histórico.
- SSO/LDAP/AD e integração com sistemas institucionais.
- Contratos numéricos de timeout, tratamento de confirmação perdida e mensagens para falha/resultado incerto; retry automático fica fora do MVP.
- Limites numéricos de upload/timeouts, após medir documentos representativos.
- Contrato final de envio de documentos via integração Neonize incorporada.
- Validação e normalização do caminho construído de arquivo, colisão/homonímia e nomes físicos.
- Portas e configuração exatas do ambiente LAN de desenvolvimento.
- Arquitetura e requisitos de produção.

## Risco/limite conhecido

Neonize é cliente não oficial. A separação por interface interna reduz acoplamento, mas não torna a conexão oficial nem elimina mudanças de protocolo, desconexão, necessidade de pareamento ou riscos de conta. O host depende de Internet para WhatsApp.
