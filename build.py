"""
S4Core Documentation - Static Site Generator

Converts Markdown files from the ``docs/`` directory into a static HTML website
with a S4Core Docs-inspired dark-themed design.

Usage::

    python build.py
"""

import html
import json
import os
import re
import shutil
import unicodedata

import markdown
from jinja2 import Template

from config import (
    DOCS_DIR,
    GITHUB_URL,
    OUTPUT_DIR,
    SITE_NAME,
    SITE_URL,
    STATIC_DIR,
    TEMPLATE_FILE,
)

# ---------------------------------------------------------------------------
# Markdown helpers
# ---------------------------------------------------------------------------


def extract_title(md_content: str, filename: str) -> str:
    """Return the first H1 heading from *md_content*, falling back to *filename*."""
    for line in md_content.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return (
        filename.replace(".md", "").replace("_index", "Home").replace("-", " ").title()
    )


def extract_description(md_content: str) -> str:
    """Return the first plain-text paragraph from *md_content*.

    Used to populate short descriptions on section-index cards.
    Headings, blank lines, and fenced-code blocks are skipped.
    """
    lines: list[str] = []
    inside_code_block = False

    for raw_line in md_content.splitlines():
        line = raw_line.strip()

        # Toggle fenced-code tracking
        if line.startswith("```"):
            inside_code_block = not inside_code_block
            continue
        if inside_code_block:
            continue

        # Skip headings
        if line.startswith("#"):
            if lines:
                break
            continue

        # A blank line ends the current paragraph
        if not line:
            if lines:
                break
            continue

        lines.append(line)

    return " ".join(lines)


def strip_first_heading(md_content: str) -> str:
    """Remove the first H1 line so the template can render the title separately."""
    result: list[str] = []
    found = False
    for line in md_content.splitlines():
        if not found and line.startswith("# "):
            found = True
            continue
        result.append(line)
    return "\n".join(result)


def sanitize_description(text: str) -> str:
    """Strip inline Markdown formatting and HTML-escape a plain-text description."""
    text = re.sub(r"`([^`]*)`", r"\1", text)  # inline code
    text = re.sub(r"\*\*([^*]*)\*\*", r"\1", text)  # bold
    text = re.sub(r"\*([^*]*)\*", r"\1", text)  # italic
    return html.escape(text)


def _toc_slugify(value: str, separator: str = "-") -> str:
    """Unicode-aware slugify for heading IDs (supports Cyrillic)."""
    value = unicodedata.normalize("NFKC", value)
    value = re.sub(r"[^\w\s-]", "", value)
    value = value.strip().lower()
    return re.sub(r"[-\s]+", separator, value)


def render_markdown(text: str) -> tuple[str, str]:
    """Convert Markdown *text* to HTML with common extensions enabled.

    Returns ``(content_html, toc_html)``.
    """
    md = markdown.Markdown(
        extensions=["fenced_code", "tables", "toc"],
        extension_configs={"toc": {"toc_depth": "2-3", "slugify": _toc_slugify}},
    )
    content_html = md.convert(text)
    toc_html = md.toc if md.toc_tokens else ""
    return content_html, toc_html


