from typing import override

from ..extractor import Extractor, TagPredicate
from ..utils import get_og_site_name, get_og_title, get_title, is_matched_canonical


class GithubBlogExtractor(Extractor):
    """
    The GitHub Blog (github.blog / blog.github.com)

    站点改版后（域名 301 跳转到 blog.github.com）：
    - 正文容器由 section.post__content 变为 div.markdown-body（全页唯一）
    - 旧模板仍保留兼容：容器按 新 → 旧 顺序尝试
    - 旧正文区 section.post__content 里曾嵌了一段完整 HTML 文档
      （`<!DOCTYPE html><html><body>` … `</body></html>`，WordPress 脏数据），
      html5lib 会在解析时把它拍平，正文成为 post__content 的直接子节点
    """

    @override
    def can_handle(self) -> bool:
        in_site = (
            is_matched_canonical("https://github.blog/", self.soup)
            or is_matched_canonical("https://blog.github.com/", self.soup)
            or get_og_site_name(self.soup) == "The GitHub Blog"
        )
        has_content = bool(
            self.soup.find("div", class_="markdown-body") or self.soup.find("section", class_="post__content")
        )
        return in_site and has_content

    @override
    def article_container(self) -> list[tuple]:
        # 新版 → 旧版
        return [
            ("div", {"class": "markdown-body"}),
            ("section", {"class": "post__content"}),
        ]

    @override
    def extract_title(self) -> str:
        # 旧版 og:title 带 " - The GitHub Blog" 后缀，统一去掉
        title = get_og_title(self.soup) or get_title(self.soup)
        return title.removesuffix(" - The GitHub Blog").strip()

    @override
    def pre_handle_soup(self):
        # 新版正文标题包了一层 <a class="heading-link" href="#...">，
        # 直接转换会得到 `## [标题](…/anchor)`；拆掉链接，只保留标题文本
        for link in self.soup.select("h1 a.heading-link, h2 a.heading-link, h3 a.heading-link, h4 a.heading-link"):
            link.unwrap()

    @override
    def get_attrs_to_clean(self) -> list[TagPredicate]:
        return super().get_attrs_to_clean() + [
            # 旧版文末「Tags: …」标签区
            lambda el: "class" in el.attrs and "my-6" in el.attrs["class"],
            # 旧版文末「Written by …」作者卡片
            lambda el: "class" in el.attrs and "mt-8" in el.attrs["class"] and "mb-8" in el.attrs["class"],
        ]
