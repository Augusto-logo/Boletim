# ADR 0011: Número institucional vive na sessão do WhatsApp

- **Status:** Decisão aceita
- **Data:** 2026-11-16

O Número remetente institucional é uma configuração global e a sessão do WhatsApp é sua fonte de verdade: não há coluna no perfil de usuário nem cópia em banco relacional. A tela de perfil de qualquer Administrador consulta o número e o estado pela API do WhatsApp, inicia o pareamento e, ao apagar o número, desvincula a conta com logout e remove os arquivos locais da sessão. Isso evita divergência entre o número exibido e o número realmente usado no envio e reconhece que o Neonize mantém uma única conta para o sistema. O custo é que o número não é consultável por SQL e que a desvinculação com sessão desconectada não consegue invalidar as credenciais no aparelho; nesse caso os arquivos locais são apagados e a interface avisa que o dispositivo pode continuar listado no WhatsApp.
