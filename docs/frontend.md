# Frontend web

## Tecnologias

- React com TypeScript.
- Vite para desenvolvimento e build.
- pnpm para instalar e gerenciar dependências.
- Axios como cliente HTTP padrão, com interceptors para comportamentos transversais das requisições.
- Tailwind CSS para estilos.
- ESLint e Prettier para análise e formatação.
- Vitest e React Testing Library para testes.

O frontend React implementa os fluxos de autenticação, contas, cursos, boletins e envio descritos nesta documentação. Consulte os documentos de cada módulo para os contratos do backend e os itens mantidos para implementação.

## Padrões de implementação

- Todo estilo de componente deve ser declarado com utilitários Tailwind diretamente em `className`; não criar classes CSS nomeadas para componentes. CSS global fica restrito à importação do Tailwind, tema/cores e estilos-base globais.
- Quando um padrão de interface precisar ser reutilizado, extrair um componente React reutilizável em `src/components/`.
- Cada página tem seu próprio diretório em `src/pages/<pagina>/`, com o componente principal nomeado `<PageName>.tsx`. As variantes que representam a mesma página/rota ficam juntas; por exemplo, os painéis do Superusuário e do Usuário ficam em `src/pages/dashboard/`.
- Imports internos devem usar `@/` para a raiz `src/` ou aliases por área: `@pages/`, `@components/`, `@api/`, `@utils/` e `@test/` (por exemplo, `@pages/dashboard/services` e `@components/Button`). Os aliases são configurados tanto no TypeScript quanto no Vite/Vitest.
- Prettier usa o plugin oficial de Tailwind para ordenar classes dentro de `className` e um plugin para ordenar imports.
- O diretório da página contém `hooks.tsx`, `services.ts` e `components.tsx`, mesmo que algum desses arquivos esteja vazio. `context/` e `utils.ts` são opcionais, mas devem ser criados quando houver contexto ou utilitários específicos da página.
- `hooks.tsx` é reservado para hooks personalizados e específicos da página, quando agregarem valor; não deve ser usado apenas para extrair um `useEffect` isolado do componente.
- `services.ts` contém exclusivamente chamadas HTTP pelo cliente compartilhado `src/api/client.ts`; não deve conter formatação, normalização, mapeamento de resposta, regras de formulário nem interpretação/apresentação de erros. Tipos de payload e resposta pertencem a `types.ts`.
- Formatação, normalização, validação de campos, preparação de valores e mapeamento de payloads/respostas ficam em `src/utils/` quando forem compartilhados ou específicos da página em seu `utils.ts`. Interpretadores de erros e mensagens para interface ficam em `src/utils/` (por exemplo, `errors.ts` ou utilitários de domínio), e os componentes consomem esses helpers sem decodificar respostas Axios.
- Componentes usados exclusivamente por uma página ficam em seu `components.tsx`; componentes reutilizados entre páginas ficam em `src/components/`.
- Os testes ficam em `src/test/`, espelhando a organização de `src/` (por exemplo, `src/pages/profile/ProfilePage.tsx` corresponde a `src/test/pages/profile/ProfilePage.test.tsx`). Setup compartilhado fica em `src/test/setup.ts`.
- O cliente Axios encaminha logs somente em desenvolvimento para middleware local do Vite, que os imprime no terminal do container: método, rota `/api/v1/...`, body enviado em POST/PUT/PATCH e body da resposta GET; respostas de erro também incluem rota, status e body. O relay não deve ser habilitado em produção e sua indisponibilidade não pode interferir na requisição da API.

## Execução de desenvolvimento e acesso LAN

O frontend roda com o servidor de desenvolvimento Vite, com hot reload. O acesso a partir de dispositivos é feito pelo IP LAN do host e porta publicada pelo Nginx: `http://<IP-do-host>:8088/`. O Nginx encaminha `/api/` para FastAPI e as demais rotas vão para Vite. A porta de Vite não é publicada diretamente.

O cliente usa caminhos relativos, por exemplo `/api/v1/...`, para compartilhar o mesmo host e evitar codificar um IP no frontend. O acesso via `localhost` e requisitos de produção não fazem parte do escopo atual.

## Cliente HTTP e autenticação

O cliente Axios compartilhado usa URL-base relativa e integra autenticação JWT Bearer com renovação por cookie HttpOnly. O backend é a fonte de verdade para autenticação, validação e permissão. Consulte [autenticação e autorização](authentication-authorization.md) para os contratos atuais e os controles adicionais mantidos para implementação.

## Fluxo do Usuário

0. O Usuário acessa a interface com conta criada pelo Superusuário e define a senha inicial antes de acessar as demais páginas.
1. Abrir o formulário pelo cartão do painel.
2. Carregar uma vez as opções autenticadas de Curso, Turma e aluno/boletim no período corrente; todos os boletins disponíveis são oferecidos.
3. Selecionar o aluno/boletim e informar DDD e número local do Responsável.
4. Enviar diretamente ao clicar, sem confirmação intermediária, chamando a API FastAPI com o ID do boletim e o telefone; o backend resolve o PDF.
5. Exibir o resultado retornado pela operação Neonize.
6. Em timeout ou resultado incerto, apresenta mensagem clara e não reenvia automaticamente. O formulário mantém os dados para a decisão manual do usuário.

## Navegação por tipo de conta

- O menu lateral exibe “Boletins”, “Usuários” e “Auditoria” somente para o Superusuário; “Enviar boletins”, “Meu perfil” e “Sair” ficam disponíveis para todos.
- Rotas `/boletins`, `/usuarios` e `/auditoria` redirecionam o Usuário para o painel; as APIs administrativas correspondentes também recusam acesso com `403`.
- A página `/auditoria` lista eventos de gestão e envio em ordem decrescente, com filtros, paginação e detalhes expansíveis de metadados sanitizados. A consulta não oferece operações de escrita.
- O painel do Superusuário tem três cartões (gerenciar boletins, gerenciar Usuários com contagem e formulário de envio); o painel do Usuário tem apenas o cartão do formulário.

## Acessibilidade e estados de interface

A interface deve apresentar estados de carregamento, erro, vazio e sucesso, desabilitar submissões duplicadas enquanto uma operação está em curso e manter mensagens acessíveis. Não apresentar caminhos de filesystem, stack traces, segredos ou dados desnecessários. O backend permanece a fonte de verdade para dados e permissões.

## Tratamento de erros da API

Erros da API usam Problem Details (RFC 9457), com `type`, `title`, `status` e
`detail`. Validações também podem incluir `errors: [{ field, message }]`;
formulários devem associar `field` ao campo correspondente e apresentar `detail`
quando não houver erros específicos. As mensagens são definidas pelo backend em
português. Falhas inesperadas exibem somente a mensagem genérica retornada pela
API, sem detalhes internos.

## Testes

Vitest executa testes de componentes e lógica frontend; React Testing Library verifica a interface por comportamento observável. Testes devem cobrir cliente HTTP/interceptors relevantes, submissão, feedback de sucesso, falha e timeout sem depender de uma conta real de WhatsApp.
