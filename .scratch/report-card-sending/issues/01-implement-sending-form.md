Type: task
Status: resolved

# Implementar formulário e opções da API

## Escopo

Implementar a consulta autenticada das opções de envio, respeitando o período corrente e os cursos atribuídos a Professores; conectar o formulário acessível pelos cartões dos painéis; enviar o boletim selecionado para o telefone do perfil ou para o telefone do Responsável; aplicar as regras de validação, limpeza e feedback descritas em `../spec.md`.

## Answer

Implementado: API autenticada de opções por período e papel, formulário acessível pelos cartões de ambos os painéis, envio ao perfil ou Responsável, regras de validação/limpeza e resultado temporário. A rota encaminha contas com senha inicial pendente para a troca obrigatória. Testes direcionados e suíte completa do backend passaram; a suíte completa do frontend ainda apresenta uma falha preexistente no fluxo local de exclusão de Cursos.

