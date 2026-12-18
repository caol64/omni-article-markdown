from typing import override

from ..launch_playwright import create_stealth_page
from ..reader import Reader


class BrowserReader(Reader):
    TARGET_HOSTS = {
        "https://developer.apple.com/documentation/": 'main[class="main"]',
        "https://www.infoq.cn/": 'div[class="article-content-wrap"]',
        "https://pcsx2.net/": "body",
        "https://baijiahao.baidu.com/": "body",
        "https://www.toutiao.com/article": 'div[class="article-content"]',
        "https://medium.com": "article",
        "https://www.huxiu.com/article": 'div[class="article__content"]',
        "https://my.oschina.net/": 'div[class~="editor"]',
        # SkillHub 详情页：正文（概述 Tab 里的 Markdown）由前端拉取后才出现
        "https://skillhub.cn/skills/": "div.markdown-body",
        # Apiiro 博客：首屏是 Cloudflare 人机验证中间页，通过后正文才出现
        "https://apiiro.com/blog/": "article.text-gray-700",
        # ModelScope：模型卡/文档页正文均为前端渲染的 Markdown
        "https://modelscope.cn/models/": "div.markdown-body",
        "https://modelscope.cn/docs/": "div.markdown-body",
        "https://www.modelscope.cn/models/": "div.markdown-body",
        "https://www.modelscope.cn/docs/": "div.markdown-body",
    }

    # 部分站点正文是分批渲染的：wait_for_selector 只保证容器出现，
    # 容器里的后续内容（如 ModelScope 的代码块）可能稍后才填充，需等内容稳定
    STABLE_CONTENT_HOSTS = (
        "https://modelscope.cn/",
        "https://www.modelscope.cn/",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    @override
    def read(self) -> str:
        with create_stealth_page(self.reporter, self.verify_ssl) as (page, context):
            try:
                page.goto(self.url_or_path, wait_until="domcontentloaded", timeout=45000)
                page.wait_for_selector(self._get_matched_selector(), timeout=30000)
                if self.url_or_path.startswith(self.STABLE_CONTENT_HOSTS):
                    self._wait_for_content_stable(page)
                return page.content()
            except Exception as e:
                raise Exception(f"页面加载失败: {str(e)}")

    @override
    def can_handle(self) -> bool:
        return self._get_matched_selector() is not None

    def _get_matched_selector(self) -> str | None:
        for host, selector in self.TARGET_HOSTS.items():
            if self.url_or_path.startswith(host):
                return selector
        return None

    @staticmethod
    def _wait_for_content_stable(page, timeout_ms: int = 5000, interval_ms: int = 150) -> None:
        """轮询 body 文本长度，连续多次不变才认为首屏内容的异步填充已经完成。"""
        last = -1
        stable_rounds = 0
        waited = 0
        while waited < timeout_ms:
            current = page.evaluate("() => (document.body ? document.body.innerText.length : 0)")
            if current == last and current > 0:
                stable_rounds += 1
                if stable_rounds >= 3:
                    return
            else:
                stable_rounds = 0
                last = current
            page.wait_for_timeout(interval_ms)
            waited += interval_ms
