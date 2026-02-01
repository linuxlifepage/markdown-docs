# S4Core Docs

Static documentation site generator for **S4Core** — a high-performance,
S3-compatible object storage written in Rust.

The generator converts Markdown files into a fully styled static website with a
dark-themed design, collapsible sidebar navigation, breadcrumbs, section cards,
and a responsive layout.

## Project Structure

```
.
├── build.py            # Site generator script
├── config.py           # Site configuration (name, URLs, paths)
├── template.html       # Jinja2 HTML template
├── requirements.txt    # Python dependencies
├── static/
│   └── style.css       # Main stylesheet
├── docs/               # Markdown documentation source
│   ├── _index.md       # Landing page
│   ├── 01-getting-started/
│   ├── 02-architecture/
│   │   ├── _index.md
│   │   ├── high-level-design.md
│   │   └── img/        # Images for this section
│   └── 03-api-reference/
├── Dockerfile          # Multi-stage Docker build
├── docker-compose.yml  # Docker Compose configuration
├── nginx.conf          # Nginx server configuration
└── public/             # Generated output (git-ignored)
```

## Configuration

Edit `config.py` to customize:

```python
SITE_NAME = "Core Docs"           # Site title
SITE_URL = "https://s4core.com"   # Website link (header icon)
GITHUB_URL = "https://github.com/s4core/s4core"  # GitHub link (header icon)
```

## Quick Start (Local)

### Prerequisites

- Python 3.10+

### Setup

```bash
python -m venv venv
source venv/bin/activate      # Linux / macOS
# venv\Scripts\activate       # Windows
pip install -r requirements.txt
```

### Build

```bash
python build.py
```

The static site is generated in the `public/` directory.

### Preview

```bash
cd public && python -m http.server 8080
```

Open <http://localhost:8080> in your browser.

## Docker

The project includes a multi-stage `Dockerfile`:

1. **Builder stage** — installs Python dependencies and runs `build.py`.
2. **Runtime stage** — copies the generated site into an Nginx Alpine image.

### Build and Run with Docker Compose

```bash
docker compose up -d
```

The site will be available at <http://localhost:8080>.

To rebuild after documentation changes:

```bash
docker compose up -d --build
```

To stop:

```bash
docker compose down
```

### Build and Run with Docker (without Compose)

```bash
docker build -t s4core-docs .
docker run -d -p 8080:80 --name s4core-docs s4core-docs
```

## Features

- **Dark theme** — easy on the eyes
- **Responsive layout** — works on desktop and mobile
- **Sidebar navigation** — collapsible sections with active state
- **Table of contents** — right sidebar with h2/h3 headings (scroll tracking)
- **Search** — client-side full-text search
- **Syntax highlighting** — automatic code highlighting via highlight.js
- **Copy code button** — one-click code copying
- **Anchor links** — hover on headings to copy direct links
- **Prev/Next navigation** — sequential reading through pages
- **Breadcrumbs** — navigation path on each page
- **Section cards** — automatic cards on index pages

## Writing Documentation

Documentation lives in the `docs/` directory as Markdown files.

### Conventions

| Item | Rule |
|---|---|
| **Section directory** | Prefix with a number for ordering: `01-getting-started/` |
| **Section index** | Every directory should contain `_index.md` as its landing page |
| **Page title** | Use a single `# Heading` at the top of each file |
| **Code blocks** | Use fenced blocks with a language tag (` ```bash `, ` ```python `, etc.) |
| **Images** | Place in `img/` subdirectory, reference as `![alt](filename.png)` |

### How the Generator Works

1. `build.py` recursively scans `docs/` and builds a tree of sections and pages.
2. Each `_index.md` becomes `index.html` inside its directory; other `.md` files
   become `.html` files with matching names.
3. For every page, the script generates:
   - **Header tabs** from top-level sections.
   - **Sidebar navigation** with collapsible `<details>` elements; only the
     active section is expanded.
   - **Breadcrumbs** showing the path from root to the current page.
   - **Section cards** on index pages, with titles and descriptions pulled
     automatically from child pages.
4. Static assets from `static/` are copied to `public/`.

### Adding a New Section

```bash
mkdir docs/04-new-section
```

Create `docs/04-new-section/_index.md`:

```markdown
# New Section Title

Short description of this section.
```

Add pages inside the directory:

```markdown
# Page Title

Content goes here.
```

Run `python build.py` — the new section will appear in the header tabs, sidebar,
and as a card on the landing page.

### Adding Images

Place images in an `img/` subdirectory next to your Markdown files:

```
docs/02-architecture/
├── high-level-design.md
└── img/
    └── architecture.png
```

Reference them in Markdown without the `img/` prefix:

```markdown
![Architecture diagram](architecture.png)
```

The build script automatically copies images to the output directory.
