# Visão de arquitetura

## Objetivo

Permitir que um administrador cadastre professores e boletins; que o sistema processe os PDFs; e que um professor autenticado localize o boletim de um aluno e solicite seu envio ao WhatsApp do responsável e ao número de WhatsApp cadastrado no perfil do professor.

O sistema não terá uma conta ou painel para responsáveis na primeira versão. O responsável é destinatário, não usuário do serviço.

## Arquitetura recomendada para a primeira versão

```text
Navegador (computador ou celular, dentro da LAN)
                 │ HTTPS
                 ▼
┌──────────────────────────────────────────┐
│ Aplicação Django                         │
│ páginas responsivas, login, permissões,   │
│ cadastro, processamento e API interna     │
└────────────┬─────────────────┬───────────┘
             │                 │
             ▼                 ▼
      PostgreSQL         Diretório privado
      contas e dados     PDFs processados
             │
             └──── pedido de entrega ───────► Adaptador Node.js
                                               whatsapp-web.js
                                                       │ Internet
                                                       ▼
                                               WhatsApp Web
```

O adaptador WhatsApp é separado porque `whatsapp-web.js` é uma biblioteca do ecossistema Node.js. A aplicação Django pode conversar com ele por uma interface HTTP interna, não exposta à LAN. Essa separação evita misturar sessão de navegador/WhatsApp com regras escolares e facilita trocar o adaptador por uma integração oficial futuramente.

## Módulos e responsabilidades

### 1. Aplicação web e backend — Django (Python)

- Serve a página web responsiva usada por administradores e professores.
- Implementa login, sessões, papéis e permissões.
- Oferece uma área administrativa para professores, turmas, alunos e boletins.
- Recebe PDFs, valida o formato e executa as regras de processamento.
- Fornece arquivos apenas após autenticação e autorização, nunca por URL pública de diretório.
- Registra pedidos de envio e resultados por destinatário.

**Por que Django:** o problema é predominantemente um sistema interno de cadastro, autenticação, formulários e administração. Django já oferece autenticação, autorização, sessões e um painel administrativo adequado para operações internas. O painel é útil para o administrador, mas a tela do professor deve ser uma página própria e simples.

**Quando FastAPI seria melhor:** se o projeto fosse principalmente uma API para vários clientes independentes, ou se já houvesse um plano explícito para autenticação, painel administrativo e frontend separados. FastAPI oferece validação, documentação OpenAPI e componentes de segurança, mas não equivale a um sistema de usuários e painel administrativo pronto. Neste caso, escolher FastAPI tende a significar construir mais peças.

### 2. Banco de dados — PostgreSQL

Guardar no banco os registros e relações necessários, por exemplo:

- usuário, papel e estado da conta;
- professor e número de destino do professor;
- turma, curso, ano letivo e aluno;
- metadados do boletim, versão processada, estado e prazo de retenção;
- solicitações e tentativas de envio, com resultado de cada destinatário;
- trilha mínima de auditoria.

O PDF não precisa ficar dentro do PostgreSQL. Guardar arquivos grandes no banco é possível, mas vincula o crescimento e a recuperação dos documentos aos backups do banco. Para um servidor único, um volume privado e persistente é mais simples.

### 3. Arquivos — armazenamento privado no host

Usar uma pasta/volume de dados fora do código da aplicação e fora da pasta estática servida ao navegador. Gerar nomes internos aleatórios (não nomes de alunos) e manter o vínculo com aluno/turma somente nos metadados do banco.

Os PDFs devem ser lidos por uma rota autenticada que confirme o papel e a autorização antes de devolvê-los. A pasta não deve ser compartilhada diretamente como site, nem montada em diretório público.

### 4. Processamento de PDFs — Python

O processamento fica no backend Python: receber em arquivo temporário, validar, interpretar o conteúdo esperado, aplicar marcações e só então guardar a versão aprovada como documento disponível.

