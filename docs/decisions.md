# Decisões e pendências

## Acordado para a arquitetura inicial

- **Backend principal:** Django/Python, monólito modular.
- **Apps:** `accounts`, `academics`, `report_cards`, `deliveries`.
- **Persistência:** PostgreSQL para metadados; volume privado para PDFs.
- **PDF:** pypdf, duas páginas por aluno, sem OCR no MVP; matrícula ignorada.
- **Frontend:** Django templates, JavaScript vanilla e CSS vanilla; sem Vite/SPA/Expo.
- **Autenticação:** uma conta Administrador superusuária e contas locais de Professor sem privilégios Django, sessão deslizante de 30 minutos e troca obrigatória da senha no primeiro acesso para todos.
- **Autorização:** Professor limitado aos cursos atribuídos pelo Administrador; Administrador tem alcance global apenas sobre boletins disponibilizados e não arquivados.
- **Interfaces por papel:** uma página de login comum direciona cada papel à sua área. Professor usa uma página principal para o fluxo de envio, com modais para tarefas rápidas quando apropriado. Administrador usa uma área operacional própria, organizada em gerenciamento de Professores e gerenciamento de boletins; os fluxos podem ocupar páginas/etapas próprias quando necessário. O Administrador continua superusuário Django e mantém acesso ao Django Admin como ferramenta complementar; Professor não acessa `/admin/`.
- **Módulo `accounts`:** área operacional própria é o caminho cotidiano para cadastrar, editar, ativar/desativar Professores, atribuir cursos, redefinir senhas e gerenciar perfil/configuração institucional. Telefone remetente E.164 fica no perfil Admin e deve corresponder à sessão pareada.
- **WhatsApp:** Neonize em container separado; FastAPI/Pydantic como interface privada; pareamento por código; uma conta institucional remetente.
- **Deploy:** Docker Compose, Docker Desktop + WSL2 no host Windows; Nginx único ponto de entrada LAN; Django/Gunicorn, PostgreSQL e Neonize não expostos diretamente.
- **Processamento:** upload síncrono/serializado, sem Celery/Redis no MVP.
- **Segurança:** HTTPS com certificado confiável nos dispositivos; `.env` local; BitLocker recomendado se disponível; backups fora do MVP.
- **Testes:** pytest/pytest-django, PDFs sintéticos em CI, adaptador Neonize falso.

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

- [ADR-0001 — Monólito Django com adaptador WhatsApp isolado](adr/0001-django-monolith-with-isolated-whatsapp-adapter.md)
- [ADR-0002 — Processamento síncrono sem fila no MVP](adr/0002-synchronous-processing-without-queue-for-mvp.md)
- [ADR-0003 — PDFs em volume privado](adr/0003-pdfs-in-private-volume.md)
- [ADR-0004 — Área operacional própria para o Administrador](adr/0004-operational-admin-interface.md)

## Adiados deliberadamente

- Celery/Redis se desempenho, volume ou necessidade de recuperação de tarefas justificar.
- OCR para boletins escaneados.
- Destaque de notas; regras acadêmicas e célula-alvo ainda não fazem parte do MVP.
- Backup/restore, frequência, destino e retenção.
- Política definitiva de retenção de documentos escolares e histórico.
- SSO/LDAP/AD e integração com sistemas institucionais.
- Contratos finais de falha parcial, retry, idempotência, resultado incerto e confirmação de entrega/leitura WhatsApp.
- Limites numéricos de upload/timeouts, após medir documentos representativos.
- Contrato final de endpoints entre Django e Neonize e estratégia de autenticação interna.

## Risco/limite conhecido

Neonize é cliente não oficial. A separação por interface interna reduz acoplamento, mas não torna a conexão oficial nem elimina mudanças de protocolo, desconexão, necessidade de pareamento ou riscos de conta. O host depende de Internet para WhatsApp.
