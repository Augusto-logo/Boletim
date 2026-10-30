# Segurança e operação

Este sistema manipula nomes, telefones e documentos escolares. Estar apenas na LAN reduz exposição, mas não substitui autenticação, autorização, criptografia de transporte, controle de acesso ao host e backups seguros.

## Autenticação e permissões

- Usar contas locais na primeira versão, com o administrador criando professores. Não habilitar cadastro público.
- Usar o sistema de autenticação de Django: senhas armazenadas com hash seguro, sessões no servidor, permissões e proteção CSRF.
- Papéis mínimos: administrador e professor. Professor pode enviar boletins e alterar o próprio telefone; não pode cadastrar usuários, alterar números de outros professores, importar PDFs nem consultar dados fora da sua função.
- Proteger login contra tentativas repetidas e permitir desativação e troca de senha.
- Não implementar login federado/LDAP/AD até a escola fornecer o método de integração, documentação, responsável e ambiente de teste. Manter o módulo de identidade suficientemente isolado para uma integração futura.

## Proteção dos PDFs e segredos

### Em trânsito

Servir a aplicação por HTTPS mesmo dentro da rede interna. A escola precisará decidir como distribuir/confiar no certificado para os navegadores dos dispositivos. Não enviar credenciais ou documentos por HTTP aberto.

### Em repouso

- Armazenar documentos em volume não público, com permissões de sistema operacional restritas ao processo/container necessário.
- Habilitar criptografia de disco/volume no host (por exemplo, LUKS em Linux) e criptografar os backups. Criptografia de disco protege especialmente contra perda/roubo de mídia desligada; não protege, por si só, de um processo invasor num host ligado e desbloqueado.
- Criptografia por aplicação pode ser adicionada se o modelo de ameaça exigir, mas exige gestão de chaves, rotação, recuperação e separação entre chave e backup. Não declarar que um banco criptografado resolve automaticamente a proteção dos PDFs no filesystem.
- Senha no PDF não substitui controle de acesso nem criptografia gerida. Pode atrapalhar a abertura/envio e não resolve gestão e compartilhamento da senha.
- Não incluir `.env`, chaves, sessão WhatsApp, PDFs, backups ou dados reais no repositório ou imagem publicada.
- Proteger a sessão persistente de `whatsapp-web.js` como uma credencial: acesso restrito, volume persistente e backup/recuperação avaliados com cuidado.

### Upload e processamento

- Definir limite de bytes, páginas e tempo de processamento.
- Conferir conteúdo do arquivo, não confiar apenas na extensão ou no `Content-Type` enviado pelo navegador.
- Não aceitar caminho, nome de arquivo ou comando do cliente como destino de escrita.
- Processar em temporário privado, tratar erros, limpar temporários e não disponibilizar resultados parciais.
- Considerar varredura antimalware e política para PDFs malformados antes do uso em produção.
- Evitar que logs contenham conteúdo, senha, token, PDF ou telefone completo.

## Rede e containers

- Expor ao navegador somente o servidor web (e, se adotado, um proxy reverso). Não publicar portas de PostgreSQL ou do adaptador WhatsApp na LAN.
- Colocar banco e adaptador WhatsApp numa rede interna de containers. Permitir que apenas o backend acesse a interface interna do adaptador.
- Aplicar autenticação entre backend e adaptador, validação estrita de pedidos e limite de taxa.
- O host precisa de acesso externo ao WhatsApp Web para a sessão, ainda que a interface do sistema fique restrita à LAN. Planejar DNS, firewall e proxy da escola.
- O painel de saúde pode informar conectado/desconectado/erro sem revelar QR code, token, número completo ou detalhes de sessão.

## Execução local e instalação

### Recomendação

Usar Docker Compose para executar backend, PostgreSQL e adaptador WhatsApp no mesmo host. Manter volumes persistentes separados para banco, PDFs e sessão WhatsApp. Imagens não devem conter documentos nem segredos.

`make` pode padronizar comandos como:

```text
make setup       # verificar Docker/Compose e preparar configuração local
make start       # iniciar serviços
make status      # mostrar estado e verificações de saúde
make logs        # acompanhar logs sem dados sensíveis
make backup      # criar backup protegido do banco e documentos
make restore     # orientar/validar restauração
make stop        # parar sem apagar volumes
```

Os nomes acima são uma proposta, não comandos já implementados. `make` não deve instalar automaticamente componentes do sistema sem consentimento ou permissões explícitas. No Windows, Make e Docker têm requisitos próprios; se esse sistema operacional for necessário, fornecer instruções e teste próprios em vez de presumir compatibilidade de um shell bash.

### Inicialização e painel de status

O comando de início deve apresentar endereço da aplicação, estado de cada container e verificações de saúde: aplicação, banco, processamento e sessão WhatsApp. No Compose, dependência iniciada não significa dependência pronta; healthchecks precisam confirmar prontidão. O estado de WhatsApp pode exigir login por QR code e não deve ser representado como pronto antes disso.

## Backup, restauração e atualizações

- Fazer backup consistente do PostgreSQL e dos PDFs; incluir a relação entre os registros e os arquivos.
- Criptografar o backup antes de transferir ou guardar em outro local e restringir quem pode restaurar.
- Definir frequência, retenção e destino do backup com a escola.
- Testar restauração periodicamente: um arquivo de backup não é prova de que a recuperação funciona.
- Atualizar imagens/dependências com changelog e teste em cópia antes de atualizar produção.
- Manter procedimento para recuperar sessão WhatsApp por novo pareamento, sem guardar QR code em logs.
- Não apagar volumes ao parar/atualizar. Separar comando de parada de qualquer ação destrutiva.

## Disponibilidade e dependências externas

A página e o banco podem funcionar dentro da LAN, mas o envio via WhatsApp Web depende de Internet, de sessão pareada e da compatibilidade da biblioteca com o WhatsApp Web. Se o WhatsApp estiver indisponível, o registro do boletim e a consulta administrativa não devem ser perdidos. Mostrar falha e permitir nova tentativa controlada.

## Referências primárias

- [Django — sessões e autenticação](https://docs.djangoproject.com/en/6.0/topics/auth/default/)
- [PostgreSQL — opções de criptografia](https://www.postgresql.org/docs/current/encryption-options.html)
- [Linux — dm-crypt](https://www.kernel.org/doc/html/latest/admin-guide/device-mapper/dm-crypt.html)
- [Docker Compose — produção](https://docs.docker.com/compose/how-tos/production/), [ordem e prontidão](https://docs.docker.com/compose/how-tos/startup-order/) e [secrets](https://docs.docker.com/compose/how-tos/use-secrets/)
- [GNU Make manual](https://www.gnu.org/software/make/manual/make.html)
- [`whatsapp-web.js` — autenticação](https://wwebjs.dev/guide/creating-your-bot/authentication.html)
