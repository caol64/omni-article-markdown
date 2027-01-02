import re
from html import escape
from typing import override
from urllib.parse import urlsplit

from ..launch_playwright import ensure_playwright_installed, try_launch_browser
from ..reader import Reader

# 钉钉只挂载视口附近的正文块。使用相邻屏幕共有的块检查是否滚过了某一段。
_COLLECT_BLOCKS = """async root => {
    const scroller = root.closest('#layout_body');
    if (!scroller || !scroller.clientHeight) throw Error("没有可滚动的钉钉正文区域");
    const blocks = new Map(), code = new Map();
    const keyOf = el => el.dataset.blockUuid || el.dataset.nodeKey
        || el.querySelector('[data-block-uuid]')?.dataset.blockUuid;

    // 代码编辑器只保留可见行。挂载编辑器前，预览用的 pre 包含完整代码。
    function saveCode() {
        for (const pre of root.querySelectorAll('pre')) {
            let el = pre;
            while (el.parentElement !== root) el = el.parentElement;
            const key = keyOf(el);
            if (key && !code.has(key)) code.set(key, el.outerHTML);
        }
    }
    // 编辑器若在监听前已经挂载，逐屏读取可见行号，不把折叠占位符当作代码。
    async function readEditor(el) {
        const pane = el.querySelector('.cm-content');
        let scroll = pane.parentElement;
        while (scroll !== el && scroll.scrollHeight <= scroll.clientHeight + 1) scroll = scroll.parentElement;
        if (scroll === el || !scroll.clientHeight) throw Error("无法滚动钉钉代码块");
        scroll.scrollTop = 0;
        const lines = new Map();
        for (let i = 0; i < 80; i++) {
            await new Promise(resolve => setTimeout(resolve, 140));
            const numbers = [...el.querySelectorAll('.cm-lineNumbers .cm-gutterElement')]
                .filter(line => line.style.visibility !== 'hidden');
            const visible = pane.querySelectorAll('.cm-line');
            if (visible.length !== numbers.length) throw Error("钉钉代码行号与内容不一致");
            visible.forEach((line, j) => lines.set(Number(numbers[j].textContent), line.textContent));
            if (scroll.scrollTop + scroll.clientHeight >= scroll.scrollHeight - 2) {
                if (!lines.size || pane.lastElementChild?.classList.contains('cm-gap')) break;
                const pre = document.createElement('pre');
                for (let n = 1; n <= lines.size; ++n) {
                    if (!lines.has(n)) throw Error("钉钉代码行号不连续");
                    const p = document.createElement('p');
                    p.textContent = lines.get(n);
                    pre.append(p);
                }
                const copy = el.cloneNode(true);
                const target = copy.matches('[data-type="code"]') ? copy : copy.querySelector('[data-type="code"]');
                target.replaceChildren(pre);
                return copy.outerHTML;
            }
            scroll.scrollTop += Math.floor(scroll.clientHeight * 0.65);
        }
        throw Error("钉钉代码块未完整显示");
    }
    const observer = new MutationObserver(saveCode);
    observer.observe(root, {childList: true, subtree: true});
    let previous = new Set(), stable = 0;
    scroller.scrollTop = 0;
    saveCode();
    try {
        for (let step = 0; step < 190; ++step) {
            await new Promise(resolve => setTimeout(resolve, 350));
            const current = new Set();
            const count = blocks.size;
            for (const el of root.children) {
                if (el.hasAttribute('data-cangjie-virualize-placeholder')) continue;
                const key = keyOf(el);
                if (!key) throw Error("钉钉正文含无法识别的块");
                current.add(key);
                if (el.querySelector('.cm-gap') && !code.has(key)) code.set(key, await readEditor(el));
                if (!blocks.has(key) || !el.querySelector('.cm-gap')) blocks.set(key, el.outerHTML);
            }
            if (previous.size && ![...current].some(id => previous.has(id)))
                throw Error("钉钉正文块加载不连续");
            previous = current;
            const end = scroller.scrollTop + scroller.clientHeight >= scroller.scrollHeight - 2;
            stable = end && count === blocks.size ? stable + 1 : 0;
            if (stable >= 3 && count) return [...blocks].map(([key, html]) => code.get(key) || html).join("");
            if (!end) scroller.scrollTop += Math.floor(scroller.clientHeight * 0.72);
        }
        throw Error("钉钉文档超过滚动读取上限");
    } finally {
        observer.disconnect();
    }
}"""


class DingTalkReader(Reader):
    """读取公开的钉钉文档节点。"""

    @override
    def can_handle(self) -> bool:
        url = urlsplit(self.url_or_path)
        return (
            url.scheme == "https"
            and url.hostname == "docs.dingtalk.com"
            and re.fullmatch(r"/i/nodes/[A-Za-z0-9_-]+/?", url.path) is not None
        )

    @override
    def read(self) -> str:
        with ensure_playwright_installed(self.reporter)() as pw:
            chromium = try_launch_browser(pw, reporter=self.reporter)
            try:
                page = chromium.new_page(
                    ignore_https_errors=not self.verify_ssl, viewport={"width": 1280, "height": 1680}
                )
                # 外层目录的脚本可能晚于正文 iframe 完成加载，直接等待正文块。
                response = page.goto(self.url_or_path, wait_until="commit", timeout=60000)
                if not response or not response.ok:
                    raise ValueError("无法读取钉钉文档")
                frame = page.frame_locator("iframe#wiki-doc-iframe")
                root = frame.locator("article.body-editor-content > [data-cangjie-editable]").first
                root.locator("[data-block-uuid]").first.wait_for(state="attached", timeout=100000)
                title = frame.locator("#doc-title-name").first.text_content() or ""
                body = root.evaluate(_COLLECT_BLOCKS)
                return (
                    f"<html><head><title>{escape(title)}</title>"
                    f'<link rel="canonical" href="{escape(self.url_or_path)}"></head><body>'
                    f'<article class="body-editor-content" data-cangjie-content="true">{body}</article>'
                    "</body></html>"
                )
            finally:
                chromium.close()
