# HTML template: structure, styling, interactivity

Describes the single-file page that `templates/spec.html` provides and `scripts/convert.py` emits. The goal is **interactive but tasteful** — it should read like a well-set document, not a dashboard.

## One file, no build

Everything is inline: all CSS in one `<style>`, all JS in one `<script>`. The only external reference is Mermaid, loaded from a CDN, and only when the spec actually contains a diagram — with an offline fallback so the page is never broken.

No localStorage is read except for checkbox state. No theme toggle, no analytics, no fonts fetched over the network.

## Layout

- **Header** — the spec title (`<h1>`), followed by a metadata strip if the source had frontmatter (status, author, version, last updated).
- **Sidebar** (left, sticky) — a table of contents built from H2 and H3. Scroll-spy highlights the section currently in view. On narrow screens it moves above the content.
- **Main** — the converted body, line length capped (~46rem) for readability.
- **Footer** — "Generated from `<source>.md` on `<date>` — the Markdown source remains canonical." Provenance, so readers know which file is authoritative.

## Interactivity (deliberately minimal)

- **Scroll-spy TOC** — the current section is highlighted as the reader scrolls; clicking a TOC entry jumps to it.
- **Collapsible sections** — each H2 section is wrapped in a native `<details>`, open by default, so readers can fold what they don't need. Native element, almost no JS.
- **Checkable acceptance criteria** — task-list items are real checkboxes; state is saved to `localStorage`, keyed by the page title plus a per-criterion id, so progress survives a reload.
- **Heading anchors** — hovering a heading reveals a `#` link for copy-linking. Clicking it does not toggle the surrounding section.
- **Light/dark** — follows `prefers-color-scheme`. No manual toggle, by design (restraint).

Nothing animates beyond a ~120 ms color/opacity transition on hover. No carousels, no scroll effects, no entrance animations.

## Styling tokens

System font stack (`-apple-system, "Segoe UI", Roboto, …`); one accent color (default `#2563eb`, overridable via the `--accent` CSS variable); generous whitespace; 1px hairline borders for tables and callouts. All colors are CSS variables with a `prefers-color-scheme: dark` override block, so the page is themeable by editing the `:root` block alone.

A **print stylesheet** hides the sidebar and heading anchors, expands every collapsed section, and switches to black-on-white — so "Print to PDF" yields a clean document.

## Accessibility

Semantic landmarks (`<header>`, `<nav>`, `<main>`, `<footer>`); exactly one `<h1>`; no skipped heading levels; visible focus rings; checkboxes reachable and toggleable by keyboard; text contrast ≥ 4.5:1 in both themes.

## Placeholders in templates/spec.html

`scripts/convert.py` fills these tokens; an inline conversion does the same by hand.

| Placeholder | Replaced with |
|---|---|
| `{{TITLE}}` | Page/spec title (also used in `<title>`). |
| `{{META_STRIP}}` | The metadata strip `<div>`, or empty string if no frontmatter. |
| `{{TOC}}` | `<li>` entries for the sidebar, built from H2/H3. |
| `{{CONTENT}}` | The converted body HTML. |
| `{{SOURCE_NAME}}` | The source filename, shown in the footer. |
| `{{GEN_DATE}}` | The generation date. |
| `{{MERMAID_ASSETS}}` | The Mermaid CDN script + init + offline fallback — emitted only when the spec contains a diagram; otherwise an empty string. |

Keeping `{{MERMAID_ASSETS}}` empty when there are no diagrams means a diagram-free spec makes **zero** network requests.
