# Área operacional própria para o Administrador

> **Status: histórico/substituído como decisão de frontend.** A escolha por uma interface web própria em vez de usar Django Admin como fluxo principal continua conceitualmente preservada; a implementação agora será React/Vite consumindo FastAPI. O Django Admin permanece disponível como interface complementar. Consulte `../architecture.md`.

A interface de trabalho cotidiano do Administrador será uma área própria do sistema, em vez de usar o Django Admin como fluxo principal. Ela organiza as operações de Professores e boletins com linguagem e etapas do domínio; o Django Admin permanece disponível ao Administrador, que é superusuário, como ferramenta complementar para inspeção e suporte. Professores continuam sem acesso ao Django Admin.
