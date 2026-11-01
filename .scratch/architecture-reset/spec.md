# Redesenho da arquitetura e documentação

## Objetivo

Atualizar a documentação de referência do projeto para o novo desenho React/Vite + FastAPI + Django-core, preservando a documentação e decisões anteriores como histórico. Esta etapa reorganiza documentação; não migra a implementação existente.

## Decisões acordadas

### Frontend

- React, TypeScript e Vite.
- pnpm como gerenciador de pacotes.
- Axios como cliente HTTP padrão, com interceptors.
- Tailwind CSS, ESLint e Prettier.
- Vitest e React Testing Library.
- Acesso de desenvolvimento via LAN pelo IP do host e porta, entrando pelo Nginx; produção fica para especificação futura.

### API e Django

- FastAPI/Pydantic fornece as rotas funcionais da aplicação.
- Django não fornece views/templates de produto; Django Admin permanece uma exceção administrativa.
- Django ORM, migrations, autenticação/autorização e Admin ficam sob `src/core`.
- `src/api/v1/<módulo>` contém endpoints, services, schemas e demais arquivos da camada FastAPI.
- Django Auth é a fonte de identidade; a integração entre sessão/permissões e FastAPI precisa ser decidida e validada na implementação. Não introduzir Keycloak ou autenticação paralela.

### Boletins e Neonize

- Manter as regras de negócio já documentadas como baseline.
- O formulário envia dados de Curso, Turma, aluno/nome do PDF e telefone do Responsável. A API valida autorização, consulta dados e constrói o caminho privado pela mesma convenção usada para salvar o documento; não aceitar caminho arbitrário do cliente.
- A validação/normalização de nomes e componentes do caminho será definida na implementação.
- Neonize permanece em adaptador HTTP FastAPI próprio e privado; Neonize é biblioteca, não servidor HTTP pronto.
- A API aguarda resposta positiva da operação do adaptador/Neonize antes de retornar HTTP 200. O sucesso não confirma entrega ou leitura do destinatário.
- Vários pedidos podem chegar em concorrência, sem promessa de paralelismo de envio. A sessão Neonize pode serializar as operações.
- Sem Celery/Redis, tabela de estado, idempotência persistida ou retry automático no MVP. Em timeout/resultado incerto, o professor verifica manualmente.
- A chamada assíncrona deve evitar bloquear o event loop; escolher interface async ou execução fora do event loop durante implementação.

## Fora do escopo

- Alterar regras de negócio não solicitadas.
- Implementar a nova arquitetura em código nesta etapa.
- Definir produção, HTTPS, certificados e hardening de produção.
- Fechar contratos detalhados de timeout, falha ambígua, normalização de caminho ou integração de sessão Django/FastAPI.

## Critérios de aceite

- A documentação principal descreve a nova arquitetura e não apresenta o design Django templates anterior como vigente.
- ADRs anteriores continuam presentes e estão identificados como históricos, parcialmente substituídos ou preservados conforme aplicável.
- Frontend, backend, estrutura `src`, acesso LAN de desenvolvimento e fluxo de envio têm documentação coerente.
- A confirmação HTTP 200 é definida como resposta positiva da operação Neonize, sem afirmar entrega/leitura.
- O escopo esclarece que esta etapa atualiza documentação e não implementa a migração de código.
