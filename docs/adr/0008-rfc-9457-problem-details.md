# ADR 0008: RFC 9457 para erros HTTP da API

- **Status:** Decisão aceita
- **Data:** 2026-11-04

## Contexto

Os clientes da API precisam receber um formato consistente para entender erros HTTP e, quando aplicável, associar erros de validação aos campos correspondentes. A RFC 9457 define Problem Details para esse propósito. A API já usa `application/problem+json`, mas a decisão e a extensão de validação ainda não estavam documentadas.

## Decisão

Adotar a RFC 9457 para as respostas de erro HTTP da API. As respostas usam `type`, `title`, `status` e `detail`; `type` é `about:blank` quando o problema não possui semântica específica além do status HTTP. O `status` no corpo corresponde ao status HTTP da resposta.

Para erros de validação associados a campos, a API define a extensão `errors`, como uma lista de objetos `{ field, message }`. `field` contém o nome do campo da API e `message` explica o erro. Essa extensão não usa JSON Pointers; isso descreve o formato atual de validação e não impede extensões compatíveis futuras.

## Consequências

- As respostas de problema são identificadas pelo media type `application/problem+json`.
- Clientes exibem `detail` como mensagem geral e podem associar as entradas de `errors` aos campos correspondentes.
- As respostas não precisam incluir um membro `instance` quando não há identificador de ocorrência a fornecer.
- Novas extensões devem ter semântica documentada, e clientes devem ignorar extensões que não reconheçam, conforme a RFC 9457.
- O contrato não introduz chaves top-level `error` ou `fields`; erros associados a campos são enviados pela extensão `errors`.
