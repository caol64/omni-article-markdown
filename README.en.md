<div align="center">
  <img src="https://raw.githubusercontent.com/caol64/omni-article-markdown/main/data/logo-192.png" alt="Omni logo" width="128" />
  <h1>Omni · Omni Article Markdown</h1>
  <p>Turn any web article into clean Markdown, ready to feed straight to your AI agent.</p>

  <p>
    <a href="https://pypi.org/project/omni-article-markdown/"><img src="https://img.shields.io/pypi/v/omni-article-markdown" alt="PyPI" /></a>
    <img src="https://img.shields.io/pypi/pyversions/omni-article-markdown" alt="Python" />
    <a href="LICENSE"><img src="https://img.shields.io/github/license/caol64/omni-article-markdown" alt="License" /></a>
    <a href="https://pepy.tech/projects/omni-article-markdown"><img src="https://static.pepy.tech/personalized-badge/omni-article-markdown?period=total&units=INTERNATIONAL_SYSTEM&left_color=GRAY&right_color=GREEN&left_text=downloads" alt="PyPI Downloads" /></a>
    <a href="https://hub.docker.com/r/caol64/omnimd"><img src="https://img.shields.io/docker/pulls/caol64/omnimd" alt="Docker Pulls" /></a>
    <a href="https://github.com/caol64/omni-article-markdown"><img src="https://img.shields.io/github/stars/caol64/omni-article-markdown?style=social" alt="Stars" /></a>
  </p>
</div>

<p align="center">
  <a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a>
</p>

---

## Table of Contents

