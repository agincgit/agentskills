#!/usr/bin/env python3
"""spec-md-to-html -- convert a spec-subset Markdown file into a single,
self-contained, interactive HTML page.

Standard library only. Python 3.8+. Zero pip installs.

Usage:
    python3 convert.py spec.md                 # -> spec.html beside the source
    python3 convert.py specs/                  # batch, recurses into the folder
    python3 convert.py a.md b.md --out build/  # collect output in build/
    python3 convert.py spec.md --stdout        # print HTML, write nothing

The Markdown source is NEVER modified or deleted -- the .html is written
alongside it (or into --out). See ../references/conversion-rules.md for the
authoritative element mapping this script implements.
"""

import argparse
import datetime
import html
import re
import sys
from pathlib import Path

# --------------------------------------------------------------------------
# Template
# --------------------------------------------------------------------------
# The page shell lives in ../templates/spec.html (single source of truth).
# A skill always ships as an intact directory, so resolving it relative to
# this script is portable -- it is not a sandbox-layout assumption.

def load_template():
    here = Path(__file__).resolve().parent
    tpl = here.parent / "templates" / "spec.html"
    if not tpl.is_file():
        raise SystemExit(
            "error: page template not found at %s\n"
            "convert.py expects the skill's templates/spec.html alongside it." % tpl)
    text = tpl.read_text(encoding="utf-8")
    # Drop the leading authoring comment: it documents the placeholder tokens
    # and must never survive into a generated page (nor be token-substituted).
    return re.sub(r"<!--.*?-->", "", text, count=1, flags=re.S).lstrip("\n")


MERMAID_ASSETS = """<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
<script>
(function () {
  if (window.mermaid) {
    var dark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    mermaid.initialize({ startOnLoad: true, theme: dark ? "dark" : "default", securityLevel: "strict" });
  } else {
    // CDN blocked or offline -- degrade each diagram to its source text.
    document.querySelectorAll("div.mermaid").forEach(function (d) {
      var pre = document.createElement("pre");
      pre.className = "unconverted";
      var code = document.createElement("code");
      code.textContent = d.textContent;
      pre.appendChild(code);
      d.parentNode.replaceChild(pre, d);
    });
  }
})();
</script>"""

# --------------------------------------------------------------------------
# Regexes
# --------------------------------------------------------------------------
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([^\s`~]*)\s*$")
HR_RE = re.compile(r"^\s{0,3}([-*_])(\s*\1){2,}\s*$")
LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
TASK_RE = re.compile(r"^\[([ xX])\]\s+(.*)$")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{1,}:?\s*(\|\s*:?-{1,}:?\s*)+\|?\s*$")
FM_KEY_RE = re.compile(r"^\s*([A-Za-z][A-Za-z0-9 _-]*?)\s*:\s*(.*)$")
REQ_ID_RE = re.compile(r"\b((?:REQ|FR|NFR|US|AC)-\d+(?:\.\d+)*)\b")


# --------------------------------------------------------------------------
# Inline rendering
# --------------------------------------------------------------------------
def strip_inline_markdown(text):
    """Plain text for slugs and the TOC -- formatting markers removed."""
    text = re.sub(r"`+", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*_~]", "", text)
    return text.strip()


def render_inline(text):
    """Convert inline Markdown in `text` to HTML, escaping as it goes."""
    # 1. Protect inline code spans.
    codes = []

    def stash(m):
        codes.append(html.escape(m.group(2)))
        return "\x00C%d\x00" % (len(codes) - 1)

    text = re.sub(r"(`+)(.+?)\1", stash, text)

    # 2. Escape HTML-significant characters in the remaining text.
    text = html.escape(text, quote=False)

    # 3. Links: [label](url "title")
    def link(m):
        label, url, title = m.group(1), m.group(2), m.group(3)
        attr = url.replace('"', "&quot;")
        extra = ' target="_blank" rel="noopener"' if re.match(r"https?://", url) else ""
        if title:
            extra += ' title="%s"' % title.replace('"', "&quot;")
        return '<a href="%s"%s>%s</a>' % (attr, extra, label)

    text = re.sub(r'\[([^\]]+)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)', link, text)

    # 4. Emphasis and strikethrough.
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"__(.+?)__", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*\n]+?)\*", r"<em>\1</em>", text)
    text = re.sub(r"(?<!\w)_([^_\n]+?)_(?!\w)", r"<em>\1</em>", text)
    text = re.sub(r"~~(.+?)~~", r"<del>\1</del>", text)

    # 5. Autolink bare URLs not already inside an attribute.
    def autolink(m):
        u = m.group(1)
        return '<a href="%s" target="_blank" rel="noopener">%s</a>' % (
            u.replace('"', "&quot;"), u)

    text = re.sub(r'(?<![">\w/])(https?://[^\s<)]+)', autolink, text)

    # 6. Requirement IDs.
    text = REQ_ID_RE.sub(r'<span class="req-id">\1</span>', text)

    # 7. Restore code spans.
    text = re.sub(r"\x00C(\d+)\x00", lambda m: "<code>%s</code>" % codes[int(m.group(1))], text)
    return text


