# ADR 0005: JWT Bearer para autenticação da API

- **Status:** Superado pela implementação atual de sessões persistidas e renovação por cookie
- **Data:** 2026-11-02

## Contexto

Esta decisão inicial definiu autenticação local por JWT sem estado de sessão persistido. A implementação atual evoluiu para vincular os tokens a sessões persistidas e renovar o acesso por cookie HttpOnly.

## Decisão

O fluxo OAuth2 Password Form e os JWT Bearer de 15 minutos foram mantidos. A implementação atual persiste sessões e usa uma credencial de renovação em cookie HttpOnly com duração máxima de 24 horas; o logout revoga a sessão atual. A especificação vigente está em [authentication-authorization.md](../authentication-authorization.md).

## Consequências

- Clientes enviam o token em `Authorization: Bearer <token>`.
- `JWT_SECRET_KEY` é obrigatória, deve ter ao menos 32 bytes e precisa ser configurada por ambiente.
- Tokens associados a uma sessão revogada deixam de autorizar requisições.
- A política aceita para inatividade, limitação de login e revogação após redefinição administrativa de senha está registrada no [ADR 0009](0009-authentication-session-controls.md). Não haverá revogação administrativa manual geral; o logout atual continua encerrando somente a sessão do navegador atual.
