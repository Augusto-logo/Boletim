# Frontend web

## Tecnologias

- React com TypeScript.
- Vite para desenvolvimento e build.
- pnpm para instalar e gerenciar dependências.
- Axios como cliente HTTP padrão, com interceptors para comportamentos transversais das requisições.
- Tailwind CSS para estilos.
- ESLint e Prettier para análise e formatação.
- Vitest e React Testing Library para testes.

O frontend React foi iniciado com login, troca de senha obrigatória, dashboards iniciais, perfil do Administrador e gestão de Professores. Não se usa Django templates para páginas de produto.

## Padrões de implementação

- Todo estilo de componente deve ser declarado com utilitários Tailwind diretamente em `className`; não criar classes CSS nomeadas para componentes. CSS global fica restrito à importação do Tailwind, tema/cores e estilos-base globais.
- Quando um padrão de interface precisar ser reutilizado, extrair um componente React reutilizável em `src/components/`, em vez de reutilizar classes CSS.
- Cada página tem seu próprio diretório em `src/pages/<pagina>/`, com o componente principal nomeado `<PageName>.tsx`. As variantes que representam a mesma página/rota ficam juntas; por exemplo, os dashboards de Administrador e Professor ficam em `src/pages/dashboard/`.
- Imports internos devem usar `@/` para a raiz `src/` ou aliases por área: `@pages/`, `@components/`, `@api/`, `@utils/` e `@test/` (por exemplo, `@pages/dashboard/services` e `@components/Button`). Os aliases são configurados tanto no TypeScript quanto no Vite/Vitest; o ESLint proíbe imports relativos entre módulos de aplicação. O TypeScript resolve os aliases, mas não impõe essa preferência de estilo.
- Prettier usa o plugin oficial de Tailwind para ordenar classes dentro de `className` e um plugin para ordenar imports. A ordenação melhora a consistência, mas não converte valores arbitrários em utilitários equivalentes do tema.
- O diretório da página contém `hooks.tsx`, `services.ts` e `components.tsx`, mesmo que algum desses arquivos esteja vazio. `context/` só é criado quando a página precisar de um contexto próprio.
- `hooks.tsx` é reservado para hooks personalizados e específicos da página, quando agregarem valor; não deve ser usado apenas para extrair um `useEffect` isolado do componente.
- `services.ts` concentra as chamadas HTTP, tipagens e tratamento de erros específicos da página. Os serviços usam o cliente Axios compartilhado de `src/api/client.ts` e o helper `src/utils/errors.ts` para erros comuns. Operações reutilizadas por mais de uma página, como autenticação e sessão, ficam em módulos compartilhados, como `src/auth/services.ts`.
- Componentes usados exclusivamente por uma página ficam em seu `components.tsx`; componentes reutilizados entre páginas ficam em `src/components/`.
- Os testes ficam em `src/test/`, espelhando a organização de `src/` (por exemplo, `src/pages/profile/ProfilePage.tsx` corresponde a `src/test/pages/profile/ProfilePage.test.tsx`). Setup compartilhado fica em `src/test/setup.ts`.
- Não usar símbolos explicitamente marcados como `@deprecated` nas tipagens ou documentação das dependências. O ESLint deve verificar essa regra. Usar os tipos específicos atuais, como `SubmitEvent` para submissão de formulários; práticas React válidas, como `event.preventDefault()`, continuam permitidas.
- O cliente Axios encaminha logs somente em desenvolvimento para middleware local do Vite, que os imprime no terminal do container: método, rota `/api/v1/...`, body enviado em POST/PUT/PATCH e body da resposta GET; respostas de erro também incluem rota, status e body. O relay não deve ser habilitado em produção e sua indisponibilidade não pode interferir na requisição da API.

## Execução de desenvolvimento e acesso LAN

O frontend roda com o servidor de desenvolvimento Vite, com hot reload. O acesso a partir de dispositivos é feito pelo IP LAN do host e porta publicada pelo Nginx: `http://<IP-do-host>:8088/`. O Nginx encaminha `/api/` para FastAPI e `/core/` para Django; as demais rotas vão para Vite. A porta de Vite não é publicada diretamente. A documentação Swagger fica em `/api/docs` e o schema em `/api/openapi.json`.

O cliente usa caminhos relativos, por exemplo `/api/v1/...`, para compartilhar o mesmo host e evitar codificar um IP no frontend. O acesso via `localhost` e requisitos de produção não fazem parte do escopo atual.

## Cliente HTTP e autenticação

Um cliente Axios compartilhado concentra a URL-base relativa, credenciais de sessão e um interceptor CSRF para mutações. A interface apresenta o fluxo de autenticação e mensagens de erro; FastAPI repete autenticação, validação e permissão em cada endpoint.

O login FastAPI cria sessão com o formato Django no banco compartilhado e define cookie `HttpOnly`; mutações exigem token CSRF. No Swagger, um interceptor obtém o token antes de cada mutação e envia o header `X-CSRFToken`; a autenticação continua usando a sessão por cookie, sem Bearer token. A API valida hash de sessão, papel, status da conta e troca obrigatória de senha.

## Fluxo do Professor

1. Carregar Cursos autorizados para o usuário.
2. Após escolher Curso, carregar Turmas e boletins disponíveis.
3. Selecionar o aluno/boletim e informar o telefone do Responsável.
4. Mostrar um resumo para confirmação antes de enviar.
5. Chamar a API FastAPI com os identificadores/dados selecionados e o telefone; o backend resolve e autoriza o PDF.
6. Aguardar o retorno da operação de envio Neonize. Exibir sucesso somente após resposta positiva; não afirmar que o PDF foi entregue ou lido.
7. Em timeout ou resultado incerto, apresentar mensagem clara e não reenviar automaticamente. O professor pode verificar manualmente.

## Acessibilidade e estados de interface

A interface deve apresentar estados de carregamento, erro, vazio e sucesso, desabilitar submissões duplicadas enquanto uma operação está em curso e manter mensagens acessíveis. Não apresentar caminhos de filesystem, stack traces, segredos ou dados desnecessários. O backend permanece a fonte de verdade para dados e permissões.

## Testes

Vitest executa testes de componentes e lógica frontend; React Testing Library verifica a interface por comportamento observável. Testes devem cobrir cliente HTTP/interceptors relevantes, submissão, feedback de sucesso, falha e timeout sem depender de uma conta real de WhatsApp.