# --------------------------------------------------------------------------
# Slugs
# --------------------------------------------------------------------------
def slugify(text):
    text = strip_inline_markdown(text).lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text).strip("-")
    return text or "section"


def unique_slug(base, used):
    if base not in used:
        used[base] = 1
        return base
    used[base] += 1
    return "%s-%d" % (base, used[base])


# --------------------------------------------------------------------------
# Block-level helpers
# --------------------------------------------------------------------------
def parse_frontmatter(lines):
    """Return (metadata_dict, index_where_body_starts)."""
    if lines and lines[0].strip() == "---":
        for j in range(1, len(lines)):
            if lines[j].strip() == "---":
                meta = {}
                for k in range(1, j):
                    m = FM_KEY_RE.match(lines[k])
                    if m:
                        meta[m.group(1).strip().lower()] = m.group(2).strip()
                return meta, j + 1
    return {}, 0


def split_table_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    # Split on pipes that are not backslash-escaped, then unescape "\|".
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]


def parse_aligns(sep_line):
    aligns = []
    for c in split_table_row(sep_line):
        c = c.strip()
        left, right = c.startswith(":"), c.endswith(":")
        aligns.append("center" if left and right else
                      "right" if right else
                      "left" if left else "")
    return aligns


def render_table(header, aligns, rows):
    def cell(tag, text, align):
        style = ' style="text-align:%s"' % align if align else ""
        return "<%s%s>%s</%s>" % (tag, style, render_inline(text), tag)

    out = ["<table>", "<thead><tr>"]
    for i, h in enumerate(header):
        out.append(cell("th", h, aligns[i] if i < len(aligns) else ""))
    out.append("</tr></thead>")
    if rows:
        out.append("<tbody>")
        for r in rows:
            out.append("<tr>")
            for i in range(len(header)):
                out.append(cell("td", r[i] if i < len(r) else "",
                                aligns[i] if i < len(aligns) else ""))
            out.append("</tr>")
        out.append("</tbody>")
    out.append("</table>")
    return "".join(out)


def render_blockquote(inner_lines):
    text = "\n".join(inner_lines)
    low = strip_inline_markdown(text).lstrip().lower()
    cls = ' class="warning"' if low.startswith(("warning", "caution", "danger")) else ""
    paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    body = "".join("<p>%s</p>" % render_inline(p.replace("\n", " ").strip()) for p in paras)
    return "<blockquote%s>%s</blockquote>" % (cls, body or "")


def normalize_indents(items):
    """Collapse raw indentation widths to consecutive 0,1,2,... levels."""
    distinct = sorted(set(it["indent"] for it in items))
    level = {}
    for idx, val in enumerate(distinct):
        level[val] = 0 if idx == 0 else level[distinct[idx - 1]] + 1
    for it in items:
        it["indent"] = level[it["indent"]]


def build_list(items, i, task_counter):
    """Recursively build nested <ul>/<ol> HTML. Returns (html, next_index)."""
    base = items[i]["indent"]
    ordered = items[i]["ordered"]
    is_task = items[i]["task"] is not None
    parts = []
    while i < len(items) and items[i]["indent"] >= base:
        it = items[i]
        i += 1
        inner = render_inline(it["text"])
        nested = ""
        if i < len(items) and items[i]["indent"] > base:
            nested, i = build_list(items, i, task_counter)
        if it["task"] is not None:
            task_counter[0] += 1
            tid = "%s-%d" % (slugify(it["text"])[:32] or "task", task_counter[0])
            checked = " checked" if it["task"] else ""
            parts.append(
                '<li class="task"><input type="checkbox" data-task-id="%s"%s>'
                "<span>%s</span>%s</li>" % (html.escape(tid, quote=True), checked, inner, nested))
        else:
            parts.append("<li>%s%s</li>" % (inner, nested))
    tag = "ol" if ordered else "ul"
    cls = ' class="task-list"' if is_task else ""
    return "<%s%s>%s</%s>" % (tag, cls, "".join(parts), tag), i


