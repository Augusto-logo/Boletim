# Issue tracker: Local Markdown

Issues and specs for this repository live as Markdown files in `.scratch/`.

## Conventions

- One feature per directory: `.scratch/<feature-slug>/`.
- The specification is `.scratch/<feature-slug>/spec.md`.
- Implementation issues are one file per ticket at `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01`, never a single combined tickets file.
- When a workflow uses triage states, record the state as a `Status:` line near the top of each issue file.
- Append comments and conversation history under a `## Comments` heading.

## Publishing and fetching work

- When a skill says to publish to the issue tracker, create a Markdown file under `.scratch/<feature-slug>/`, creating the directory if needed.
- When a skill says to fetch a ticket, read the referenced path. The user will normally provide the path or issue number.

## Wayfinding

- Map: `.scratch/<effort>/map.md`.
- Child tickets: `.scratch/<effort>/issues/NN-<slug>.md`, one file per ticket.
- A `Type:` line records `research`, `prototype`, `grilling`, or `task`; a `Status:` line records `claimed` or `resolved`.
- Blocking relationships use `Blocked by: NN, NN` near the top. A ticket is unblocked when every listed blocker is resolved.
- To claim a ticket, set `Status: claimed` and save before starting work.
- To resolve it, append the answer under `## Answer`, set `Status: resolved`, then add a concise context pointer to the map's Decisions-so-far.
