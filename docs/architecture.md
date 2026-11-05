# Arquitetura do sistema

## Estado de implementação

O backend possui aplicação FastAPI, Swagger UI, OpenAPI, healthchecks, persistência PostgreSQL, contas e perfil, catálogo de cursos, autorização Professor–Curso, processamento de boletins com vínculos canônicos e integração WhatsApp via Neonize.

## Objetivo do produto

O sistema apoia cadastro de Professores, importação de boletins em lote e envio de documentos individuais aos Responsáveis por WhatsApp. Os lotes ficam disponíveis após o processamento integral e podem ser excluídos pelo Administrador. Esta versão não inclui conferência visual, arquivamento ou histórico persistente de envios. A conta nova exige definição de senha própria antes do acesso às demais páginas.

## Tecnologias e responsabilidades

- **Frontend:** React, TypeScript, Vite e pnpm.
- **API:** FastAPI e Pydantic. A API de produto será versionada sob `/api/v1`.
- **Documentação HTTP:** Swagger UI em `/api/docs`; OpenAPI em `/api/openapi`.
- **Persistência:** PostgreSQL com SQLModel/SQLAlchemy assíncrono; Alembic versiona o schema.
- **Autenticação:** tokens JWT Bearer de curta duração; as contas armazenam hashes Argon2.
- **PDF:** pypdf lê e separa os boletins em lote em documentos individuais.
- **WhatsApp:** Neonize é encapsulado por uma integração do backend para pareamento, estado e envio.
- **Entrada de desenvolvimento:** Nginx encaminha `/api/`, incluindo o healthcheck, ao backend e as demais rotas ao frontend Vite.

## Estrutura do backend

```text
backend/src/
  entrypoints/asgi.py
  api/v1/
    app.py
    application.py
    routes.py
    system/
  accounts/                      # identidades locais e autenticação
  integrations/                 # integrações futuras
  core/                          # configuração e persistência compartilhadas
```

Cada módulo futuro cria somente os arquivos necessários, separando endpoints, schemas e services. A estrutura e os limites estão em [estrutura do backend](backend-structure.md).

## Desenvolvimento e rede

O Compose contém Nginx, frontend Vite, backend FastAPI e PostgreSQL. Nginx encaminha `/api/` ao backend e as demais rotas ao frontend. Apenas Nginx publica uma porta no host, `8088` por padrão. O backend depende do banco para autenticação e persistência das contas.

## Implementações realizadas

- Enviar o PDF pelo WhatsApp com o nome de exibição sanitizado do aluno mais `.pdf`; o nome do arquivo armazenado permanece baseado no ID do boletim.
- Aplicar expiração de sessão por inatividade, limite configurável de tentativas de login e revogação de todas as sessões da conta quando um Administrador redefine sua senha. Logout continua revogando a sessão atual; não há revogação administrativa manual geral.

## Implementação pendente

- Implementar o grifo das notas nos PDFs, definindo as regras acadêmicas e a localização visual necessárias durante essa implementação.

A execução nesta etapa é manual pelo ambiente de desenvolvimento documentado. Implantação e operação de produção não fazem parte do escopo atual.