# --------------------------------------------------------------------------
# Block parser
# --------------------------------------------------------------------------
def parse_blocks(lines):
    """Tokenize body lines into a flat list of blocks.

    Each block is either:
      ("heading", level, slug, html_text, plain_text)
      ("html", html_string)
    """
    blocks = []
    used_slugs = {}
    task_counter = [0]
    i, n = 0, len(lines)

    def is_block_start(idx):
        ln = lines[idx]
        return bool(
            HEADING_RE.match(ln) or FENCE_RE.match(ln) or HR_RE.match(ln)
            or LIST_RE.match(ln) or ln.lstrip().startswith(">")
            or ("|" in ln and idx + 1 < n and TABLE_SEP_RE.match(lines[idx + 1])))

    while i < n:
        line = lines[i]

        if not line.strip():
            i += 1
            continue

        # Heading
        m = HEADING_RE.match(line)
        if m:
            level = len(m.group(1))
            raw = m.group(2).strip()
            slug = unique_slug(slugify(raw), used_slugs)
            blocks.append(("heading", level, slug, render_inline(raw),
                           strip_inline_markdown(raw)))
            i += 1
            continue

        # Fenced code / Mermaid
        m = FENCE_RE.match(line)
        if m:
            fence_char, fence_len = m.group(2)[0], len(m.group(2))
            lang = m.group(3).lower()
            close_re = re.compile(r"^\s*" + re.escape(fence_char) + "{%d,}\\s*$" % fence_len)
            buf, i = [], i + 1
            while i < n and not close_re.match(lines[i]):
                buf.append(lines[i])
                i += 1
            if i < n:
                i += 1  # consume closing fence
            code = "\n".join(buf)
            if lang == "mermaid":
                blocks.append(("html", '<div class="mermaid">%s</div>' % html.escape(code)))
            else:
                cls = ' class="language-%s"' % html.escape(lang, quote=True) if lang else ""
                blocks.append(("html", "<pre><code%s>%s</code></pre>" % (cls, html.escape(code))))
            continue

        # Horizontal rule (checked before lists: "* * *" also matches LIST_RE)
        if HR_RE.match(line):
            blocks.append(("html", "<hr>"))
            i += 1
            continue

        # Table
        if "|" in line and i + 1 < n and TABLE_SEP_RE.match(lines[i + 1]):
            header = split_table_row(line)
            aligns = parse_aligns(lines[i + 1])
            i += 2
            rows = []
            while i < n and lines[i].strip() and "|" in lines[i] and not is_block_start(i):
                rows.append(split_table_row(lines[i]))
                i += 1
            blocks.append(("html", render_table(header, aligns, rows)))
            continue

        # Blockquote
        if line.lstrip().startswith(">"):
            buf = []
            while i < n and lines[i].lstrip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            blocks.append(("html", render_blockquote(buf)))
            continue

        # List (ordered, unordered, or task list)
        if LIST_RE.match(line):
            items = []
            while i < n:
                lm = LIST_RE.match(lines[i])
                if lm:
                    indent = len(lm.group(1).expandtabs(4))
                    marker = lm.group(2)
                    rest = lm.group(3)
                    tm = TASK_RE.match(rest)
                    task = None
                    if tm:
                        task = tm.group(1).lower() == "x"
                        rest = tm.group(2)
                    items.append({"indent": indent,
                                  "ordered": marker[0] not in "-*+",
                                  "task": task, "text": rest})
                    i += 1
                elif not lines[i].strip():
                    if i + 1 < n and LIST_RE.match(lines[i + 1]):
                        i += 1  # blank line inside a loose list
                    else:
                        break
                elif lines[i].startswith((" ", "\t")) and items:
                    items[-1]["text"] += " " + lines[i].strip()  # wrapped line
                    i += 1
                else:
                    break
            normalize_indents(items)
            html_str, _ = build_list(items, 0, task_counter)
            blocks.append(("html", html_str))
            continue

        # Paragraph
        buf = []
        while i < n and lines[i].strip() and not is_block_start(i):
            buf.append(lines[i].strip())
            i += 1
        if buf:
            blocks.append(("html", "<p>%s</p>" % render_inline(" ".join(buf))))
        else:
            i += 1  # safety: never spin on an unconsumed line

    return blocks


