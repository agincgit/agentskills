# Spec Markdown → HTML

Convert an existing Markdown **spec** into a clean, interactive, standalone HTML page.

**Output format: HTML.** A migrated spec is a review artifact — read by PMs, engineers, and stakeholders, often on a phone or through a shared link — so it follows the deliverables-default-to-HTML guidance. The source `.md` is always kept.

## Required capabilities

- **File I/O** *(required)* — read the `.md` source, write the `.html` output.
- **Text processing** *(required)* — always available.
- **Code execution** *(optional)* — runs `scripts/convert.py` for fast, exact, batchable conversion. Without it, convert inline by following `references/conversion-rules.md`.

No web fetch, image input, or HTML rendering is needed to *run* the skill.

## When to use

Use this skill when the user wants an existing Markdown **spec** turned into HTML — a PRD, RFC, design doc, requirements document, technical spec, or acceptance-criteria file. Common signals: a file named `spec.md`, `requirements.md`, `design.md`, `prd.md`, `rfc-*.md`, or anything under a `specs/` folder, plus a request to "convert", "migrate", "port", or "make it HTML". If unsure whether a Markdown file is really a spec, see `references/spec-detection.md`.

## When NOT to use

- Generic Markdown — READMEs, changelogs, meeting notes, blog posts.
- HTML → Markdown (the reverse direction).
- Authoring a brand-new spec from scratch — this skill migrates existing ones.
- A spec that must stay Markdown because a downstream tool consumes it (see the guardrail below).

## Workflow

1. **Confirm it's a spec.** Check the content against `references/spec-detection.md`. If it is generic Markdown, say so and stop.
2. **Run the stays-Markdown check** (see Guardrails). If it trips, ask the user before converting.
3. **Convert.** If code execution is available, run `scripts/convert.py <file-or-folder>`. If not, convert inline following `references/conversion-rules.md` and the page structure in `references/html-template.md`.
4. **Write `<name>.html` beside the source.** Never overwrite or delete the `.md`.
5. **Report.** Give the user the output path and flag anything that needs a human eye — an unsupported Markdown construct, a diagram that may not render, etc.

## Guardrails

**Never destroy the source.** Always write the HTML alongside the Markdown. The `.md` stays exactly as it was.

**Stays-Markdown guardrail.** Some spec-driven toolchains read the Markdown spec *directly* — GitHub Spec Kit and other `.specify/`-style frameworks, MDX docs, static-site generators. Converting those to HTML can break the toolchain. Before converting, look for: a `.specify/` directory, a spec-driven-development config, or the spec sitting in a path a build tool consumes. If any are present, do not convert silently — explain the risk and let the user decide. Producing the HTML as an *additional* review copy is usually fine; *replacing* the `.md` is not.

## What gets converted

The skill handles the **spec subset** of Markdown: headings (anchored, so cross-references survive), paragraphs, ordered/unordered lists, task lists, tables, fenced code blocks, blockquote callouts, inline emphasis, inline code, links, and horizontal rules. Mermaid code blocks render as diagrams. Anything outside the subset is passed through untouched with a note, never dropped. Full mapping and edge cases: `references/conversion-rules.md`.

## The generated page

One self-contained HTML file: a sticky table-of-contents sidebar with scroll-spy, collapsible sections, checkable acceptance criteria (check state remembered per reader), and light/dark following the OS setting. Styling is deliberately restrained — it should read like a well-set document, not a dashboard. A print stylesheet makes "Print to PDF" produce a clean result. Structure, CSS, and interactivity: `references/html-template.md`; starter file: `templates/spec.html`.

## References

- `references/spec-detection.md` — is this file actually a spec, and does a toolchain consume it?
- `references/conversion-rules.md` — element-by-element Markdown → HTML mapping and edge cases.
- `references/html-template.md` — the page structure, styling tokens, and interactivity.

## Provider notes

This file is provider-neutral. Provider-specific wrapping lives in `adapters/`: Claude's `SKILL.md` frontmatter (`adapters/claude.md`), OpenAI's function-calling schema (`adapters/openai.md`), and Gemini HTML-surface notes (`adapters/gemini.md`). Local models (e.g. via Ollama) need no adapter — load the references only when needed to keep the context footprint small.
