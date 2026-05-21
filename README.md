# Skill Library

A library of reusable, **provider-agnostic** AI skills. Each skill is a
portable, self-contained unit of expertise that loads into any capable LLM —
Claude, ChatGPT / GPT-5, Gemini, or a local model via Ollama — with minimal
adaptation.

## Skills

| Skill | What it does | Triggers on | Version | Providers |
|-------|--------------|-------------|---------|-----------|
| [spec-md-to-html](skills/spec-md-to-html/) | Converts a Markdown spec into a clean, interactive, standalone HTML page | "convert / migrate spec to HTML"; `spec.md`, `requirements.md`, `prd.md`, `rfc-*.md`, `specs/` folders | 0.1.0 | Claude · GPT-5 · Gemini · local |

## Repository layout

```
skill-library/
├── skills/              one self-contained folder per skill
│   └── spec-md-to-html/
├── tools/               repo tooling (skill validator)
├── .github/workflows/   CI
├── README.md
├── CONTRIBUTING.md
└── LICENSE
```

## How a skill is structured

Every skill follows the same portable layout:

```
skill-name/
  skill.md          main instructions — provider-neutral Markdown
  metadata.yaml     name, description (trigger conditions), dependencies, version
  scripts/          language-neutral helpers (Go, plain JS, or Python stdlib)
  references/       docs loaded on demand
  templates/        starter files for skill outputs
  adapters/         provider-specific shims (only when unavoidable)
```

`skill.md` makes no assumptions about file paths, tool names, or frontmatter
conventions — it describes *capabilities* ("a shell", "a file-editing tool"),
not specific tools. Anything provider-specific lives in `adapters/`.

## Using a skill

1. Copy the skill's folder (e.g. `skills/spec-md-to-html/`) to wherever your
   model can read it.
2. Load `skill.md` as instructions. For Claude, apply `adapters/claude.md` — it
   expects a `SKILL.md` with YAML frontmatter. For OpenAI or Gemini, use the
   matching file in `adapters/`.
3. The model loads files from `references/` only when a task needs them.

## Contributing

New skills must follow the conventions in [CONTRIBUTING.md](CONTRIBUTING.md).
CI validates every skill on each push — run `python tools/validate-skills.py`
locally before opening a pull request.

## License

[MIT](LICENSE).
