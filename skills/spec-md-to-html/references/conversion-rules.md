# Conversion rules: spec-subset Markdown → HTML

This is the authoritative mapping. `scripts/convert.py` implements it; when converting inline (no code execution), follow it by hand and emit the structure described in `html-template.md`.

Scope is the **spec subset** of Markdown — the constructs specs actually use. Exotic extensions are out of scope and handled by the fallback rule at the end. Never fail a whole conversion over one unsupported line.

## Document metadata (frontmatter)

If the file begins with a `---` fenced block, parse its `key: value` lines as document metadata. Recognized keys — `title`, `status`, `author`, `version`, `updated` / `last updated`, `date`, `reviewers` — render into the page's metadata strip. `title` sets the page title. A file with no frontmatter simply has no metadata strip.

## Page title

Resolve in this order: frontmatter `title:` → the first `# ` (H1) heading in the body → the source filename. If the title came from an H1, that H1 is consumed as the title and not repeated in the body.

## Block elements

| Markdown | HTML | Notes |
|---|---|---|
| `#` … `######` | `<h1>`–`<h6>` | Each heading gets a stable `id` (a slug of its text) so cross-references resolve. The TOC is built from H2 and H3. |
| Blank-line-separated text | `<p>` | |
| `-` / `*` / `+` item | `<ul><li>` | Nesting by indentation; 2- and 4-space indents both work. |
| `1.` `2.` … item | `<ol><li>` | |
| `- [ ]` / `- [x]` item | `<ul class="task-list">` with `<li class="task">` + a real checkbox | See "Task lists" below. |
| `>` quote | `<blockquote>` | A leading `Note:` / `Tip:` / `Info:` → `class="note"`; `Warning:` / `Caution:` → `class="warning"`. |
| ` ``` ` fenced code | `<pre><code>` | Language kept as `class="language-x"`. Contents escaped, not parsed. |
| ` ```mermaid ` | `<div class="mermaid">` | Rendered by Mermaid; see below. |
| `\| a \| b \|` table | `<table>` | First row → `<thead>`; the `:--`, `:-:`, `--:` separator row sets column `text-align`. |
| `---` / `***` / `___` alone | `<hr>` | |

H2 sections are wrapped in a collapsible `<details class="section" open>` so readers can fold them; see `html-template.md`.

## Inline elements

| Markdown | HTML |
|---|---|
| `**bold**` / `__bold__` | `<strong>` |
| `*italic*` / `_italic_` | `<em>` |
| `` `code` `` | `<code>` |
| `[text](url)` / `[text](url "title")` | `<a href="url">` — links to `http(s)://` get `target="_blank" rel="noopener"` |
| `~~strikethrough~~` | `<del>` |
| Bare `http(s)://…` URL | autolinked `<a>` |
| Requirement IDs — `REQ-001`, `FR-3`, `NFR-2`, `US-12`, `AC-1.2` | `<span class="req-id">` so they stand out and can be styled/linked |

## Task lists (acceptance criteria)

`- [ ]` and `- [x]` become real, **enabled** checkboxes. Each gets a stable `data-task-id` (derived from the criterion text plus its order) so a reviewer's check state persists in the browser's `localStorage`. `- [x]` renders pre-checked. This is review tooling only — the `.md` is the source of truth and is never changed.

## Headings & cross-references

Slugify heading text: lowercase, strip inline markdown, replace each run of non-alphanumerics with a single `-`, trim leading/trailing `-`. On collision, append `-2`, `-3`, … In-document links like `[see Goals](#goals)` resolve against these slugs. Every heading also exposes a hover anchor (`#`) for copy-linking.

## Mermaid

A ` ```mermaid ` block becomes `<div class="mermaid">…</div>` with the diagram source HTML-escaped inside. The page loads Mermaid from a CDN. **Offline behavior:** a small inline script checks whether Mermaid loaded; if not, it swaps each diagram back to a `<pre><code>` showing the source — the page never displays a broken element.

## Escaping

Escape `&`, `<`, `>` in all text and code content. Escape `"` inside attribute values. Code blocks and inline code are escaped but otherwise left literal. Never emit unescaped source text into an HTML attribute.

## Fallback rule (unsupported Markdown)

If a construct is not in this document — footnotes, definition lists, raw embedded HTML, custom directives, math blocks — do not drop it. Emit the raw Markdown inside a `<pre class="unconverted">` block and add a one-line entry to the conversion report so a human can review it. One unsupported construct must never abort the whole conversion.
