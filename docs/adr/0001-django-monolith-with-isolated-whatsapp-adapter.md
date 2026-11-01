# Monólito Django com adaptador WhatsApp isolado

> **Status: histórico/substituído.** A decisão de manter o adaptador Neonize isolado continua válida, mas o monólito Django com páginas e endpoints de produto foi substituído pela arquitetura em `../architecture.md`: React/Vite, API principal FastAPI e Django em `src/core` para ORM, identidade e Admin.

O sistema escolar será um monólito modular Django porque a interface é uma aplicação interna com usuários, permissões, formulários e administração, enquanto o cliente Neonize exige uma sessão persistente única e ciclo de vida próprio. Neonize será executado em container Python separado e chamado por uma interface privada FastAPI/Pydantic; essa separação mantém a sessão fora dos workers web e deixa o adaptador substituível sem dividir o domínio escolar em microserviços.
