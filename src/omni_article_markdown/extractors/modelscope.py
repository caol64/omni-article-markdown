from typing import override

from ..extractor import Extractor, TagPredicate
from ..utils import filter_tag, get_title, is_matched_canonical


class ModelScopeExtractor(Extractor):
    """
    ModelScope 魔搭社区 (modelscope.cn)

    结构要点：
    - 模型页与文档页的正文都是前端渲染的 Markdown，位于唯一的 div.markdown-body；
      SSR 只有空壳，故需 BrowserReader 等待该选择器（见 readers/browser.py）
    - 模型页正文首个 h1 是 README 标题（如「Unlimited SVG Works」），优先取它；
      文档页正文没有 h1，回退 <title> 并去掉「· Docs」这类站点后缀
    - 文档页各级标题后带 <span class="md-anchor">#</span> 锚点，需清理
    """

    @override
    def can_handle(self) -> bool:
        in_site = is_matched_canonical("https://www.modelscope.cn/", self.soup) or is_matched_canonical(
            "https://modelscope.cn/", self.soup
        )
        return in_site and bool(self.soup.find("div", class_="markdown-body"))

    @override
    def article_container(self) -> tuple:
        return ("div", {"class": "markdown-body"})

    @override
    def get_attrs_to_clean(self) -> list[TagPredicate]:
        return super().get_attrs_to_clean() + [
            # 标题后的「#」锚点（如 <h2>Overview<span class="md-anchor">#</span></h2>）
            lambda el: "class" in el.attrs and "md-anchor" in el.attrs["class"],
            # 行内 SVG 图标（提示框的 octicon、复制按钮图标等），无文字语义
            lambda el: el.name == "svg",
        ]

    @override
    def extract_title(self) -> str:
        body = filter_tag(self.soup.find("div", class_="markdown-body"))
        if body:
            h1 = filter_tag(body.find("h1"))
            if h1:
                text = h1.get_text(strip=True)
                if text:
                    return text
        # <title> 形如「API Inference Introduction · Docs」「Unlimited-SVG · Models」
        title = get_title(self.soup)
        for suffix in (" · Docs", " · Models", " · Datasets", " · Studios", " · Skills"):
            if title.endswith(suffix):
                return title[: -len(suffix)].strip()
        return title

    @override
    def extract_description(self) -> str:
        # og:description 是站点自动生成的摘要（文档页里还截断成「[!NOT...」），
        # 且与正文内容重复；不生成摘要
        return ""