# --------------------------------------------------------------------------
# Assembly
# --------------------------------------------------------------------------
def assemble(blocks, frontmatter_title):
    """Return (title, toc_html, content_html)."""
    title = frontmatter_title

    # Promote a leading H1 to the page title (avoid showing it twice).
    if blocks and blocks[0][0] == "heading" and blocks[0][1] == 1:
        if not title:
            title = blocks[0][4]
        blocks = blocks[1:]
    if not title:
        for idx, b in enumerate(blocks):
            if b[0] == "heading" and b[1] == 1:
                title = b[4]
                blocks = blocks[:idx] + blocks[idx + 1:]
                break

    toc, content = [], []
    section_open = [False]

    def close_section():
        if section_open[0]:
            content.append("</div></details>")
            section_open[0] = False

    for b in blocks:
        if b[0] == "heading":
            level, slug, html_text, plain = b[1], b[2], b[3], b[4]
            if level == 1:
                close_section()
                content.append('<h1 id="%s">%s</h1>' % (slug, html_text))
            elif level == 2:
                close_section()
                toc.append('      <li class="lvl-2"><a href="#%s">%s</a></li>'
                           % (slug, html.escape(plain)))
                content.append(
                    '<details class="section" open><summary>'
                    '<h2 id="%s">%s</h2></summary><div class="section-body">'
                    % (slug, html_text))
                section_open[0] = True
            elif level == 3:
                toc.append('      <li class="lvl-3"><a href="#%s">%s</a></li>'
                           % (slug, html.escape(plain)))
                content.append('<h3 id="%s">%s</h3>' % (slug, html_text))
            else:
                content.append("<h%d id=\"%s\">%s</h%d>" % (level, slug, html_text, level))
        else:
            content.append(b[1])
    close_section()

    return title, "\n".join(toc), "\n".join(content)


def render_meta(meta):
    """Build the metadata strip; empty string when there is nothing to show."""
    labels = {"status": "Status", "version": "Version", "author": "Author",
              "reviewers": "Reviewers", "updated": "Updated",
              "last updated": "Updated", "date": "Date"}
    order = ["status", "version", "author", "reviewers", "updated", "last updated", "date"]
    spans, seen = [], set()
    for k in order:
        if meta.get(k) and k not in seen:
            seen.add(k)
            spans.append("<span><b>%s</b> %s</span>"
                         % (labels[k], html.escape(meta[k])))
    for k, v in meta.items():
        if k == "title" or k in seen or not v:
            continue
        spans.append("<span><b>%s</b> %s</span>"
                     % (html.escape(k.title()), html.escape(v)))
    return '<div class="meta">%s</div>' % "".join(spans) if spans else ""


# --------------------------------------------------------------------------
# Top-level conversion
# --------------------------------------------------------------------------
def convert(md_text, source_name, template):
    lines = md_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    meta, body_start = parse_frontmatter(lines)
    blocks = parse_blocks(lines[body_start:])
    title, toc_html, content_html = assemble(blocks, meta.get("title"))

    if not title:
        title = Path(source_name).stem.replace("-", " ").replace("_", " ").strip().title()
    if not toc_html.strip():
        toc_html = '      <li><a href="#">(no sections)</a></li>'

    has_mermaid = '<div class="mermaid"' in content_html

    page = template
    for token, value in (
        ("{{TITLE}}", html.escape(title)),
        ("{{GEN_DATE}}", datetime.date.today().isoformat()),
        ("{{SOURCE_NAME}}", html.escape(source_name)),
        ("{{MERMAID_ASSETS}}", MERMAID_ASSETS if has_mermaid else ""),
        ("{{TOC}}", toc_html),
        ("{{META_STRIP}}", render_meta(meta)),
        ("{{CONTENT}}", content_html),
    ):
        page = page.replace(token, value)
    return page


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def iter_md_files(path):
    p = Path(path)
    if p.is_dir():
        return sorted(q for q in p.rglob("*.md") if q.is_file())
    if p.is_file():
        return [p]
    return []


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Convert spec-subset Markdown into a single interactive HTML page.",
        epilog="The Markdown source is never modified or deleted.")
    ap.add_argument("paths", nargs="+", help="Markdown file(s) or folder(s).")
    ap.add_argument("--out", metavar="DIR",
                    help="Write .html into DIR instead of beside each source.")
    ap.add_argument("--stdout", action="store_true",
                    help="Print HTML to stdout, write no file (one input only).")
    args = ap.parse_args(argv)

    template = load_template()

    files = []
    for path in args.paths:
        found = iter_md_files(path)
        if not found:
            print("warning: no .md files found at %s" % path, file=sys.stderr)
        files.extend(found)
    if not files:
        print("error: nothing to convert", file=sys.stderr)
        return 1

    if args.stdout:
        if len(files) != 1:
            print("error: --stdout requires exactly one input file", file=sys.stderr)
            return 1
        src = files[0]
        sys.stdout.write(convert(src.read_text(encoding="utf-8"), src.name, template))
        return 0

    out_dir = Path(args.out) if args.out else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    count = 0
    for src in files:
        try:
            md = src.read_text(encoding="utf-8")
        except Exception as exc:  # noqa: BLE001
            print("error: cannot read %s: %s" % (src, exc), file=sys.stderr)
            continue
        dest = (out_dir / (src.stem + ".html")) if out_dir else src.with_suffix(".html")
        dest.write_text(convert(md, src.name, template), encoding="utf-8")
        print("converted: %s -> %s" % (src, dest))
        count += 1

    print("done: %d file(s) converted; Markdown sources untouched." % count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
