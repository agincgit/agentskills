# Adapter: OpenAI (ChatGPT / GPT-5)

`skill.md` is provider-neutral. OpenAI models do not parse skill frontmatter or
auto-discover a skill directory — the skill is surfaced either as instructions
in the system prompt or as a callable tool. This adapter covers both.

## Option A — system-prompt skill

Paste the body of `skill.md` into the system prompt (or a developer message).
Drop the "Provider notes" section. Load `references/*` on demand by pasting the
relevant file when the workflow calls for it. This is the simplest route and
needs no schema.

## Option B — function-calling tool

When the host app drives conversion programmatically, expose `convert.py`
behind a function tool. Schema (Chat Completions / Responses API `tools`):

```json
{
  "type": "function",
  "function": {
    "name": "convert_spec_to_html",
    "description": "Convert an existing Markdown spec file (PRD, RFC, design doc, requirements, acceptance criteria) into a self-contained interactive HTML page. Does not modify or delete the Markdown source. Do not call for generic Markdown such as READMEs or changelogs.",
    "parameters": {
      "type": "object",
      "properties": {
        "path": {
          "type": "string",
          "description": "Path to a Markdown spec file, or a folder to convert in batch."
        },
        "out_dir": {
          "type": "string",
          "description": "Optional. Directory to write .html into. Defaults to writing beside each source file."
        }
      },
      "required": ["path"],
      "additionalProperties": false
    }
  }
}
```

The host implements the tool by running:
`python3 scripts/convert.py <path> [--out <out_dir>]`

## Capabilities on OpenAI

- **File I/O / code execution** — available in ChatGPT's data-analysis
  (Python) tool and in API setups with a code interpreter or a host-provided
  function. Where Python is available, prefer running `convert.py`.
- **No code execution** — convert inline following
  `references/conversion-rules.md`. GPT-class models handle the spec-subset
  mapping reliably from that file alone.

## Notes

- ChatGPT renders HTML in canvas and as downloadable files; the generated page
  works without modification.
- GPT-5's context budget is large — loading all of `references/` at once is
  fine, but on-demand loading still keeps prompts cheaper.
