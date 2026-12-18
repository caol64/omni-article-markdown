from typing import override

from ..extractor import Extractor
from ..utils import get_title


class XArticleExtractor(Extractor):
    """
    X (Twitter) 长文 / X Article

    正文由 readers/x_article.py 通过 fxtwitter API 转成语义 HTML，
    结构固定为：<h1>标题</h1> + 若干 p/ul/ol/h2/blockquote/img。
    因此这里只需用 body 作容器，无需任何清理规则。
    """

    @override
    def can_handle(self) -> bool:
        # 只认 readers/x_article.py 产出的 HTML（带专用标记），绝不抢占其他站点
        body = self.soup.find("body")
        return body is not None and body.get("data-omni-source") == "x-article"

    @override
    def article_container(self) -> tuple:
        return ("body", None)

    @override
    def extract_title(self) -> str:
        # 文章标题由 reader 写入 <title>，正文内已无 h1，直接返回即可
        return get_title(self.soup).strip()
