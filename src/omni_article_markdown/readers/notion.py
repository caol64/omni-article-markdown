import re
from typing import Any, override
from urllib.parse import urlsplit

from ..launch_playwright import ensure_playwright_installed, try_launch_browser
from ..reader import Reader
from . import browser


class NotionReader(Reader):
    """公开的 Notion 页面只在浏览器中渲染正文。"""

    @override
    def can_handle(self) -> bool:
        url = urlsplit(self.url_or_path)
        host = url.hostname or ""
        if url.scheme != "https" or not (
            host in {"notion.so", "www.notion.so", "app.notion.com"} or host.endswith(".notion.site")
        ):
            return False
        return re.search(r"(?:/|-)[0-9a-fA-F]{32}/?$", url.path) is not None

    @override
    def read(self) -> str:
        with ensure_playwright_installed(self.reporter)() as pw:
            chromium = try_launch_browser(pw, reporter=self.reporter)
            try:
                page = chromium.new_page(
                    ignore_https_errors=not self.verify_ssl, viewport={"width": 1280, "height": 1440}
                )
                response = page.goto(self.url_or_path, wait_until="domcontentloaded", timeout=45000)
                if not response or not response.ok:
                    raise ValueError("无法读取 Notion 页面")
                content = page.locator("#notion-app .notion-page-content").first
                content.locator("[data-block-id]").first.wait_for(state="attached", timeout=45000)

                browser.BrowserReader._wait_for_content_stable(page)
                return self._read_blocks(page, content)
            finally:
                chromium.close()

    @staticmethod
    def _prepare_blocks(page: Any, content: Any) -> None:
        # 正文先出现，点击事件和折叠区的子块稍后才就绪。仅重试仍然折叠的控件。
        toggles = content.locator(
            '.notion-toggle-block .notion-list-item-box-left div[role="button"][aria-expanded="false"]:visible'
        )
        empty = content.locator(".notion-toggle-block:not(:has([data-block-id]))")
        pending = content.locator(".notion-unknown-block").first
        for _ in range(10):
            pending.wait_for(state="detached", timeout=30000)
            if not toggles.count() and not empty.count():
                break
            for button in reversed(toggles.all()):
                if button.is_visible():
                    button.click(timeout=5000)
            page.wait_for_timeout(800)
        if toggles.count():
            raise ValueError("Notion 正文中的折叠项未能展开")
        content.locator('.notion-to_do-block:not(:has(input[type="checkbox"]))').first.wait_for(
            state="detached", timeout=30000
        )
        browser.BrowserReader._wait_for_content_stable(page, interval_ms=250)
        pending.wait_for(state="detached", timeout=30000)
        content.locator('input[type="checkbox"]').evaluate_all(
            "boxes => boxes.forEach(box => box.toggleAttribute('checked', box.checked))"
        )

    def _read_blocks(self, page: Any, content: Any) -> str:
        # 长页面滚动时会卸载前面的条目。相邻屏幕保留重叠区域，并以块 ID 去重。
        blocks: dict[str, str] = {}
        previous: set[str] = set()
        for _ in range(120):
            self._prepare_blocks(page, content)
            rows, end = content.evaluate("""root => {
                const scroller = root.closest('.notion-scroller.vertical');
                const slots = root.querySelectorAll(':scope > div > div > [data-virtual-item-slot]');
                if (!scroller || !slots.length) return [[], true];
                const rows = Array.from(slots, slot => [
                    slot.querySelector('[data-block-id]')?.dataset.blockId, slot.outerHTML
                ]);
                const end = scroller.scrollTop + scroller.clientHeight >= scroller.scrollHeight - 2;
                if (!end) scroller.scrollTop += Math.floor(scroller.clientHeight * 0.7);
                return [rows, end];
            }""")
            current = {key for key, _ in rows}
            if None in current or (previous and previous.isdisjoint(current)):
                raise ValueError("Notion 正文块加载不连续")
            previous = current
            blocks.update(rows)
            if end:
                if len(blocks) == len(rows):
                    return str(page.content())
                return str(
                    content.evaluate(
                        """(root, html) => {
                    const doc = document.documentElement.cloneNode(true);
                    doc.querySelector('#notion-app .notion-page-content').innerHTML = html;
                    return doc.outerHTML;
                }""",
                        "".join(blocks.values()),
                    )
                )
            page.wait_for_timeout(350)
        raise ValueError("Notion 页面超过滚动读取上限")
