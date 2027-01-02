import re
from typing import override

from bs4 import Tag

from ..extractor import Extractor
from ..utils import get_attr_text, get_title


class NotionExtractor(Extractor):
    """把 Notion 的正文块还原为解析器可以识别的段落和列表。"""

    @override
    def can_handle(self) -> bool:
        return self.soup.select_one("#notion-app .notion-page-content") is not None

    @override
    def article_container(self) -> tuple:
        return ("div", {"class": "notion-page-content"})

    @override
    def extract_title(self) -> str:
        title = self.soup.select_one("main h1")
        return title.get_text(strip=True) if title else get_title(self.soup).removesuffix(" | Notion")

    @override
    def extract_description(self) -> str:
        # 页面元数据中的描述是 Notion 的产品介绍。
        return ""

    @override
    def pre_handle_soup(self) -> None:
        content = self.soup.select_one(".notion-page-content")
        if not content:
            return

        # 同一个内联表情在不同系统上可能显示为文字，也可能用透明 GIF 和 alt 表示。
        for icon in content.select('img[src^="data:image/gif;"][alt]'):
            alt = get_attr_text(icon.get("alt"))
            if re.fullmatch(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\ufe0f\u200d]+", alt):
                icon.replace_with(alt)

        for block in content.select(".notion-to_do-block, .notion-bulleted_list-block, .notion-numbered_list-block"):
            classes = get_attr_text(block.get("class")).split()
            if "notion-to_do-block" in classes:
                box = block.select_one('input[type="checkbox"]')
                label = block.select_one("[data-content-editable-leaf]")
                if box and label:
                    label.insert(0, "[x] " if box.has_attr("checked") else "[ ] ")
            kind = "ol" if "notion-numbered_list-block" in classes else "ul"
            block.name = "li"
            previous = block.find_previous_sibling()
            if isinstance(previous, Tag) and previous.name == kind:
                previous.append(block.extract())
            else:
                block.wrap(self.soup.new_tag(kind))

        for control in content.select(
            '.notion-list-item-box-left, [role="status"], .notion-video-block div[role="button"], svg'
        ):
            control.decompose()

        # 连续的行内标记之间常有独立的空格节点。先合并这些节点，避免相邻单词粘连。
        for code in content.select(".notion-inline-code-container"):
            value = code.get_text()
            fence = "`" * (1 + max((len(run) for run in re.findall(r"`+", value)), default=0))
            pad = " " if value.startswith("`") or value.endswith("`") else ""
            code.replace_with(f"{fence}{pad}{value}{pad}{fence}")
        for span in content.select("[data-content-editable-leaf] span.notion-enable-hover"):
            if not span.string or span.find(True):
                continue
            style = str(span.get("style", ""))
            text = str(span.string)
            if re.search(r"font-weight:\s*(bold|[6-9]00)", style):
                text = f"**{text}**"
            if re.search(r"font-style:\s*italic", style):
                text = f"*{text}*"
            if "line-through" in style:
                text = f"~~{text}~~"
            span.replace_with(text)
        content.smooth()

        for link in content.select(".notion-page-block a[href]"):
            link.wrap(self.soup.new_tag("p"))

        block_tags = {
            "notion-header-block": "h2",
            "notion-sub_header-block": "h3",
            "notion-sub_sub_header-block": "h4",
            "notion-code-block": "pre",
            "notion-quote-block": "blockquote",
            "notion-text-block": "p",
            "notion-toggle-block": "p",
            "notion-video-block": "figcaption",
            "notion-image-block": "figcaption",
        }
        for leaf in content.select("[data-content-editable-leaf]"):
            parent = leaf.find_parent(attrs={"data-block-id": True})
            if isinstance(parent, Tag):
                for cls in get_attr_text(parent.get("class")).split():
                    if cls in block_tags:
                        leaf.name = block_tags[cls]
                        break
