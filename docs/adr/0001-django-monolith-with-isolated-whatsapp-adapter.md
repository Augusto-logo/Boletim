# Monólito Django com adaptador WhatsApp isolado

> **Status: histórico/substituído.** Tanto o monólito Django de produto quanto o adaptador Neonize isolado foram substituídos pela topologia atual em `../architecture.md` e `../backend-structure.md`.

**Histórico substituído para a topologia atual.** A decisão original previa Django monolítico e adaptador Neonize isolado. A arquitetura vigente usa FastAPI como aplicação ASGI principal, Django ASGI como fallback no mesmo processo e uma única instância Neonize integrada ao lifespan, serializada por lock. Consulte `../architecture.md` e `../backend-structure.md`.
