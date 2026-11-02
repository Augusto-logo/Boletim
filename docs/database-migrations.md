# Migrações do banco de dados

O schema PostgreSQL do backend é versionado com Alembic. As migrações são sempre executadas manualmente e não são aplicadas durante a inicialização da API.

Inicie o ambiente de desenvolvimento na raiz do repositório com `make up`. Os comandos `make -C backend db-*` e `make -C backend create_super_user` executam dentro do serviço `backend` do Compose, onde `DATABASE_URL` e o hostname `db` estão disponíveis. O arquivo `.env` da raiz deve existir e conter as configurações necessárias.

## Comandos comuns

- `make db-revision message="adiciona tabela exemplo"`: gera uma revisão usando o metadata SQLModel no container. O argumento `message` é obrigatório. Revise o arquivo gerado antes de aplicá-lo.
- `make db-upgrade`: aplica todas as migrações até `head`.
- `make db-downgrade`: reverte uma revisão.
- `make db-current`: mostra a revisão atualmente aplicada.
- `make db-history`: mostra o histórico de revisões.

Após modificar um modelo, crie a revisão, inspecione as operações geradas, aplique a migração e valide a aplicação. Não edite uma revisão que já tenha sido aplicada em ambientes compartilhados; crie uma nova revisão corretiva.

## Provisionamento inicial

Depois de aplicar as migrações, `make -C backend create_super_user` cria a conta especial inicial se ainda não existir um superusuário. O comando não substitui nem atualiza uma conta já criada. Os arquivos de migração são montados no serviço de desenvolvimento; para usá-los numa imagem fora do Compose de desenvolvimento, reconstrua a imagem do backend.
