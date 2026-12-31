<div align="center">
    <img alt = "logo" src="https://raw.githubusercontent.com/caol64/omni-article-markdown/main/data/logo-192.png" width="128" />
</div>

# 墨探 (omni-article-markdown)

[![PyPI](https://img.shields.io/pypi/v/omni-article-markdown)](https://pypi.org/project/omni-article-markdown/)
![Python](https://img.shields.io/pypi/pyversions/omni-article-markdown)
[![License](https://img.shields.io/github/license/caol64/omni-article-markdown)](LICENSE)
[![PyPI Downloads](https://static.pepy.tech/personalized-badge/omni-article-markdown?period=total&units=INTERNATIONAL_SYSTEM&left_color=GRAY&right_color=GREEN&left_text=downloads)](https://pepy.tech/projects/omni-article-markdown)
[![Docker Pulls](https://img.shields.io/docker/pulls/caol64/omnimd)](https://hub.docker.com/r/caol64/omnimd)
[![Stars](https://img.shields.io/github/stars/caol64/omni-article-markdown?style=social)](https://github.com/caol64/omni-article-markdown)

轻松将网页文章（博客、新闻、文档等）转换为 `Markdown` 格式。

![](data/1.gif)

## 简介

[墨探](https://yuzhi.tech/amarkdown)的开发初衷，是为了解决一个问题：如何将来自互联网上各种不同网站的文章内容，精准且高效地转换成统一的Markdown格式。

众所周知，万维网上的网站设计风格迥异，其HTML结构也呈现出千差万别的特点。这种多样性给自动化内容提取和格式转换带来了巨大的困难。要实现一个能够适应各种复杂HTML结构的通用解决方案，并非易事。

我的想法是：从特定的网站开始适配，以点到面，逐步抽取出通用的解决方案，最后尽可能多的覆盖更多网站。

## 功能介绍

- **通用网页正文提取**：自动识别并提取文章主体，剔除导航、广告、推荐等无关内容
- **丰富的 HTML 元素转换**：标题、列表、表格、图片、代码块、引用等均可正确转换为对应 Markdown 语法
- **数学公式支持**：部分页面的 KaTeX / LaTeX 公式可转换为 Markdown 数学语法
- **动态渲染与反爬突破**：对需要 JS 渲染或有防爬策略的站点，内置浏览器方案获取完整页面
- **灵活的输出方式**：支持输出到 `stdout` 或直接保存为 Markdown 文件
- **Agent 接入（MCP 服务 / 声明式 Skill / DSH 插件）**：可与 Claude Code、Cursor、VS Code、DeepSeek Harness（DSH）等 AI 客户端集成；**纯本地运行、免费**，无需支付 `fetch_api` 等官方或第三方抓取 API 的费用

已适配网站详见 [网站兼容列表](docs/sites.md)。

## 安装与升级

```sh
# pipx
pipx install omni-article-markdown
pipx upgrade omni-article-markdown

# pip
pip install omni-article-markdown
pip install -U omni-article-markdown

# uv
uv tool install omni-article-markdown
uv tool upgrade omni-article-markdown
```

安装后可以查看当前版本和命令帮助：

```bash
mdcli --version
mdcli -h
```

不想装 Python 环境，也可以用 Docker 镜像（详见 [README.docker.md](README.docker.md)）：

```bash
docker run --rm caol64/omnimd https://example.com/article
```

## 基本用法

**仅转换**

```sh
mdcli https://example.com
```

**保存到当前目录**

```sh
mdcli https://example.com -s
```

**保存到指定路径**

```sh
mdcli https://example.com -s /home/user/
```

**限制输出规模（适合 AI Agent 调用，防止长文撑爆上下文）**

```sh
# 截断到约 800 tokens（分段启发式估算，误差约 ±10%），段落边界收尾并追加 …[truncated] 标记
mdcli https://example.com --truncate
mdcli https://example.com --truncate 1500
```

**纯 Markdown 源原样输出**

源本身就是 Markdown（如 GitHub raw 链接）时，跳过 HTML 解析与转换，逐字节原样输出：

```sh
mdcli https://raw.githubusercontent.com/caol64/omni-article-markdown/refs/heads/main/README.md
```

## Agent 接入：MCP 服务 / 声明式 Skill / DSH 插件

墨探通过三种形态接入 AI Agent，共同构成 **Agent 适配层**：**MCP 服务**、**声明式 Skill** 与 **[DSH 插件](https://github.com/caol64/dsh-plugins/tree/main/dsh-omni-article-markdown)**。三者底层使用同一套 Reader / Extractor / Parser 能力、暴露的 `md_article` 工具功能完全相同，**用户按自己的客户端支持情况选一种即可**，无需同时启用。

| 形态 | 适合的客户端 | 入口 |
| --- | --- | --- |
| MCP 服务 | 支持 MCP 的客户端（Claude Code、Cursor、VS Code 等） | `mdcli mcp`，见 [MCP Server 接入指南](docs/mcp.md) |
| 声明式 Skill | 支持 Agent Skill 的客户端（Claude Code、Codex 等） | [skills/omni-article-markdown/SKILL.md](skills/omni-article-markdown/SKILL.md) |
| DSH 插件 | DeepSeek Harness（DSH） | [@yz-tech/dsh-omni-article-markdown](https://github.com/caol64/dsh-plugins/tree/main/dsh-omni-article-markdown) |

> **纯本地运行、免费**——网页抓取、正文提取和 Markdown 转换全部在本机完成，无需调用或支付 `fetch_api` 之类的第三方网页读取 API 费用。

### 方式一：MCP 服务

适合支持 MCP 的客户端（Claude Code、Claude Desktop、Cursor、VS Code 等）。MCP 支持是可选依赖：

```sh
uv tool install 'omni-article-markdown[mcp]'
mdcli mcp
```

调试时可使用 MCP Inspector 查看向 AI 暴露的工具（名称、描述、参数 schema）并直接调用：

```sh
pnpm dlx @modelcontextprotocol/inspector -- uv run mdcli mcp
# 或
npx @modelcontextprotocol/inspector uv run mdcli mcp
```

客户端配置（Claude Code、Cursor、VS Code、Claude Desktop）与 Docker 用法见 [MCP Server 接入指南](docs/mcp.md)。

### 方式二：声明式 Agent Skill

适合支持 Agent Skill 的客户端（Claude Code、Codex 等）。将 [skills/omni-article-markdown/SKILL.md](skills/omni-article-markdown/SKILL.md) 安装到客户端后，Agent 会通过 `mdcli` 命令调用同一套转换能力；无需安装 MCP 依赖。

### 方式三：DSH 插件

适合 DeepSeek Harness（DSH）用户。插件直接调用本机 `mdcli`，不启动常驻 MCP 进程，提供唯一工具 `md_article`（支持 `url_or_path` 与 `truncate_tokens`）。安装说明与配置项详见插件仓库：[caol64/dsh-plugins · dsh-omni-article-markdown](https://github.com/caol64/dsh-plugins/tree/main/dsh-omni-article-markdown)。

```sh
# 先从 npm 安装 DSH 插件（要求 DSH 0.3.x / 0.4.x，Node.js >= 22.19）
dsh plugin --profile web add "@yz-tech/dsh-omni-article-markdown"

# 插件不附带 mdcli，需单独安装
uv tool install omni-article-markdown
```

> 三种接入方式任选其一即可。

## 架构说明

![](data/1.jpg)

墨探主要分为三个模块：

- **Reader** 模块的功能是读取整个网页内容
- **Extractor** 模块的功能是提取正文内容，清理无用数据
- **Parser** 模块的功能是将 HTML 转换为 Markdown

## 贡献与反馈
- 发现解析问题？欢迎提交 [Issue](https://github.com/caol64/omni-article-markdown/issues)
- 改进解析？欢迎贡献 [Pull Request](https://github.com/caol64/omni-article-markdown/pulls)

## 赞助

如果你觉得墨探对你有帮助，可以给我家猫咪买点罐头 ❤️

[https://yuzhi.tech/sponsor](https://yuzhi.tech/sponsor)

## License

MIT License
