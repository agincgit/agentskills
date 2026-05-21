# Contributing to the Skill Library

This library builds reusable skills that work across multiple AI providers —
Claude, ChatGPT / GPT-5, Gemini, and local models via Ollama. Every skill is a
portable, self-contained unit of expertise. Follow these conventions.

## 1. Design before code

Before creating any files, propose the skill's name, trigger conditions,
directory layout, and dependencies — and get them confirmed. Full design first.

## 2. Portable structure

Every skill uses this layout:

```
skill-name/
  skill.md          main instructions (provider-neutral Markdown)
  metadata.yaml     name, description, triggers, dependencies, version
  scripts/          language-neutral helpers
  references/       docs loaded on demand (Markdown)
  templates/        starter files for skill outputs
  adapters/         provider-specific shims (only if unavoidable)
```

## 3. Provider-neutral skill.md

Write `skill.md` in plain Markdown with no assumptions about:

- **File paths** — use relative paths, never absolute provider-specific ones.
- **Tool names** — `str_replace`, `bash_tool`, `computer` vary by provider;
  refer to capabilities generically ("a shell", "a file-editing tool").
- **Frontmatter** — Anthropic parses YAML `name`/`description`; others do not.
- **Memory or context-window behavior.**

## 4. Capability-based, not tool-based

Write instructions in terms of the capability needed ("if the runtime can
execute code"), not a named tool. Every `skill.md` opens with a **Required
capabilities** section: file I/O, code execution, web fetch, image input,
HTML rendering, etc.

## 5. Output format defaults

- **Skill internals** (`skill.md`, `references/`, `metadata.yaml`) — Markdown.
  They are config: read once, stored in context, diffed, edited.
- **Skill outputs** (artifacts produced for humans) — **HTML by default**. Most
  outputs are read by people on phones or via shared links; HTML's
  expressiveness (embedded SVG, interactive widgets, real styling) produces
  materially better deliverables.
- Emit Markdown instead when the output will be further edited before delivery,
  is piped into a Markdown-consuming tool (Substack, GitHub, MDX), is short or
  conversational, or targets a provider with weak HTML rendering (note that in
  `adapters/`).
- Every skill that produces a deliverable declares `output_format:
  html | markdown | both` in `metadata.yaml`, and `skill.md` includes a
  one-line note explaining the choice.

## 6. Adapters only when necessary

Provider-specific syntax never leaks into `skill.md`. If a provider needs
special wrapping — Claude's `SKILL.md` frontmatter, OpenAI's function-calling
schema, a system-prompt prefix — put it in `adapters/`.

## 7. Descriptions are trigger conditions

A skill's `description` in `metadata.yaml` tells the host model exactly when to
invoke it: concrete keywords, file types, task shapes, and what NOT to trigger
on. It is the single highest-leverage piece of writing in a skill.

## 8. Lowest-common-denominator scripts

Helper scripts must run anywhere — prefer Go binaries, plain Node (no exotic
deps), or Python standard library. Avoid anything that assumes a specific
sandbox layout. Document the runtime needed in `metadata.yaml`.

## 9. Lean main file, deep references

`skill.md` should be scannable in under a minute. Push procedural detail, edge
cases, and examples into `references/` so models load them only when needed —
this matters most on providers with smaller context budgets.

## 10. Versioning

`metadata.yaml` carries a semver `version` and a `changelog`. When modifying a
skill, bump the version and summarize what changed.

## 11. Test across providers

When a skill is drafted, walk 5–10 realistic prompts (true positives and tricky
negatives) through Claude, GPT-5, Gemini, and a local model. Flag any provider
where the skill would degrade.

## Validation

Run `python tools/validate-skills.py` before opening a pull request. It checks
every skill for required files, a parseable `metadata.yaml` with the required
keys, and Python helpers that compile. CI runs the same check on every push.