A biblioteca precisa ser escolhida após testes com PDFs reais anonimizados. PDFs com texto selecionável podem permitir extração e localização de notas; PDFs digitalizados como imagem podem exigir OCR e gerar erros adicionais. A regra de marcação deve ser configurável e testável, não inferida por heurísticas frágeis.

Para a primeira versão, processar a carga durante a requisição pode bastar se os documentos forem pequenos e rápidos. Se OCR, conversão ou arquivos grandes fizerem a operação demorar, introduzir um worker e estados de processamento em uma fase posterior.

### 5. Integração WhatsApp — adaptador Node.js

Com a opção escolhida pelo usuário, o adaptador usa `whatsapp-web.js` para manter uma sessão vinculada a uma conta WhatsApp da escola e enviar o PDF a dois destinos. A sessão e os dados locais de autenticação exigem volume persistente protegido. A aplicação deve exibir estado de conectado/desconectado e permitir reautenticação administrativa.

O adaptador recebe solicitações somente pela rede interna de containers, autenticadas por segredo e limitadas a enviar um arquivo autorizado para números validados. Não deve aceitar chamadas arbitrárias da LAN nem buscar arquivos por caminhos enviados pelo navegador.

**Atenção:** `whatsapp-web.js` não é uma API oficial da Meta. Usa detalhes do WhatsApp Web, pode parar de funcionar e declara não garantir que uma conta não será bloqueada. Se a entrega de boletins for um serviço crítico, avaliar a WhatsApp Business Platform/Cloud API antes de produção.

### 6. Frontend — página web responsiva

Começar com páginas Django responsivas (HTML/CSS e JavaScript pequeno, se necessário). Assim, o mesmo endereço funciona em computador e navegador do celular; não é necessário distribuir um aplicativo nem manter dois clientes.

Evitar guardar PDFs sensíveis em cache de navegador/PWA. Um app Expo só se justifica se surgirem necessidades como funcionamento offline confiável, notificações nativas ou recursos específicos do dispositivo. Para o formulário descrito, acrescenta distribuição, builds e manutenção sem benefício essencial.

## Tecnologias por alternativa

| Necessidade | Recomendação inicial | Alternativa e impacto |
|---|---|---|
| Backend e páginas | Django / Python | FastAPI é bom para API-first, mas exige montar mais infraestrutura de usuários/admin. |
| Dados estruturados | PostgreSQL | SQLite pode servir para protótipo de um único processo, mas PostgreSQL é opção melhor para operação durável, concorrência e backup. |
| PDFs | Volume privado no host | Banco para bytes é possível, mas aumenta acoplamento e tamanho de backup; object storage é desnecessário no host único. |
| WhatsApp escolhido | Node.js + `whatsapp-web.js` em adaptador isolado | Cloud API é oficial, mas traz configuração Meta, conectividade externa e regras/custos próprios. |
| Interface | Web responsiva, servida por Django | Expo/React Native é custo adicional para um fluxo de formulário. |
| Execução | Docker Compose no host | `make` apenas padroniza comandos; não é instalador universal nem supervisor. |

## Fontes técnicas principais

- [Django — autenticação](https://docs.djangoproject.com/en/6.0/topics/auth/default/) e [admin](https://docs.djangoproject.com/en/6.0/ref/contrib/admin/)
- [Django — arquivos](https://docs.djangoproject.com/en/6.0/topics/files/) e [interface de storage](https://docs.djangoproject.com/en/6.0/ref/files/storage/)
- [PostgreSQL — dados binários](https://www.postgresql.org/docs/current/datatype-binary.html) e [large objects](https://www.postgresql.org/docs/current/largeobjects.html)
- [FastAPI — recursos](https://fastapi.tiangolo.com/features/) e [segurança](https://fastapi.tiangolo.com/tutorial/security/)
- [`whatsapp-web.js` — projeto e limitações](https://github.com/wwebjs/whatsapp-web.js) e [autenticação persistente](https://wwebjs.dev/guide/creating-your-bot/authentication.html)
- [WhatsApp Business Platform](https://developers.facebook.com/docs/whatsapp/cloud-api/)
- [Expo para web](https://docs.expo.dev/workflow/web/)