- [Why Agents Need Omni](#why-agents-need-omni)
- [Overview](#overview)
- [Features](#features)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [Agent Integration](#agent-integration)
- [Architecture](#architecture)
- [Supported Sites](#supported-sites)
- [Contributing](#contributing)
- [Sponsor](#sponsor)
- [License](#license)

---

## Why Agents Need Omni

Reading web pages is a high-frequency step in any AI agent workflow, yet the two common approaches both fall short:

- **Local tools (`curl`, `requests`, …)**: you get the raw page — a mix of HTML tags, ads, scripts, and styling noise that is hard to consume directly;
- **Built-in fetchers (`web_fetch` and friends)**: these usually run in the cloud and are metered by time or call volume, so costs add up quickly at scale.

Omni runs the whole pipeline — **crawl → main-content extraction → Markdown conversion** — locally on your machine, closing that gap:

| | Local tools (`curl`) | Client `web_fetch` | Omni |
| --- | --- | --- | --- |
| Output | Noisy raw HTML | Body text (client-dependent) | **Clean Markdown** |
| Where it runs | Local | Cloud | **Local** |
| Cost | Free | Metered | **Free** |

- **Runs locally, free**: no third-party cloud proxy, no fees for `fetch_api`-style web-reading APIs;
- **Output is ready to use**: navigation, ads, and related-content noise are stripped, leaving structured Markdown you can feed straight to an agent;
- **Built for bulk scraping**: running locally means no per-call metering, so large-scale, batched scraping adds no extra cost.

## Overview

Websites differ wildly in design, and their HTML structures are even more varied. Automatically extracting the main content — and normalizing it to Markdown — without losing precision is hard. Omni's approach: **adapt site by site, then generalize gradually**, until it covers as many sites as possible.

This is where [Omni](https://yuzhi.tech/amarkdown) comes from — give it the URL of a blog post, news article, or technical doc, and get back a structured, denoised Markdown document.

## Features

- **Universal main-content extraction**: auto-detects the article body and removes navigation, ads, and recommendations
- **Rich element conversion**: headings, lists, tables, images, code blocks, and blockquotes all convert to proper Markdown
- **Math support**: KaTeX / LaTeX formulas on some pages convert to Markdown math syntax
- **Dynamic rendering & anti-bot**: for JS-rendered or bot-protected sites, a built-in browser fetches the full page
- **Flexible output**: print to `stdout` or save as a Markdown file
- **Agent integration**: ships as an MCP server, a declarative Skill, and a DSH plugin

See the full list of adapted sites in the [site compatibility list](docs/sites.md).

## Quick Start

Requires Python ≥ 3.12.

```sh
# pipx (recommended)
pipx install omni-article-markdown
pipx upgrade omni-article-markdown

# pip
pip install -U omni-article-markdown

# uv
uv tool install omni-article-markdown
uv tool upgrade omni-article-markdown
```

Check version and help after installing:

```sh
mdcli --version
mdcli -h
```

Don't want a Python environment? Use the Docker image (browser stack included):

```sh
docker run --rm caol64/omnimd https://example.com/article
```

See [README.docker.md](README.docker.md) for Docker usage.

## Usage

**Convert and print to stdout**

```sh
mdcli https://example.com
```

**Save as a Markdown file** (`-s` with no value saves to the current directory; with a path it saves there, using the article title as the filename)

```sh
mdcli https://example.com -s
mdcli https://example.com -s /path/to/dir
```

**Limit output size** (ideal for AI agents, keeps long articles from blowing up the context)

```sh
# Truncate to ~800 tokens (a heuristic estimate, ±10%); wraps at paragraph boundaries and appends …[truncated]
mdcli https://example.com --truncate
mdcli https://example.com --truncate 1500
```

**Pass through plain Markdown sources**

When the source is already Markdown (e.g. a GitHub raw link), Omni skips HTML parsing and outputs it byte-for-byte:

```sh
mdcli https://raw.githubusercontent.com/caol64/omni-article-markdown/refs/heads/main/README.md
```

**Local HTML files** convert directly too:

```sh
mdcli /path/to/page.html
```

**Debugging and auxiliary options**

```sh
# Print raw HTML only (no extraction/conversion); add -p/--prettify to format it
mdcli read https://example.com
# Skip SSL verification (only when the target has a broken cert chain)
mdcli https://example.com --no-verify-ssl
```

## Agent Integration

Omni plugs into AI agents in three forms that together make up the **Agent Adaptation Layer**: an **MCP server**, a **declarative Skill**, and a **DSH plugin**. All three wrap the same Reader / Extractor / Parser capability and expose the same `md_article` tool, so **pick whichever your client supports** — no need to enable more than one.

| Form | Best for | Entry point |
| --- | --- | --- |
| MCP server | Claude Code, Cursor, VS Code, Claude Desktop, … | `mdcli mcp`, see the [MCP guide](docs/mcp.en.md) |
| Declarative Skill | Claude Code, Codex, … | [skills/omni-article-markdown/SKILL.md](skills/omni-article-markdown/SKILL.md) |
| DSH plugin | DeepSeek Harness (DSH) | [@yz-tech/dsh-omni-article-markdown](https://github.com/caol64/dsh-plugins/tree/main/dsh-omni-article-markdown) |

### Option 1: MCP server

For MCP-capable clients. MCP support is an optional dependency:

```sh
uv tool install 'omni-article-markdown[mcp]'
mdcli mcp
```

Inspect the tools exposed to the AI (names, descriptions, parameter schemas) with MCP Inspector:

```sh
pnpm dlx @modelcontextprotocol/inspector -- uv run mdcli mcp
```

Client configuration (Claude Code, Cursor, VS Code, Claude Desktop) and Docker usage are in the [MCP guide](docs/mcp.en.md).

### Option 2: Declarative Agent Skill

For clients that support Agent Skills. Install [skills/omni-article-markdown/SKILL.md](skills/omni-article-markdown/SKILL.md) into the client, and the agent calls the same capability through `mdcli` — no MCP dependency required.

### Option 3: DSH plugin

For DeepSeek Harness (DSH) users. The plugin calls your local `mdcli` directly — no long-running MCP process — and exposes the `md_article` tool (accepting `url_or_path` and `truncate_tokens`).

```sh
# Install the plugin from npm first (requires DSH 0.3.x / 0.4.x, Node.js >= 22.19)
dsh plugin --profile web add "@yz-tech/dsh-omni-article-markdown"

# The plugin does not bundle mdcli; install it separately
uv tool install omni-article-markdown
```

See the [plugin repository](https://github.com/caol64/dsh-plugins/tree/main/dsh-omni-article-markdown) for install and configuration details.

> Pick one of the three; all run locally and are free.

## Architecture

![](data/1.jpg)

Omni uses a clean three-stage pipeline:

| Stage | Responsibility |
| --- | --- |
| **Reader** | Fetches the full page content (including dynamic-rendering and anti-bot cases) |
| **Extractor** | Extracts the main content and strips noise |
| **Parser** | Converts HTML to Markdown |

## Supported Sites

See the [site compatibility list](docs/sites.md).

## Contributing

- Found a parsing issue? Open an [Issue](https://github.com/caol64/omni-article-markdown/issues)
- Improving parsing? Contributions via [Pull Request](https://github.com/caol64/omni-article-markdown/pulls) are welcome

## Sponsor

If Omni helps you, consider buying the author a coffee ❤️ → [https://buymeacoffee.com/caol64](https://buymeacoffee.com/caol64)

## License

[MIT License](LICENSE)