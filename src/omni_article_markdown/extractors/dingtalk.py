from typing import override

from ..extractor import Extractor
from ..utils import get_attr_text, get_title


class DingTalkExtractor(Extractor):
    """钉钉文档的标题、正文和代码区使用不同的渲染结构。"""

    @override
    def can_handle(self) -> bool:
        return self.soup.select_one("article.body-editor-content[data-cangjie-content]") is not None

    @override
    def article_container(self) -> tuple:
        return ("article", {"class": "body-editor-content"})

    @override
    def extract_title(self) -> str:
        title = self.soup.select_one("#doc-title-name")
        return title.get_text(strip=True) if title else get_title(self.soup)

    @override
    def pre_handle_soup(self) -> None:
        article = self.soup.select_one("article.body-editor-content")
        if not article:
            return
        for heading in article.select("[data-cangjie-group-block]"):
            label = heading.select_one('[data-testid="list-symbol"]')
            header = heading.select_one("h1, h2, h3, h4, h5, h6")
            if header:
                if label:
                    header.insert(0, label.get_text(strip=True) + " ")
                heading.replace_with(header.extract())

        # 图片或普通段落可以穿插在同一编号列表中，保留页面给出的序号。
        for item in article.select('div[data-testid="list"][data-listid]'):
            symbol = item.select_one('[data-testid="list-symbol"]')
            paragraph = item.select_one('[data-type="paragraph"]')
            if symbol and paragraph:
                marker = symbol.get_text(strip=True)
                if marker in {"●", "○", "■", "▪", "•"}:
                    marker = "-"
                paragraph.insert(0, marker + " ")
                symbol.decompose()

        for block in article.select('[data-type="code"]'):
            if block.select_one(".cm-gap"):
                raise ValueError("钉钉代码块尚未加载完整")
            lines = block.select("pre > p") or block.select(".cm-content > .cm-line")
            if not lines and not block.select_one("pre"):
                raise ValueError("未读取到钉钉代码块")
            if lines:
                pre = self.soup.new_tag("pre")
                pre.string = "\n".join(line.get_text() for line in lines)
                block.replace_with(pre)
        for para in article.select('div[data-type="paragraph"]'):
            para.name = "p"
        for image in article.select("img[data-src]"):
            src = get_attr_text(image.get("data-src"))
            if src:
                image["src"] = src

        # 空行和图片两侧会有编辑器用于定位光标的占位字符。
        for text in article.find_all(string=True):
            if "\ufeff" in text:
                text.replace_with(text.replace("\ufeff", ""))
