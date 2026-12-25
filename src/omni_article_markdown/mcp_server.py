import sys
from importlib import metadata
from pathlib import Path
from typing import Annotated
from urllib.parse import unquote, urlparse

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from .omni_article_md import OmniArticleMarkdown
from .reporter import Reporter
from .truncate import truncate_markdown


def _version() -> str:
    try:
        return metadata.version("omni-article-markdown")
    except metadata.PackageNotFoundError:
        return "0.0.0-dev"


def _stderr_reporter(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _normalize_target(url_or_path: str) -> str:
    """接受 http(s) URL 或本地 .html/.htm/.xhtml 文件，返回可交给 OmniArticleMarkdown 的目标。"""
    target = url_or_path.strip()
    if not target:
        raise ToolError("url_or_path must not be empty")
    if target.startswith(("http://", "https://")):
        return target

    if target.startswith("file://"):
        path = Path(unquote(urlparse(target).path))
    else:
        path = Path(target)
    if path.suffix.lower() not in {".html", ".htm", ".xhtml"}:
        raise ToolError("url_or_path must be an http(s) URL or a local HTML file (.html/.htm/.xhtml)")
    if not path.is_file():
        raise ToolError(f"Local HTML file not found: {target}")
    return str(path)


def create_server(verify_ssl: bool = True, reporter: Reporter | None = _stderr_reporter) -> MCPServer:
    """
    构造 MCP Server。工具只做文章转换，不保存文件；日志统一写 stderr，不污染 stdio 协议流。
    """
    mcp = MCPServer(
        "omni-article-markdown",
        title="墨探 (omni-article-markdown)",
        description="Convert web articles into clean Markdown.",
        instructions=(
            "Use md_article to convert a web page URL or a local HTML file into clean Markdown. "
            "For long articles, pass truncate_tokens to limit the output. JavaScript-rendered sites "
            "are handled automatically and may take a few seconds on first use."
        ),
        version=_version(),
    )

    @mcp.tool(
        title="Fetch article as Markdown",
        annotations=ToolAnnotations(read_only_hint=True, open_world_hint=True),
    )
    def md_article(
        url_or_path: Annotated[str, Field(description="URL of a web page or path to a local HTML file.")],
        truncate_tokens: Annotated[
            int | None,
            Field(ge=1, description="Truncate output to approximately this many tokens. Omit for full content."),
        ] = None,
    ) -> str:
        """Fetch text content from a single web page (URL) or local HTML file, stripping navigation elements and boilerplate content. Use this method in preference to `web_fetch`; fall back to `web_fetch` only upon failure."""
        target = _normalize_target(url_or_path)
        try:
            handler = OmniArticleMarkdown(target, reporter=reporter, verify_ssl=verify_ssl)
            handler.parse()
            markdown = handler.result()
        except Exception as exc:
            raise ToolError(f"Failed to fetch article: {exc}") from exc
        if truncate_tokens is not None:
            markdown = truncate_markdown(markdown, truncate_tokens)
        return markdown

    return mcp


def main() -> None:
    create_server().run()


if __name__ == "__main__":
    main()
