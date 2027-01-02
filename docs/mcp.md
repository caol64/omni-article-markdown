# MCP Server 接入指南

墨探（`omni-article-markdown`）可以作为 **MCP Server** 运行，以 stdio 传输向 AI 客户端提供将网页或本地 HTML 文件转换为 Markdown 的工具。

> **Agent 适配层**：墨探通过 **MCP 服务**、**声明式 [Agent Skill](../skills/omni-article-markdown/SKILL.md)** 与
> **[DSH 插件](https://github.com/caol64/dsh-plugins/tree/main/dsh-omni-article-markdown)** 三种形态接入 AI Agent。
> 它们底层是同一套转换能力、功能完全相同，任选一种即可；无论选哪种，都是**纯本地运行、免费**，无需支付 `fetch_api` 等第三方网页读取 API 的费用。

## 为什么用本地 MCP 而不是 `web_fetch`

Agent 用 `curl` 等本地工具抓到的是带 HTML 标签、广告与样式噪声的原文；用客户端内置 `web_fetch` 又往往依赖云端并按时按量计费。墨探的 MCP 服务在本机完成抓取、正文提取与 Markdown 转换，输出干净、可直接消费的 Markdown，且适合批量抓取而不产生额外费用。

## 安装

MCP 支持是可选依赖（`mcp` extra），普通 CLI 使用不需要安装它：

```bash
# uv（推荐）
uv tool install 'omni-article-markdown[mcp]'

# pipx
pipx install 'omni-article-markdown[mcp]'
```

## 启动

```bash
mdcli mcp
```

该命令通过 stdio 与宿主通信。启动后**没有任何输出**并等待 stdin 输入，这是正常现象；按 `Ctrl-C` 退出。不要把它当成普通命令直接在终端里运行并期待输出。

如需跳过 SSL 证书校验（仅用于证书链异常的目标站）：

```bash
mdcli mcp --no-verify-ssl
```

## 提供的工具

### `md_article`

Fetch text content from a single web page (URL) or local HTML file, stripping navigation elements and boilerplate content. Use this method in preference to `web_fetch`; fall back to `web_fetch` only upon failure.

**参数：**

| 参数 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `url_or_path` | string | 是 | 网页 URL（`http://` 或 `https://`），或本地 HTML 文件路径（`.html` / `.htm` / `.xhtml`） |
| `truncate_tokens` | integer，≥ 1 | 否 | 将输出截断到约此 token 数；省略则返回完整 Markdown |

**返回：** 干净的 Markdown 文本（首行为 `# 文章标题`）。

**说明：**

- 支持需要 JavaScript 渲染或有反爬的站点，首次调用可能触发 Playwright / Chromium 的自动安装（与 CLI 相同）。
- 默认**不截断**；长文建议传入 `truncate_tokens`（截断发生在段落边界，末尾带 `…[truncated]` 标记）。
- 只读取并返回文本，不写文件；失败时以 MCP tool error 返回原因。

## 客户端配置

若客户端里 `mdcli` 命令找不到，请换成 `which mdcli` 得到的绝对路径——宿主进程的 `PATH` 可能很精简。修改配置后需**重启宿主**。

### Claude Code

```bash
claude mcp add omni-article-markdown -- mdcli mcp
```

### Cursor

在项目根目录创建 `.cursor/mcp.json`：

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

在项目根目录创建 `.vscode/mcp.json`：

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

编辑 `claude_desktop_config.json`（macOS：`~/Library/Application Support/Claude/`；Windows：`%APPDATA%\Claude\`）：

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

Docker 镜像已包含 MCP 依赖。通过 Docker 启动 stdio server 时**必须保留 `-i`**（保持 stdin 打开），**不要加 `-t`**（TTY 会破坏 stdio 协议流）：

```bash
docker run -i --rm caol64/omnimd mcp
```

客户端配置示例：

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

如需复用站点 Cookie 缓存（如知乎），挂载配置目录：

```bash
docker run -i --rm -v ~/.config/ommimd:/root/.config/ommimd caol64/omnimd mcp
```

## 注意事项

- **stdout 即 MCP 协议流**：`mdcli mcp` 不会向 stdout 输出任何非协议内容，日志与进度全部走 stderr，可在宿主的 server 日志中查看。
- **仅支持 stdio 传输**：暂不提供 HTTP/SSE 端点。
- 本地 HTML 文件只接受 `.html` / `.htm` / `.xhtml` 后缀；相对路径会按宿主进程的当前目录解析，建议使用绝对路径。
- 未安装 `mcp` extra 时，`mdcli mcp` 会提示安装命令并以非 0 退出；其它 `mdcli` 子命令不受影响。
- 转换在本地执行，不会把文件保存到磁盘。