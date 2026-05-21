# Spec detection

This skill converts **specs**, not arbitrary Markdown. Before converting, confirm the file is a spec. Use the signals below as a judgment call, not a checklist score — one strong signal can be enough; several weak ones together can be enough.

## Strong positive signals

- **Filename** — `spec.md`, `spec-*.md`, `*-spec.md`, `requirements.md`, `design.md`, `design-doc.md`, `prd.md`, `rfc.md`, `rfc-*.md`.
- **Location** — inside `specs/`, `spec/`, `docs/specs/`, `.specify/`, `rfcs/`, or `proposals/`.
- **Structural sections** — two or more of: "Overview" / "Summary", "Goals" / "Non-goals", "Requirements", "User stories", "Acceptance criteria", "API" / "Interface", "Design", "Data model", "Open questions", "Out of scope", "Milestones", "Rollout".
- **Requirement IDs** — tokens such as `REQ-001`, `FR-3`, `NFR-2`, `US-12`, `AC-1.2`, or RFC-2119 keywords used deliberately (`MUST`, `SHOULD`, `SHALL`).
- **Acceptance criteria as task lists** — `- [ ]` / `- [x]` lines, often under a Given/When/Then heading.
- **A metadata block at the top** — `Status: Draft`, `Author:`, `Version:`, `Last updated:`, `Reviewers:`.

## Strong negative signals — do NOT treat as a spec

- Filename `README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `LICENSE.md`, `NOTES.md`, `TODO.md`.
- The shape of a tutorial, how-to, blog post, release notes, or meeting notes.
- Mostly install/usage instructions, badges, and a quick-start (that is a README).
- The file is already HTML, or the user is asking for HTML → Markdown.

## When ambiguous

If a file has *some* spec structure but a generic filename — or reads like a spec but you are not sure — ask the user one short question rather than guessing:

> "This reads like a spec but isn't named like one — convert it as a spec?"

One question, then proceed on the answer. Do not convert silently and do not refuse silently.

## Stays-Markdown check (always run this too)

Even when a file genuinely *is* a spec, check whether a toolchain consumes the Markdown directly. Converting — or worse, replacing — the `.md` can break that toolchain.

Signals that a tool consumes the Markdown:

- A `.specify/` directory, or a GitHub Spec Kit / spec-driven-development config in the repo.
- The spec's path is referenced by a build script, CI job, `Makefile`, or docs generator.
- The repo uses MDX, Docusaurus, Astro, or another static-site generator that ingests `.md`.
- The spec is imported by code or tests (e.g. snapshot-tested, parsed for requirement IDs).

If any apply, surface the risk before converting:

> "This spec looks like it's read directly by `<tool>`. I can generate an HTML copy *alongside* the Markdown for review, but I'd avoid replacing the `.md` — that could break `<tool>`. Want the side-by-side copy?"

Producing HTML as an **additional** review artifact is almost always safe. **Replacing** the `.md` is the dangerous move — never do it without explicit confirmation.
