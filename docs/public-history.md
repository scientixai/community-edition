# Public history discipline

Treat this repository as if it were already public. History travels
with the tree: commit messages, docs, comments, and site copy become
part of the published record once they land on a shared branch.

## Rules

1. **Commit messages describe the change, not the internal debate.**
   No desk chatter, no named internal tickets or blockers, no
   attribution of decisions to individuals, no planning notes that
   only make sense inside the company.
2. **Document this edition positively.** Say what the Community Edition
   includes and how it behaves at runtime. Visitor-facing prose should
   affirm the shipped broker, pipeline, lake, connectors, and local
   compose path.
3. **Comments and docs stay visitor-safe.** A stranger reading any file
   on `main` should learn how to run and understand this edition.
4. **Domain vocabulary is not product disclosure.** Terms that appear
   in the NGSI-LD context because they are ontology vocabulary
   (including Ontology Attestation wording) are fine; they describe
   entities this stack stores and serves.
5. **Before any public visibility change**, squash or rewrite history
   that still carries older wording that violates these rules. A later
   commit that deletes a sentence does not remove it from `git log`.

## Visitor bar (short)

Public CE prose should affirm what this tree ships and how to use it:
local docker compose, NGSI-LD broker behavior, projections, transform,
lake reads/writes, and optional adaptive entity construction. Prefer
runtime wording. Cite sources that are present in-tree; do not treat
Cite as locked. Describe CE behavior.
