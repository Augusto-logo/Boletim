# ADR 0009: Controles de sessão e tentativas de autenticação

- **Status:** Decisão aceita
- **Data:** 2026-11-04

## Contexto

As sessões atuais têm apenas um prazo absoluto de 24 horas, não há limite para falhas de login e a redefinição administrativa de senha não invalida sessões existentes. São necessários controles adicionais sem criar histórico de auditoria nem uma ferramenta geral de encerramento de sessões.

## Decisão

Expirar sessões após 30 minutos sem uma chamada autenticada bem-sucedida a uma função do produto, mantendo 24 horas como prazo absoluto e aplicando a mesma regra com ou sem `remember_me`. Ações locais no navegador, renovação automática de token e chamadas em segundo plano não renovam a atividade. Limitar login a 5 falhas por combinação de username normalizado e IP confiável em uma janela de 15 minutos; o limite inicia bloqueio fixo de 15 minutos, que novas tentativas não estendem. Login bem-sucedido limpa a contagem; valores são configuráveis. A substituição da credencial de uma conta — redefinição por Administrador, troca pelo próprio usuário ou definição da senha inicial — descarta o Bloqueio de login daquele username em todos os IPs. Redefinir a senha de uma conta como Administrador revoga todas as sessões dessa conta. O logout continua encerrando a sessão atual. Não haverá revogação administrativa manual geral ou por conta.

## Consequências

- O backend precisa registrar e validar a última atividade da sessão e limitar tentativas usando somente o IP recebido de um proxy Nginx confiável.
- A redefinição de senha e a revogação das sessões da conta alvo devem ser atômicas; os demais usuários não são desconectados.
- O estado temporário do limitador não é histórico de autenticação e deve ser descartado após a janela e o bloqueio expirarem.
- Os requisitos detalhados e critérios de aceite estão em [auth-session-controls/spec.md](../../.scratch/auth-session-controls/spec.md).
