# Integração futura com Neonize

## Estado

Neonize não está instalado nem integrado ao backend. Este documento registra uma proposta futura, não comportamento disponível.

## Proposta

Avaliar Neonize como biblioteca Python para uma integração WhatsApp no próprio processo backend. A integração deve ficar encapsulada em `integrations/neonize/`, e o service do módulo consumidor deve controlar o uso; endpoints não devem conhecer detalhes do client.

Fontes para avaliação: [repositório Neonize](https://github.com/krypton-byte/neonize), documentação de [autenticação](https://github.com/krypton-byte/neonize/blob/master/docs/getting-started/authentication.md), [sessões](https://github.com/krypton-byte/neonize/blob/master/docs/core-concepts/sessions-and-storage.md), [mensagens](https://github.com/krypton-byte/neonize/blob/master/docs/guides/sending-messages.md) e [mídia](https://github.com/krypton-byte/neonize/blob/master/docs/guides/media-handling.md).

## Questões para a implementação

- Confirmar adequação da biblioteca, compatibilidade e riscos de conta/termos.
- Definir propriedade e persistência da sessão, ciclo de vida e limites de processos.
- Executar operações bloqueantes fora do event loop e definir serialização/concor­rência.
- Definir autorização, proteção de operações administrativas, mensagens de teste e pareamento.
- Usar fakes em testes automatizados; testes reais requerem autorização e ambiente controlado.
- Não tratar aceitação de uma operação como confirmação de entrega ou leitura.

Integração, endpoints de pareamento, status, teste, reset e envio permanecem fora do escopo atual.