def strip_markdown(text: str) -> str:
    """Convert Markdown *text* to plain text for search indexing."""
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"\*\*([^*]*)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]*)\*", r"\1", text)
    text = re.sub(r"__([^_]*)__", r"\1", text)
    text = re.sub(r"_([^_]*)_", r"\1", text)
    text = re.sub(r"^[-*_]{3,}\s*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{2,}", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def generate_search_index(structure: list[dict]) -> list[dict]:
    """Build a search index from the site structure for client-side search."""
    index: list[dict] = []

    def _collect(nodes: list[dict]) -> None:
        for node in nodes:
            if node["type"] == "file":
                with open(node["src_path"], encoding="utf-8") as fh:
                    raw = fh.read()
                index.append(
                    {
                        "title": node["title"],
                        "url": "/" + node["url"],
                        "description": node.get("description", ""),
                        "content": strip_markdown(raw),
                    }
                )
            elif node["type"] == "dir":
                _collect(node["children"])

    _collect(structure)
    return index


# ---------------------------------------------------------------------------
# Site-structure tree
# ---------------------------------------------------------------------------


def build_structure(root_dir: str) -> list[dict]:
    """Recursively scan *root_dir* and return a tree of pages and sections.

    Each node is a ``dict`` with the following keys:

    - ``type``  -- ``"file"`` or ``"dir"``
    - ``title`` -- human-readable name
    - ``url``   -- output path relative to *OUTPUT_DIR*  (files only)
    - ``src_path``    -- source ``.md`` path           (files only)
    - ``description`` -- first paragraph text           (files only)
    - ``children``    -- nested list of nodes           (dirs only)
    """
    try:
        entries = sorted(os.listdir(root_dir))
    except FileNotFoundError:
        print(f"Error: directory '{root_dir}' not found.")
        return []

    files = [
        e
        for e in entries
        if e.endswith(".md") and os.path.isfile(os.path.join(root_dir, e))
    ]
    dirs = [e for e in entries if os.path.isdir(os.path.join(root_dir, e))]

    # Ensure _index.md is always processed first
    if "_index.md" in files:
        files.remove("_index.md")
        files.insert(0, "_index.md")

    nodes: list[dict] = []

    # -- Files ---------------------------------------------------------------
    for fname in files:
        fpath = os.path.join(root_dir, fname)
        with open(fpath, encoding="utf-8") as fh:
            content = fh.read()

        rel = os.path.relpath(fpath, DOCS_DIR).replace("\\", "/")
        url = rel.replace("_index.md", "index.html").replace(".md", ".html")

        nodes.append(
            {
                "type": "file",
                "title": extract_title(content, fname),
                "src_path": fpath,
                "url": url,
                "description": extract_description(content),
            }
        )

    # -- Directories ---------------------------------------------------------
    for dname in dirs:
        dpath = os.path.join(root_dir, dname)
        children = build_structure(dpath)

        # Derive section title from _index.md when available
        index_path = os.path.join(dpath, "_index.md")
        if os.path.exists(index_path):
            with open(index_path, encoding="utf-8") as fh:
                section_title = extract_title(fh.read(), dname)
        else:
            section_title = dname.lstrip("0123456789-").replace("-", " ").title()

        # Resolve the URL for the section's landing page: prefer an index,
        # otherwise fall back to the first file in the directory.
        section_url = next(
            (
                c["url"]
                for c in children
                if c["type"] == "file" and c["url"].endswith("index.html")
            ),
            next((c["url"] for c in children if c["type"] == "file"), ""),
        )

        nodes.append(
            {
                "type": "dir",
                "title": section_title,
                "url": section_url,
                "children": children,
            }
        )

    return nodes


# ---------------------------------------------------------------------------
# HTML generators
# ---------------------------------------------------------------------------


def _is_active_trail(node: dict, current_url: str) -> bool:
    """Return ``True`` if *node* or any descendant matches *current_url*."""
    if node["type"] == "file":
        return node["url"] == current_url
    return any(_is_active_trail(c, current_url) for c in node.get("children", []))


def generate_nav(structure: list[dict], current_url: str) -> str:
    """Return sidebar-navigation HTML, highlighting *current_url*.

    Index pages inside sections are suppressed because their section header
    already links to them.
    """
    parts: list[str] = []

    for node in structure:
        if node["type"] == "file":
            # Hide section-index pages (the section header links there)
            if node["url"].endswith("index.html"):
                continue

            active = " active" if node["url"] == current_url else ""
            parts.append(
                f'<div class="nav-item">'
                f'<a href="/{node["url"]}" class="nav-link{active}">'
                f"{node['title']}</a></div>"
            )

        elif node["type"] == "dir":
            is_open = _is_active_trail(node, current_url)
            open_attr = " open" if is_open else ""
            trail_cls = " active-trail" if is_open else ""

            # Build the section header (link or plain label)
            if node["url"]:
                active = " active" if node["url"] == current_url else ""
                header = (
                    f'<a href="/{node["url"]}" '
                    f'class="nav-link section-link{trail_cls}{active}">'
                    f"{node['title']}</a>"
                )
            else:
                header = f'<span class="nav-label">{node["title"]}</span>'

            chevron = (
                '<svg class="chevron" width="16" height="16" '
                'viewBox="0 0 16 16" fill="none">'
                '<path d="M6.75 4.75L10 8L6.75 11.25" stroke="currentColor" '
                'stroke-width="1.5" stroke-linecap="round" '
                'stroke-linejoin="round"/></svg>'
            )

            # Check for visible children (non-index files or sub-dirs)
            visible = [
                c
                for c in node["children"]
                if c["type"] == "dir" or not c["url"].endswith("index.html")
            ]

            if visible:
                children_html = generate_nav(node["children"], current_url)
                parts.append(
                    f'<details class="nav-section"{open_attr}>'
                    f"<summary>{header}{chevron}</summary>"
                    f'<div class="nav-children">{children_html}</div>'
                    f"</details>"
                )
            else:
                # No expandable children -- render as a plain link
                if node["url"]:
                    active = " active" if node["url"] == current_url else ""
                    parts.append(
                        f'<div class="nav-item">'
                        f'<a href="/{node["url"]}" class="nav-link{active}">'
                        f"{node['title']}</a></div>"
                    )

    return "".join(parts)


def generate_tabs(structure: list[dict], current_url: str) -> str:
    """Return ``<li>`` items for the header section-tabs."""
    items: list[str] = []
    for node in structure:
        if node["type"] != "dir":
            continue
        cls = ' class="active"' if _is_active_trail(node, current_url) else ""
        items.append(f'<li><a href="/{node["url"]}"{cls}>{node["title"]}</a></li>')
    return "".join(items)


def generate_breadcrumbs(current_url: str, structure: list[dict]) -> str:
    """Return breadcrumb ``<ol>`` HTML for the page at *current_url*."""

    # Root index gets a single, non-linked breadcrumb
    if current_url == "index.html":
        return (
            '<ol class="breadcrumb-list">'
            f'<li class="breadcrumb-item current" aria-current="page">'
            f"<span>{SITE_NAME}</span></li></ol>"
        )

    def _find_trail(
        nodes: list[dict], target: str, trail: list[dict]
    ) -> list[dict] | None:
        """Depth-first search for *target*, accumulating parent nodes."""
        for node in nodes:
            if node["type"] == "file" and node["url"] == target:
                return trail + [node]
            if node["type"] == "dir":
                result = _find_trail(node["children"], target, trail + [node])
                if result:
                    return result
        return None

    trail = _find_trail(structure, current_url, [])
    if not trail:
        return ""

    # De-duplicate when a dir and its index file resolve to the same URL
    if (
        len(trail) >= 2
        and trail[-1]["type"] == "file"
        and trail[-2]["type"] == "dir"
        and trail[-2].get("url") == trail[-1]["url"]
    ):
        trail = trail[:-1]

    # Build the crumb list, always starting with the site root
    crumbs = [f'<li class="breadcrumb-item"><a href="/index.html">{SITE_NAME}</a></li>']

    for i, node in enumerate(trail):
        title = node["title"]
        url = node.get("url", "")

        if i == len(trail) - 1:
            crumbs.append(
                f'<li class="breadcrumb-item current" aria-current="page">'
                f"<span>{title}</span></li>"
            )
        else:
            crumbs.append(
                f'<li class="breadcrumb-item"><a href="/{url}">{title}</a></li>'
            )

    return f'<ol class="breadcrumb-list">{"".join(crumbs)}</ol>'


def generate_cards(current_url: str, structure: list[dict]) -> str:
    """Return a card-grid ``<div>`` for child items of the current index page.

    Only produces output when *current_url* points to a section index
    (``_index.md`` -> ``index.html``).
    """
    if not current_url.endswith("index.html"):
        return ""

    def _find_siblings(nodes: list[dict], target: str) -> list[dict] | None:
        for node in nodes:
            if node["type"] == "dir":
                for child in node["children"]:
                    if child["type"] == "file" and child["url"] == target:
                        return [c for c in node["children"] if c["url"] != target]
                result = _find_siblings(node["children"], target)
                if result is not None:
                    return result
        return None

    # Root index -> top-level directories
    if current_url == "index.html":
        children = [n for n in structure if n["type"] == "dir"]
    else:
        children = _find_siblings(structure, current_url)

    if not children:
        return ""

    cards: list[str] = []
    for child in children:
        if child["type"] == "dir":
            url = child["url"]
            title = child["title"]
            # Pull description from the section's index page
            desc = next(
                (
                    c["description"]
                    for c in child["children"]
                    if c["type"] == "file" and c["url"].endswith("index.html")
                ),
                "",
            )
        elif child["type"] == "file":
            url = child["url"]
            title = child["title"]
            desc = child.get("description", "")
        else:
            continue

        if not url:
            continue

        safe_desc = sanitize_description(desc)
        cards.append(
            f'<a href="/{url}" class="card">'
            f'<div class="card-title">{html.escape(title)}</div>'
            f'<div class="card-text">{safe_desc}</div></a>'
        )

    return f'<div class="cards-grid">{"".join(cards)}</div>' if cards else ""


# ---------------------------------------------------------------------------
# Page generation
# ---------------------------------------------------------------------------


def flatten_pages(structure: list[dict]) -> list[dict]:
    """Return a flat list of all file nodes in reading order."""
    pages: list[dict] = []
    for node in structure:
        if node["type"] == "file":
            pages.append(node)
        elif node["type"] == "dir":
            pages.extend(flatten_pages(node["children"]))
    return pages


def generate_pages(
    structure: list[dict], full_structure: list[dict], template: Template, pages_list: list[dict]
) -> None:
    """Walk *structure*, render every page, and write HTML to *OUTPUT_DIR*."""
    for node in structure:
        if node["type"] == "file":
            with open(node["src_path"], encoding="utf-8") as fh:
                raw = fh.read()

            body_html, toc_html = render_markdown(strip_first_heading(raw))

            # Find prev/next pages
            try:
                idx = next(i for i, p in enumerate(pages_list) if p["url"] == node["url"])
            except StopIteration:
                idx = -1

            prev_page = pages_list[idx - 1] if idx > 0 else None
            next_page = pages_list[idx + 1] if idx < len(pages_list) - 1 else None

            html = template.render(
                site_name=SITE_NAME,
                site_url=SITE_URL,
                github_url=GITHUB_URL,
                title=node["title"],
                content=body_html,
                toc=toc_html,
                navigation=generate_nav(full_structure, node["url"]),
                breadcrumbs=generate_breadcrumbs(node["url"], full_structure),
                children_cards=generate_cards(node["url"], full_structure),
                tabs=generate_tabs(full_structure, node["url"]),
                prev_page=prev_page,
                next_page=next_page,
            )

            out_path = os.path.join(OUTPUT_DIR, node["url"])
            os.makedirs(os.path.dirname(out_path) or OUTPUT_DIR, exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as fh:
                fh.write(html)

        elif node["type"] == "dir":
            generate_pages(node["children"], full_structure, template, pages_list)


# ---------------------------------------------------------------------------
# Static assets
# ---------------------------------------------------------------------------


def copy_static_assets() -> None:
    """Copy every file and directory from *STATIC_DIR* into *OUTPUT_DIR*."""
    if not os.path.isdir(STATIC_DIR):
        return
    for entry in os.listdir(STATIC_DIR):
        src = os.path.join(STATIC_DIR, entry)
        dst = os.path.join(OUTPUT_DIR, entry)
        if os.path.isfile(src):
            shutil.copy2(src, dst)
        elif os.path.isdir(src):
            shutil.copytree(src, dst, dirs_exist_ok=True)


def copy_doc_images() -> None:
    """Copy images from 'img' directories in docs to corresponding output directories."""
    for root, dirs, _files in os.walk(DOCS_DIR):
        if "img" in dirs:
            img_src = os.path.join(root, "img")
            # Calculate relative path from DOCS_DIR
            rel_path = os.path.relpath(root, DOCS_DIR)
            if rel_path == ".":
                img_dst = OUTPUT_DIR
            else:
                img_dst = os.path.join(OUTPUT_DIR, rel_path)

            # Copy all files from img/ to the output directory (same level as HTML)
            os.makedirs(img_dst, exist_ok=True)
            for img_file in os.listdir(img_src):
                src_file = os.path.join(img_src, img_file)
                dst_file = os.path.join(img_dst, img_file)
                if os.path.isfile(src_file):
                    shutil.copy2(src_file, dst_file)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    """Build the static documentation site."""
    # Clean and recreate the output directory
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    os.makedirs(OUTPUT_DIR)

    # Load the Jinja2 template
    with open(TEMPLATE_FILE, encoding="utf-8") as fh:
        template = Template(fh.read())

    # Build the document tree
    print("Scanning documentation...")
    structure = build_structure(DOCS_DIR)

    # Build flat pages list for prev/next navigation
    pages_list = flatten_pages(structure)

    # Render every page
    print("Generating pages...")
    generate_pages(structure, structure, template, pages_list)

    # Build search index
    print("Building search index...")
    search_data = generate_search_index(structure)
    with open(os.path.join(OUTPUT_DIR, "search-index.json"), "w", encoding="utf-8") as fh:
        json.dump(search_data, fh, ensure_ascii=False)

    # Copy CSS and other static files
    print("Copying static assets...")
    copy_static_assets()

    # Copy images from docs
    print("Copying documentation images...")
    copy_doc_images()

    print(f"Done! Site generated in ./{OUTPUT_DIR}")


if __name__ == "__main__":
    main()
