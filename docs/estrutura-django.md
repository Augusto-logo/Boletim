# Estrutura Django

## Organização do projeto

Uma aplicação Django modular (monólito), com um único projeto e apps Django por área. Não dividir a aplicação escolar em microserviços no MVP.

```text
src/
  config/                 # settings por ambiente, urls, ASGI/WSGI
  apps/
    accounts/             # usuário, professor, cursos atribuídos, sessões
    academics/            # cursos, turmas, alunos e períodos
    report_cards/          # lotes, PDFs, extração, revisão, versões, arquivo
    deliveries/            # solicitações e resultados de destinatários
  templates/
    base.html
    accounts/
    report_cards/
    deliveries/
  static/
    css/
    js/
  manage.py
```

O caminho final pode ser ajustado ao padrão Django escolhido durante a implementação, mantendo a separação de responsabilidades acima.

## Apps e interfaces internas

### `accounts`

- Usa o modelo de usuário configurado para autenticação local.
- Perfis: administrador e professor.
- Armazena nome de usuário, ativo/inativo, obrigação de troca da senha inicial e dados do professor.
- Guarda número de WhatsApp do professor e relação muitos-para-muitos de professor com cursos autorizados.
- Não implementa cadastro público.

### `academics`

- Entidades: curso, turma, aluno e período letivo.
- Cursos podem ser criados/atualizados a partir de metadados extraídos de lotes válidos.
- Professor sem curso associado permanece válido, mas não tem escopo para consultas/envios.
- Não trata matrícula no MVP.

### `report_cards`

- Recepção e validação de upload.
- Parser `pypdf`, comparação de dados das duplas de páginas extremas e divisão por duas páginas.
- Escrita temporária e persistência coordenada de arquivos mais metadados.
- Estado e versão de lote; revisão administrativa e disponibilização.
- Organização de PDFs no volume privado, prévias autenticadas, arquivamento/restauração e exclusão permanente.
- Contém um adaptador de armazenamento para esconder o filesystem das views e das demais áreas.

### `deliveries`

- Registra solicitação, boletim, professor e um resultado por destinatário.
- Confere autorização do professor e disponibilidade do boletim antes de criar operação.
- Chama um client interno tipado para o adaptador Neonize; não importa a biblioteca Neonize diretamente.
- Estados detalhados de retry, idempotência e incerteza serão especificados numa etapa futura.

## Modelagem de alto nível

Entidades conceituais previstas (nomes finais de classes ficam para a implementação):

- `User` / `TeacherProfile`
- `Course`, `ClassGroup`, `Student`, `AcademicPeriod`
- `ReportCardBatch`, `ReportCard` (um PDF individual de duas páginas)
- `DeliveryRequest`, `DeliveryRecipient`
- `AuditEvent` para ações administrativas relevantes

Metadados relacionais ficam no PostgreSQL. Os binários ficam no filesystem privado; o banco guarda referência relativa/controlada e estado, sem caminhos informados pelo navegador.

## Páginas e rotas

As páginas principais são views Django renderizadas por templates:

- login, logout e troca obrigatória de senha;
- visão de professor e perfil/estado da conta;
- formulário de envio;
- painel do administrador;
- listagem/filtro de cursos e lotes;
- upload e estado síncrono da importação;
- conferência do lote e prévias protegidas;
- gerenciamento de professores e modal de edição;
- configuração e estado do WhatsApp.

Endpoints JSON são internos à mesma origem e destinados a selects dependentes, busca, estado de processamento/importação e operações da interface. Usam sessão Django, CSRF em operações mutáveis, autorização por objeto/curso e respostas mínimas. Não há API pública separada para o frontend.

## Forms, Pydantic e validação

- Django Forms (ou ModelForms quando apropriado) validam formulários web.
- Regras de domínio e validação de permissão ficam no backend, reutilizáveis por view e teste.
- **Pydantic não é usado no backend Django** no MVP.
- Pydantic é usado no container FastAPI para schemas de entrada/saída da interface de WhatsApp.

## Operação de arquivos

O código Django não deve compor caminhos com texto livre do usuário. Um módulo de storage recebe IDs/metadados validados, sanitiza componentes de diretório e escreve nomes `<UUID>.<nome>.pdf`. A view de PDF recebe ID do boletim, valida permissão e abre o arquivo pelo storage. Nunca responder com caminho local.

## Configuração

- Configuração separada por ambiente via variáveis e arquivos locais não versionados.
- Bootstrap inicial de administrador executado explicitamente e somente se não houver administrador.
- Migrações aplicadas de modo controlado na implantação, sem cada worker tentar migrar ao iniciar.
- `DEBUG=False`, `ALLOWED_HOSTS` explícito, CSRF origins e proxy TLS configurados para o domínio/nome interno institucional.
