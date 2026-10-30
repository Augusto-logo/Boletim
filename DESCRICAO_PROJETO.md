# Visão geral do projeto

Este projeto é um protótipo de um sistema para facilitar a entrega de boletins escolares pelo WhatsApp. A proposta é cadastrar boletins por turma, permitir que alguém selecione a turma e o aluno, informe um telefone e envie o PDF correspondente.

## O que existe no projeto

- **Interface web:** formulário para selecionar turma e aluno, informar telefone e solicitar o envio; também há uma opção para carregar um PDF de boletins da turma.
- **Servidor Node.js com Express:** disponibiliza rotas para consultar turmas, receber o PDF enviado e solicitar o envio do boletim.
- **Processamento de PDFs:** usa bibliotecas de PDF para extrair informações do documento e separar páginas em arquivos individuais, organizados por turma.
- **WhatsApp:** usa `whatsapp-web.js` para autenticar uma sessão e enviar um arquivo PDF como mensagem.
- **Armazenamento local:** arquivos PDF e uma lista/cache de turmas ficam no sistema de arquivos. Apesar de o README original mencionar um banco NoSQL, não há banco de dados configurado no código analisado.

## O fluxo pretendido

1. Uma pessoa envia o PDF da turma pela interface.
2. O servidor tenta identificar a turma e os alunos no documento e separar os boletins.
3. O usuário escolhe turma e aluno, informa o telefone e solicita o envio.
4. O servidor localiza o PDF individual e o envia pelo WhatsApp.

## Estado atual e ressalvas

A intenção do projeto é, portanto, compatível com a ideia de cadastrar boletins e enviá-los a usuários pelo WhatsApp. No entanto, o código ainda parece estar em fase de protótipo e não confirma que esse fluxo funcione de ponta a ponta:

- A inicialização do cliente do WhatsApp está comentada no servidor; sem iniciar a sessão, o envio não estará pronto para funcionar.
- O caminho usado para salvar os PDFs separados não corresponde ao caminho usado para procurá-los no envio.
- O formato de dados produzido pelo cache de turmas não corresponde ao formato esperado pela interface.
- Não há cadastro persistente de telefones nem rotina de expiração/exclusão dos boletins, embora isso apareça como ideia no README.
- O projeto não implementa um banco NoSQL; usa arquivos JSON e PDFs no disco.
- Não há testes configurados no `package.json`.

Assim, a descrição mais precisa é: **um protótipo web local para organizar boletins em PDF por turma e aluno e viabilizar o envio individual pelo WhatsApp, com partes do fluxo ainda precisando de integração e validação.**

## Tecnologias principais

- HTML, CSS e JavaScript no navegador
- Node.js e Express no servidor
- `pdf.js-extract` e `pdf-lib` para leitura e separação de PDFs
- `whatsapp-web.js` para integração com WhatsApp Web

> **Privacidade:** o cache versionado no projeto contém nomes de alunos. Boletins e dados escolares são informações sensíveis e devem ser tratados com acesso restrito e política de retenção adequada.
