from typing import override

from bs4.element import Tag

from ..extractor import Extractor, TagPredicate
from ..utils import clean_text, filter_tag, get_attr_text, get_og_site_name, get_og_title, get_title


def _needs_xlink_namespace(svg: Tag) -> bool:
    pending = [svg]
    while pending:
        tag = pending.pop()
        if tag.has_attr("xmlns:xlink"):
            # 已声明的命名空间在整个子树中有效。
            continue
        if any(name.startswith("xlink:") for name in tag.attrs):
            return True
        pending.extend(child for child in tag.children if isinstance(child, Tag))
    return False


class WechatGZHExtractor(Extractor):
    """
    微信公众号
    """

    @override
    def can_handle(self) -> bool:
        return get_og_site_name(self.soup) == "微信公众平台"

    @override
    def get_attrs_to_clean(self) -> list[TagPredicate]:
        return super().get_attrs_to_clean() + [
            lambda el: "id" in el.attrs and el.attrs["id"] == "meta_content",
        ]

    @override
    def article_container(self) -> tuple:
        return ("div", {"class": "rich_media_content"})

    @override
    def extract_title(self) -> str:
        # 只在判断标题是否可见时忽略零宽字符，保留正常标题中的连接符。
        title = get_og_title(self.soup)
        if clean_text(title).strip():
            return title
        heading = self.soup.select_one("h1#activity-name, h1.rich_media_title")
        if heading:
            title = heading.get_text(strip=True)
            if clean_text(title).strip():
                return title
        title = get_title(self.soup)
        return title if clean_text(title).strip() else ""

    @override
    def extract_img(self, element: Tag) -> Tag:
        img_els = element.find_all("img")
        for img_el in img_els:
            img_tag = filter_tag(img_el)
            if img_tag:
                src = get_attr_text(img_tag.attrs.get("data-src"))
                if src:
                    img_tag.attrs["src"] = src
        return element

    @override
    def pre_handle_soup(self):
        # 编辑器会用换行或零宽字符占位。纯媒体标题保留内容，避免生成空的 Markdown 标题。
        for heading in self.soup.select("h1, h2, h3, h4, h5, h6"):
            if heading.get_text().replace("\ufeff", "").replace("\u200b", "").strip():
                continue
            if heading.find(["img", "svg", "video", "audio"]):
                heading.name = "div"
            else:
                heading.decompose()

        for tag in self.soup.find_all("svg"):
            svg = filter_tag(tag)
            if not svg:
                continue
            svg["data-id"] = "omnimd"
            if svg.find_parent("svg") is not None:
                continue
            # 内联 SVG 导出为独立图片后，浏览器会按 XML 解析。
            svg.attrs.setdefault("xmlns", "http://www.w3.org/2000/svg")
            if _needs_xlink_namespace(svg):
                svg["xmlns:xlink"] = "http://www.w3.org/1999/xlink"
