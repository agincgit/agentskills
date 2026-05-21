# Adapter: Claude (Anthropic)

`skill.md` is provider-neutral. Claude's skill system expects a file named
`SKILL.md` with YAML frontmatter. This adapter is the only Claude-specific shim.

## Packaging

Claude (Claude Code, the Agent SDK, and Cowork) discovers a skill by reading
`SKILL.md` and parsing its frontmatter `name` and `description`. To run this
skill on Claude:

1. Copy `skill.md` to `SKILL.md`.
2. Prepend the frontmatter block below.
3. Keep `scripts/`, `references/`, `templates/` beside it unchanged.

```yaml
---
name: spec-md-to-html
description: >-
  Convert an existing Markdown spec document into a clean, interactive,
  standalone HTML page. Trigger when the user asks to migrate, convert, port,
  or "turn into HTML" a spec — a PRD, RFC, design doc, requirements document,
  technical spec, or acceptance-criteria file. Do not trigger on generic
  Markdown (READMEs, changelogs, notes), HTML-to-Markdown conversion, authoring
  a new spec from scratch, or specs consumed by a Markdown-only toolchain.
---
```

The `description` is copied verbatim from `metadata.yaml` — keep the two in
sync when either changes.

## Capabilities on Claude

- **File I/O** — Claude's file-editing and file-reading tools cover read `.md`
  / write `.html`. Available in Claude Code and Cowork.
- **Code execution** — Claude's shell/bash capability runs `scripts/convert.py`.
  Python 3 is present in the standard Claude Code and Cowork environments.
- Path handling: refer to files by the paths the user gives or the working
  directory in use. Do not hard-code `/mnt/skills/...` — that location is
  specific to one Claude packaging and is not portable.

## Notes

- Claude renders HTML deliverables well; the generated page needs no
  adjustment for Claude's surfaces.
- When Claude lacks code execution in a given surface, fall back to inline
  conversion via `references/conversion-rules.md` — no adapter change needed.
