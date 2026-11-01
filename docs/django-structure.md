# Estrutura Django (histórico e papel atual)

> A implementação está em `backend/src/core`; a API funcional FastAPI está em `backend/src/api/v1`.

## Responsabilidades atuais do Django

- ORM e modelos relacionais do domínio.
- Migrations e acesso ao PostgreSQL.
- Django Auth como fonte de usuários, grupos/permissões e sessões.
- Django Admin para administração complementar.
- Configuração, comandos de gestão e arquivos auxiliares do framework.

Django não renderiza as páginas do frontend nem fornece rotas funcionais para o React. O Django Admin é uma exceção intencional. FastAPI usa o banco de sessões Django compartilhado, verifica hash/expiração da sessão e impõe CSRF e autorização.

## Limite com a API

FastAPI expõe os endpoints de produto e usa Pydantic para schemas. A camada `src/api/v1/<módulo>` contém endpoints, services e arquivos relacionados à API; ela chama a lógica de aplicação e os modelos/repositórios Django por uma fronteira definida. A localização final das regras de domínio compartilhadas deve evitar duplicar validações entre API e modelos.

## Organização implementada

```text
backend/
  manage.py
  src/
  api/
    v1/
      accounts/
      academics/
      report_cards/
      deliveries/
  core/
    config/                   # settings e integração/configuração Django
    accounts/                 # identidade e modelos relacionados
    academics/                # modelos acadêmicos
    report_cards/             # modelos/metadados de boletins e migrations
    ...                       # outros apps Django necessários
```

O desenho é conceitual. Módulos API e apps Django podem ter nomes correspondentes, mas não são a mesma camada: arquivos Django, incluindo modelos e registro Admin, ficam sob `core`; endpoint, service e schema FastAPI ficam sob `api/v1`.

## Boletins e arquivos

Modelos Django guardam metadados/relações e a referência controlada ao documento privado. A API autentica e autoriza cada seleção, consulta os dados necessários e constrói o caminho esperado conforme uma regra compartilhada com o cadastro. O formulário não envia caminho arbitrário do filesystem. A convenção final, a validação e o tratamento de colisões serão decididos na implementação.

## Histórico de decisões

As seções anteriores sobre Django views, templates, Django Forms para produto e endpoints JSON Django foram removidas deste guia porque pertencem à arquitetura inicial. Os ADRs e o histórico Git preservam a motivação anterior; `architecture.md` e `decisions.md` são a referência vigente.
