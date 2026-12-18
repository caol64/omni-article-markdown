import json
from typing import override

from ..reader import Reader

# fxtwitter 公开 API：无需鉴权，返回推文/长文的完整 JSON
FX_API = "https://api.fxtwitter.com/i/status/"

# X 已对数据中心 IP 直接返回 403 空响应，浏览器也拿不到 DOM，
# 因此长文（X Article）改走该 API，由它的 article.content 拿到完整正文。


class XArticleReader(Reader):
    """
    X (Twitter) 长文 / X Article 专用 reader。

    X 对无登录的抓取一律返回 403，且推文正文可能是 `x.com/i/article/<id>` 形式的
    长文引用——真实内容不在推文文本里。此 reader 通过 fxtwitter 公开 API 取数，
    并把 Draft.js 的块结构转换成 HTML，交给既有 extractor → parser 流水线处理。
    """

    @override
    def can_handle(self) -> bool:
        return _status_id(self.url_or_path) is not None and self._fetch_article() is not None

    @override
    def read(self) -> str:
        article = self._fetch_article()
        if not article:
            raise Exception("页面加载失败: 该推文不是 X 长文（Article），无法通过 API 获取正文")
        return _article_to_html(article)

    def _fetch_article(self) -> dict | None:
        status_id = _status_id(self.url_or_path)
        if not status_id:
            return None
        try:
            response = self.session.get(f"{FX_API}{status_id}", timeout=20)
            if response.status_code != 200:
                return None
            article = json.loads(response.text).get("tweet", {}).get("article")
        except Exception:
            return None
        return article if isinstance(article, dict) and article.get("content") else None


def is_x_article_url(url: str) -> bool:
    """判断 URL 是否可能指向 X 长文（Article）。实际是否为文章由 API 返回决定。"""
    return _status_id(url) is not None


def _status_id(url: str) -> str | None:
    """从 https://x.com/<user>/status/<id> 取出 status id。"""
    if not (url.startswith("https://x.com/") or url.startswith("https://twitter.com/")):
        return None
    tail = url.split("/status/", 1)
    if len(tail) != 2:
        return None
    status_id = tail[1].split("?", 1)[0].strip("/")
    return status_id if status_id.isdigit() else None


def _article_to_html(article: dict) -> str:
    """把 X Article 的 Draft.js 结构转成语义 HTML。"""
    content = article.get("content", {})
    blocks = content.get("blocks", [])
    media_urls = _media_urls(article, content)

    parts: list[str] = []
    list_tag: str | None = None
    for block in blocks:
        block_type = block.get("type", "unstyled")
        text = _escape(block.get("text", ""))

        # 列表需要连续包裹，遇到非列表块时先闭合
        wanted = {"unordered-list-item": "ul", "ordered-list-item": "ol"}.get(block_type)
        if wanted != list_tag:
            if list_tag:
                parts.append(f"</{list_tag}>")
            if wanted:
                parts.append(f"<{wanted}>")
            list_tag = wanted

        if block_type in ("unordered-list-item", "ordered-list-item"):
            parts.append(f"<li>{text}</li>")
        elif block_type == "header-one":
            # 文章标题由 <title> 提供；正文的 header-one 是章节标题，降为 h2
            parts.append(f"<h2>{text}</h2>")
        elif block_type == "header-two":
            parts.append(f"<h2>{text}</h2>")
        elif block_type == "header-three":
            parts.append(f"<h3>{text}</h3>")
        elif block_type == "blockquote":
            parts.append(f"<blockquote><p>{text}</p></blockquote>")
        elif block_type == "atomic":
            # 图片/视频块：按 entityRanges 关联到具体媒体
            for url in _block_media(block, content, media_urls):
                parts.append(f'<p><img src="{_escape(url)}" /></p>')
        elif text.strip():
            parts.append(f"<p>{text}</p>")
    if list_tag:
        parts.append(f"</{list_tag}>")

    title = _escape(article.get("title", ""))
    # 专用标记：让 XArticleExtractor 能精确识别 reader 产出的 HTML，
    # 避免宽泛条件抢占其他站点
    return f'<html><head><title>{title}</title></head><body data-omni-source="x-article">{"".join(parts)}</body></html>'


def _media_urls(article: dict, content: dict) -> dict[str, str]:
    """media_id -> 图片 URL。视频等取不到 URL 的媒体不会出现在结果里。"""
    urls: dict[str, str] = {}
    for entity in article.get("media_entities", []):
        media_id = entity.get("media_id")
        info = entity.get("media_info") or {}
        url = info.get("original_img_url") or info.get("url")
        if media_id and url:
            urls[media_id] = url
    return urls


def _block_media(block: dict, content: dict, media_urls: dict[str, str]) -> list[str]:
    entity_map = {str(item.get("key")): item.get("value", {}) for item in content.get("entityMap", [])}
    found: list[str] = []
    for rng in block.get("entityRanges", []):
        entity = entity_map.get(str(rng.get("key")))
        if not entity:
            continue
        for item in (entity.get("data") or {}).get("mediaItems", []):
            url = media_urls.get(str(item.get("mediaId")))
            if url:
                found.append(url)
    return found


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
