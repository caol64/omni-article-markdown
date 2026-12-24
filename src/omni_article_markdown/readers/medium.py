import html
import re
import xml.etree.ElementTree as ET
from typing import override
from urllib.parse import urlparse

from ..reader import Reader

# Medium RSS 的 <content:encoded> 命名空间
_CONTENT_TAG = "{http://purl.org/rss/1.0/modules/content/}encoded"
_POST_ID_RE = re.compile(r"([0-9a-f]{12})$")

# medium.com 下不是用户/出版物的第一段路径
_RESERVED_SEGMENTS = {
    "p",
    "tag",
    "m",
    "search",
    "me",
    "new-story",
    "plans",
    "creators",
    "policy",
    "business",
    "jobs",
    "about",
    "membership",
}


class MediumReader(Reader):
    """
    Medium 文章专用 reader（medium.com / *.medium.com）

    Medium 文章页会被 Cloudflare 拦截（HTTP 403，Playwright 也过不了），
    但作者/出版物的 `/feed` 端点正常返回，且 `<content:encoded>` 里就是全文 HTML。
    因此按 URL 推导 feed 地址，取对应文章后包装成带 og:site_name=Medium 的 HTML，
    交给既有的 MediumExtractor → parser 流水线。
    """

    @override
    def can_handle(self) -> bool:
        return _feed_url(self.url_or_path) is not None and _post_id(self.url_or_path) is not None

    @override
    def read(self) -> str:
        feed_url = _feed_url(self.url_or_path)
        if not feed_url:
            raise Exception("页面加载失败: 无法从 Medium 地址推导 feed 地址")
        item = self._fetch_feed_item(feed_url)
        if item is None:
            return self._read_page_or_fail()
        return _item_to_html(item, self.url_or_path)

    def _fetch_feed_item(self, feed_url: str):
        try:
            response = self.session.get(feed_url, timeout=20)
            if response.status_code != 200:
                return None
            root = ET.fromstring(response.text)
        except Exception:
            return None
        post_id = _post_id(self.url_or_path)
        for item in root.iter("item"):
            link = item.findtext("link") or ""
            if _post_id(link) == post_id:
                return item
        return None

    def _read_page_or_fail(self) -> str:
        # feed 只保留最近 10 篇；老文章回退到原页面（未被 Cloudflare 拦时可用）
        try:
            response = self.session.get(self.url_or_path, timeout=20)
        except Exception as e:
            raise Exception(f"页面加载失败: {e}")
        text = response.text
        if response.status_code == 200 and "Just a moment" not in text and "Attention Required" not in text:
            return text
        raise Exception(
            "页面加载失败: Medium 页面被 Cloudflare 拦截，且 RSS feed 中未找到该文章（Medium feed 仅保留最近 10 篇）"
        )


def _feed_url(url: str) -> str | None:
    parsed = urlparse(url)
    host = parsed.hostname or ""
    segments = [s for s in parsed.path.split("/") if s]
    if host.endswith(".medium.com"):
        return f"https://{host}/feed"
    if host == "medium.com":
        if not segments:
            return None
        first = segments[0]
        if first.startswith("@"):
            return f"https://medium.com/feed/{first}"
        if first in _RESERVED_SEGMENTS:
            return None
        return f"https://medium.com/feed/{first}"
    return None


def _post_id(url: str) -> str | None:
    path = urlparse(url).path.rstrip("/")
    if not path:
        return None
    last = path.rsplit("/", 1)[-1]
    match = _POST_ID_RE.search(last)
    return match.group(1) if match else None


def _item_to_html(item, url: str) -> str:
    title = (item.findtext("title") or "").strip()
    content = item.findtext(_CONTENT_TAG) or ""
    link = (item.findtext("link") or url).split("?", 1)[0]
    escaped = html.escape(title, quote=True)
    return (
        "<html><head>"
        f"<title>{escaped}</title>"
        '<meta property="og:site_name" content="Medium">'
        f'<meta property="og:title" content="{escaped}">'
        f'<meta property="og:url" content="{html.escape(link, quote=True)}">'
        "</head>"
        f"<body><article>{content}</article></body></html>"
    )
