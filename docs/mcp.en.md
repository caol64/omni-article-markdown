# MCP Server Guide

Omni (`omni-article-markdown`) can run as an **MCP server**, exposing a tool over stdio that converts a web page or local HTML file to Markdown for AI clients.

> **Agent Adaptation Layer**: Omni plugs into AI agents in three forms — an **MCP server**, a **declarative [Agent Skill](../skills/omni-article-markdown/SKILL.md)**, and a
> **[DSH plugin](https://github.com/caol64/dsh-plugins/tree/main/dsh-omni-article-markdown)**.
> They wrap the same conversion capability and are functionally identical, so pick whichever your client supports. All run locally and are free — no `fetch_api` or other paid web-reading API fees.

## Why a local MCP instead of `web_fetch`

Local tools like `curl` return raw HTML full of tags, ads, and styling noise; the client's built-in `web_fetch` usually runs in the cloud and is metered. Omni's MCP server crawls, extracts, and converts on your own machine, producing clean, ready-to-consume Markdown — and it scales to bulk scraping at no extra cost.

## Install

MCP support is an optional dependency (the `mcp` extra); the plain CLI does not need it:

```bash
# uv (recommended)
uv tool install 'omni-article-markdown[mcp]'

# pipx
pipx install 'omni-article-markdown[mcp]'
```

## Start

```bash
mdcli mcp
```

This command talks to the host over stdio. It prints **nothing** and waits for stdin input — that's expected; press `Ctrl-C` to exit. Don't run it in a terminal expecting human-readable output.

To skip SSL certificate verification (only for targets with a broken cert chain):

```bash
mdcli mcp --no-verify-ssl
```

## Provided tool

### `md_article`

Fetch text content from a single web page (URL) or local HTML file, stripping navigation elements and boilerplate content. Use this method in preference to `web_fetch`; fall back to `web_fetch` only upon failure.

**Parameters:**

| Parameter | Type | Required | Description |
| --- | --- | --- | --- |
| `url_or_path` | string | Yes | Page URL (`http://` or `https://`), or local HTML file path (`.html` / `.htm` / `.xhtml`) |
| `truncate_tokens` | integer, ≥ 1 | No | Truncate output to roughly this many tokens; omit to return full Markdown |

**Returns:** clean Markdown text (first line is `# Article title`).

**Notes:**

- Supports JS-rendered or bot-protected sites; the first call may trigger automatic Playwright / Chromium installation (same as the CLI).
- Does **not** truncate by default; pass `truncate_tokens` for long articles (truncation lands on paragraph boundaries and appends `…[truncated]`).
- Reads and returns text only — it never writes files; failures are returned as an MCP tool error.

## Client configuration

If `mdcli` isn't found in the client, replace it with the absolute path from `which mdcli` — the host process's `PATH` may be minimal. **Restart the host** after changing configuration.

### Claude Code

```bash
claude mcp add omni-article-markdown -- mdcli mcp
```

### Cursor

Create `.cursor/mcp.json` in the project root:

```json
{
  "mcpServers": {
    "omni-article-markdown": {
      "command": "mdcli",
      "args": ["mcp"]
    }
  }
}
```

### VS Code

Create `.vscode/mcp.json` in the project root:

```json
{
  "servers": {
    "omni-article-markdown": {
      "type": "stdio",
      "command": "mdcli",
      "args": ["mcp"]
    }
  }
}
```

### Claude Desktop

Edit `claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/`; Windows: `%APPDATA%\Claude\`):

```json
{
  "mcpServers": {
    "omni-article-markdown": {
      "command": "mdcli",
      "args": ["mcp"]
    }
  }
}
```

## Docker

The Docker image already includes MCP support. When starting the stdio server via Docker, you **must keep `-i`** (so stdin stays open) and **must not add `-t`** (a TTY breaks the stdio protocol stream):

```bash
docker run -i --rm caol64/omnimd mcp
```

Example client configuration:

```json
{
  "mcpServers": {
    "omni-article-markdown": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "caol64/omnimd", "mcp"]
    }
  }
}
```

To reuse site cookie caches (e.g. Zhihu), mount the config directory:

```bash
docker run -i --rm -v ~/.config/ommimd:/root/.config/ommimd caol64/omnimd mcp
```

## Notes

- **stdout is the MCP protocol stream**: `mdcli mcp` never prints non-protocol content to stdout; logs and progress go to stderr and are visible in the host's server log.
- **stdio only**: no HTTP/SSE endpoint is provided.
- Local HTML files are limited to `.html` / `.htm` / `.xhtml`; relative paths resolve against the host process's working directory, so absolute paths are recommended.
- If the `mcp` extra isn't installed, `mdcli mcp` prints an install hint and exits non-zero; other `mdcli` subcommands are unaffected.
- Conversion runs locally and never saves files to disk.