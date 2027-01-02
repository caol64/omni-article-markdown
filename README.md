<div align="center">
  <img src="https://raw.githubusercontent.com/caol64/omni-article-markdown/main/data/logo-192.png" alt="墨探 logo" width="128" />
  <h1>墨探 · Omni Article Markdown</h1>
  <p>把任意网页文章转成干净的 Markdown，直接喂给 AI Agent。</p>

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

## 目录

- [为什么 Agent 需要墨探](#为什么-agent-需要墨探)
- [简介](#简介)
- [功能特性](#功能特性)
- [快速开始](#快速开始)
- [使用方法](#使用方法)
- [Agent 接入](#agent-接入)
- [架构](#架构)
- [网站兼容](#网站兼容)
- [贡献](#贡献)
- [赞助](#赞助)
- [License](#license)

---

## 为什么 Agent 需要墨探

在 AI Agent 的工作流里，「读取网页」是一个高频环节，但常见的两种做法都有明显短板：

- **本地工具（`curl` / `requests` 等）**：拿到的是混杂着 HTML 标签、广告、脚本和样式噪声的页面原文，难以直接消费；
- **客户端内置抓取（`web_fetch` 等）**：通常依赖云端代理，并按时长或调用量计费，规模化抓取时成本会迅速累积。

墨探在本机完成「抓取 → 正文提取 → Markdown 转换」整条链路，恰好补上这个缺口：

| 对比项 | 本地工具（`curl`） | 客户端 `web_fetch` | 墨探 |
| --- | --- | --- | --- |
| 输出 | 带噪声的原始 HTML | 正文（依客户端而定） | **干净的 Markdown** |
| 运行位置 | 本地 | 云端 | **本地** |
| 成本 | 免费 | 按时按量计费 | **免费** |

- **纯本地运行、免费**：不经过任何第三方云端代理，无需为 `fetch_api` 之类的网页读取 API 付费；
- **输出即用**：剔除导航、广告、相关推荐等噪声，输出结构化 Markdown，可直接喂给 Agent；
- **适合批量抓取**：本地执行没有按调用量计费的压力，大规模、批量化抓取也不产生额外费用。

## 简介

万维网上的网站设计风格迥异，HTML 结构千差万别，要在保证精度的前提下自动提取正文、再把它们统一成 Markdown，并非易事。墨探的思路是：**从特定网站开始适配，以点到面，逐步沉淀出通用能力**，最终覆盖尽可能多的网站。

[墨探](https://yuzhi.tech/amarkdown)由此而来——输入一篇博客、新闻或技术文档的 URL，输出一篇结构化、去噪后的 Markdown。

## 功能特性

- **通用正文提取**：自动识别文章主体，剔除导航、广告、推荐等无关内容
- **丰富的元素转换**：标题、列表、表格、图片、代码块、引用等正确转换为对应 Markdown 语法
- **数学公式支持**：部分页面的 KaTeX / LaTeX 公式可转换为 Markdown 数学语法
- **动态渲染与反爬**：对需要 JS 渲染或有反爬策略的站点，自动启用浏览器方案获取完整页面
- **灵活输出**：输出到 `stdout`，或保存为 Markdown 文件
- **Agent 接入**：提供 MCP 服务、声明式 Skill、DSH 插件三种接入方式

已适配网站详见[网站兼容列表](docs/sites.md)。

## 快速开始

需要 Python ≥ 3.12。

```sh
# pipx（推荐）
pipx install omni-article-markdown
pipx upgrade omni-article-markdown

# pip
pip install -U omni-article-markdown

# uv
uv tool install omni-article-markdown
uv tool upgrade omni-article-markdown
```

安装后查看版本与命令帮助：

```sh
mdcli --version
mdcli -h
```

不想装 Python 环境？用 Docker 镜像（内置浏览器栈）：

```sh
docker run --rm caol64/omnimd https://example.com/article
```

Docker 用法详见 [README.docker.md](README.docker.md)。

## 使用方法

**转换并输出到 stdout**

```sh
mdcli https://example.com
```

**保存为 Markdown 文件**（`-s` 不带值保存到当前目录，带路径保存到该目录，文件名取自文章标题）

```sh
mdcli https://example.com -s
mdcli https://example.com -s /path/to/dir
```

**限制输出规模**（适合 AI Agent 调用，防止长文撑爆上下文）

```sh
# 截断到约 800 tokens（分段启发式估算，误差约 ±10%），在段落边界收尾并追加 …[truncated] 标记
mdcli https://example.com --truncate
mdcli https://example.com --truncate 1500
```

**纯 Markdown 源原样输出**

源本身是 Markdown（如 GitHub raw 链接）时，跳过 HTML 解析与转换，逐字节原样输出：

```sh
mdcli https://raw.githubusercontent.com/caol64/omni-article-markdown/refs/heads/main/README.md
```

**本地 HTML 文件**也可直接转换：

```sh
mdcli /path/to/page.html
```

**调试与辅助选项**

```sh
# 仅输出原始 HTML（不提取、不转换），配合 -p/--prettify 格式化
mdcli read https://example.com
# 跳过 SSL 证书校验（仅用于证书链异常的目标站）
mdcli https://example.com --no-verify-ssl
```

## Agent 接入

墨探通过三种形态接入 AI Agent，共同构成 **Agent 适配层**：**MCP 服务**、**声明式 Skill** 与 **DSH 插件**。三者底层是同一套 Reader / Extractor / Parser 能力，暴露的工具（`md_article`）功能一致，**按客户端支持情况任选其一即可**，无需同时启用。

| 形态 | 适合的客户端 | 入口 |
| --- | --- | --- |
| MCP 服务 | Claude Code、Cursor、VS Code、Claude Desktop 等 | `mdcli mcp`，见 [MCP 接入指南](docs/mcp.md) |
| 声明式 Skill | Claude Code、Codex 等 | [skills/omni-article-markdown/SKILL.md](skills/omni-article-markdown/SKILL.md) |
| DSH 插件 | DeepSeek Harness（DSH） | [@yz-tech/dsh-omni-article-markdown](https://github.com/caol64/dsh-plugins/tree/main/dsh-omni-article-markdown) |

### 方式一：MCP 服务

适合支持 MCP 的客户端。MCP 为可选依赖：

```sh
uv tool install 'omni-article-markdown[mcp]'
mdcli mcp
```

用 MCP Inspector 调试向 AI 暴露的工具（名称、描述、参数 schema）：

```sh
pnpm dlx @modelcontextprotocol/inspector -- uv run mdcli mcp
```

各客户端（Claude Code、Cursor、VS Code、Claude Desktop）与 Docker 的配置见 [MCP 接入指南](docs/mcp.md)。

### 方式二：声明式 Agent Skill

适合支持 Agent Skill 的客户端。将 [skills/omni-article-markdown/SKILL.md](skills/omni-article-markdown/SKILL.md) 安装到客户端后，Agent 会通过 `mdcli` 命令调用同一套能力，无需安装 MCP 依赖。

### 方式三：DSH 插件

适合 DeepSeek Harness（DSH）用户。插件直接调用本机 `mdcli`，不启动常驻 MCP 进程，提供工具 `md_article`（支持 `url_or_path` 与 `truncate_tokens`）。

```sh
# 先从 npm 安装插件（要求 DSH 0.3.x / 0.4.x，Node.js >= 22.19）
dsh plugin --profile web add "@yz-tech/dsh-omni-article-markdown"

# 插件不附带 mdcli，需单独安装
uv tool install omni-article-markdown
```

安装与配置详见[插件仓库](https://github.com/caol64/dsh-plugins/tree/main/dsh-omni-article-markdown)。

> 三种方式任选其一即可，均为纯本地运行、免费。

## 架构

![](data/1.jpg)

墨探采用职责清晰的三段式流水线：

| 模块 | 职责 |
| --- | --- |
| **Reader** | 读取网页内容（含动态渲染与反爬场景） |
| **Extractor** | 提取正文、清理噪声 |
| **Parser** | 将 HTML 转换为 Markdown |

## 网站兼容

已适配站点清单见[网站兼容列表](docs/sites.md)。

## 贡献

- 发现解析问题？提交 [Issue](https://github.com/caol64/omni-article-markdown/issues)
- 改进解析？欢迎 [Pull Request](https://github.com/caol64/omni-article-markdown/pulls)

## 赞助

如果墨探对你有帮助，可以给作者的猫买点罐头 ❤️ → [https://yuzhi.tech/sponsor](https://yuzhi.tech/sponsor)

## License

[MIT License](LICENSE)