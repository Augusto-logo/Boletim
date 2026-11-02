# ADR 0005: JWT Bearer para autenticação da API

- **Status:** Aceito
- **Data:** 2026-11-02

## Contexto

O backend precisa autenticar contas locais e proteger operações administrativas. O frontend ainda usa um contrato de sessão por cookie, mas sua adaptação foi explicitamente deixada para uma etapa posterior. Nesta fase também não se deseja persistir sessão nem estado adicional de autenticação no banco.

## Decisão

Usar o fluxo OAuth2 Password Form do FastAPI para receber username e senha e emitir JWT Bearer assinado com HS256, válido por 15 minutos. As senhas são protegidas com Argon2 via pwdlib. A API não mantém refresh token nem sessão persistida; portanto, tokens emitidos não podem ser revogados antecipadamente. A autorização consulta a conta atual no banco para validar sua existência e tipo.

## Consequências

- Clientes enviam o token em `Authorization: Bearer <token>`.
- `JWT_SECRET_KEY` é obrigatória, deve ter ao menos 32 bytes e precisa ser configurada por ambiente.
- Alterações de senha ou tipo não invalidam tokens emitidos antes de sua expiração.
- O frontend deve ser atualizado futuramente para usar formulário OAuth2 e Bearer token.
- Se revogação imediata ou refresh forem necessários, será preciso introduzir estado persistido ou outro mecanismo de credenciais.
