## Agent skills

### Issue tracker

Issues and specs are tracked as local Markdown files under `.scratch/`. See `docs/agents/issue-tracker.md`.

### Domain docs

This is a single-context repository. See `docs/agents/domain.md` for domain-document conventions.

### Commit

Never apply a commit, always show the commit message and let the user decide whether to apply it.

### Backend structure

When changing the backend, follow `docs/backend-structure.md` for layer boundaries and FastAPI application composition. Backend modules and integrations are future work unless explicitly implemented.

### Implementation summaries

For every repository implementation task, the final response must include a concise summary of changes and the commands actually used to implement or verify them, don't show git or verification commands, like "check", "docker verify commands", etc. instead, show "uv add", "pnpm add", "docker build", etc. Separate successful checks from failed or incomplete checks, and report failures with their relevant reason. List commands executed through the shell; summarize dedicated tool actions (such as file reads/patches) by outcome instead of presenting them as shell commands. Never imply the list is a complete shell history when it is not.
