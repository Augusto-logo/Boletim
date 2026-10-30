# Domain documentation

This is a single-context repository. Domain documentation belongs at the repository root and in `docs/adr/`:

- Read `CONTEXT.md` before exploring or changing domain behavior, if it exists.
- Read relevant records in `docs/adr/` before making changes that touch their decisions.
- If these documents do not exist, proceed without flagging their absence. Create them lazily when domain terms or decisions are resolved through the domain-modeling workflow.
- Use the glossary's terms consistently in issues, code, tests, and documentation. If a needed concept is missing, note that as a domain-modeling gap rather than inventing a competing term.
- If a proposed change conflicts with an existing ADR, surface the conflict explicitly instead of silently overriding it.
