# Adapter: Gemini (Google)

`skill.md` is provider-neutral. Gemini does not parse skill frontmatter — the
skill is delivered as system instructions, or as a tool via function calling /
Gemini extensions. This adapter notes the surface-specific details.

## Delivery

- **System instructions** — paste the body of `skill.md` into the
  `system_instruction` field (Gemini API) or the equivalent custom-instruction
  surface. Drop the "Provider notes" section.
- **Function calling** — to drive `convert.py` programmatically, declare a
  `FunctionDeclaration` mirroring the schema in `adapters/openai.md`
  (`convert_spec_to_html`, params `path` and optional `out_dir`). Gemini's
  function-calling schema is OpenAPI-subset and accepts that shape directly.

## Capabilities on Gemini

- **File I/O / code execution** — available through Gemini's code-execution
  tool. Where Python runs, prefer `scripts/convert.py`.
- **No code execution** — convert inline following
  `references/conversion-rules.md`.

## HTML-rendering surface — important

This is the one place Gemini behavior diverges enough to matter:

- The **Gemini chat surface does not render arbitrary HTML inline** the way it
  renders Markdown. A converted spec should be delivered as a **file** (an
  `.html` attachment / download) or opened in a browser — not pasted into the
  chat expecting it to render.
- **Canvas / Build surfaces** *do* render HTML. When the skill runs there, the
  generated page previews correctly, including the inline CSS and JS.
- The generated page's interactivity (scroll-spy, `localStorage` checkboxes,
  Mermaid) depends on a real browser. In any non-browser preview, expect a
  static fallback: the page still reads correctly, but checkboxes will not
  persist and diagrams will show their source.

**Guidance:** on Gemini, always hand the user a downloadable `.html` file and
tell them to open it in a browser for the full interactive experience. Do not
rely on inline chat rendering.

## Notes

- No changes to `convert.py`, `templates/spec.html`, or the output are needed
  for Gemini — this is purely a delivery-channel caveat.
