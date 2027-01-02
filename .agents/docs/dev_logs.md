# 开发踩坑速查

按关键词搜索；每条独立记录「关键词：问题/原因 → 做法；验证」。只收可复用教训、未解决问题和站点抓取限制；站点结论注明时间，实测可能变化。

## Reader：抓取与插件

- **SSR / BrowserReader / Failed to extract**：先用 `mdcli read` 检查目标容器是否已有正文；SSR 有正文就用 `HtmlReader`，不要因 extractor 失败贸然换浏览器。
- **HTTP 200 / 空容器**：页面不存在也可能返回 200 占位页；对照同域有效 URL，确认无正文时应明确报错，不要为消除错误而回退到无关内容。
- **插件抢占 / ReaderFactory**：插件按模块名字母序加载，首个 `can_handle()` 命中即停；收窄宽泛 reader 或显式排除专用 URL，不依赖命名排序。用 `ReaderFactory.create(url)` 检查实际类。
- **SPA / wait_for_selector**：容器出现不代表异步正文已填充；分批渲染的站点在 `BrowserReader.STABLE_CONTENT_HOSTS` 配置内容稳定等待，检查多次抓取的正文和代码块长度。
- **Notion / 折叠块与复选框（2027-01-02）**　折叠区未加载完成时，`notion-unknown-block` 也有 `data-block-id`。等占位块消失后再读取子块，并将勾选状态同步到 `checked`。用 #7 示例核对 6 个待办、3 个折叠区列表项和 1 张图。
- **Playwright / selector / class**：`[class="editor"]` 要求完整属性值相等，`class="editor heti"` 不匹配；用 `div.editor` 或 `[class~="editor"]`。
- **Playwright / Accept-Language / 百家号**：浏览器上下文覆盖 `Accept-Language` 曾触发验证页；使用 `BROWSER_HEADERS`，排障先看页面标题和 body 高度，再检查上下文配置。
- **WAF / 虎嗅**：requests 无正文时可检查浏览器是否能正常取得页面；曾需 `BrowserReader`，站点识别优先稳定元数据而非 URL 片段，验证首尾正文。
- **TLS / SSLEOFError**：requests 的 `SSLError` 可能包装了 urllib3 的重试异常。按底层异常类型识别意外断开，HTML GET 最多重试一次。测试时模拟底层断开、证书错误和 HTTP 错误，检查请求次数和请求头。
- **Medium / RSS / Cloudflare**：文章页曾被拦，作者或出版物 feed 可提供全文；按文章 ID 匹配 item，ElementTree 用 `{http://purl.org/rss/1.0/modules/content/}encoded` 取正文，未命中需明确回退或报错。

## Extractor：匹配与正文

- **ExtractorFactory / Failed to extract / DefaultExtractor**：先检查 `ExtractorFactory.create(soup)` 实际命中的类，区分未命中回落默认提取器与命中后提取失败；对同一 soup 比较容器、清理规则、正文和噪音。
- **can_handle / SPA**：站点元数据存在不代表正文 DOM 存在；匹配时同时检查必要正文结构，避免命中后静默失败或抢占其他 extractor。
- **站点改版 / canonical / og:site_name**：域名和 canonical 会变化或缺失；使用可靠的站点元数据与正文结构匹配，并兼容新旧模板。`article_container()` 可按新、旧、兜底顺序返回列表；合成旧版 HTML 验证。
- **og:title / extract_title / 文件名**：元数据标题常带品牌后缀；优先取真实文章 h1，缺失时回退基类；h1 是栏目名时取正文标题。检查 Markdown 首行及 `-s` 文件名。
- **标题占位 / 目录保存**：零宽字符可使标题看似非空，纯符号标题经 `to_snake_case` 也会变为空串。检查标题回退，目录保存时避免写入 `.md`，并验证显式指定文件名仍可保存。
- **微信公众号 / 空标题**：`<br>` 和零宽字符 U+FEFF、U+200B 会生成空标题。仅在判断占位时忽略这些字符，纯媒体标题改为普通容器，检查图片、SVG 和文字标题仍保留。
- **微信公众号 / 内联 SVG** 在 HTML 中可省略命名空间，导出为独立图片后可能无法解码。只在外层补缺失的 `xmlns`，有未声明的 `xlink:` 属性时再补 `xmlns:xlink`。用 `<img>` 加载导出的数据 URI，对照原图检查渐变、嵌套和 `<use>` 引用。
- **论文 / 参考文献 / 容器**：References、Appendices 等可能是正文容器的兄弟节点；选择共同父容器并精确清理推荐内容，保留 DOI、引用等正式元数据；比较提取前后的标题集合。

## Parser：HTML → Markdown

- **表格 / th / td**：逐行按文档顺序读取 `th` 和 `td`，保留空单元格；首个有单元格的行作为表头，不能跳过仅含 `td` 的首行。运行 `uv run pytest tests/test_parser.py -k table`。
- **Tag.children / 换行**：`Tag.children` 是生成器，不能用 `not element.children` 判断空节点；用 `not element.contents`，验证独立 `img`、`hr` 前后分段。
- **块级元素 / LB_SYMBOL / 图片黏行**：相邻 LB 会折叠；`BLOCK_ELEMENTS` 必须覆盖语义块级标签，如 `nav`、`aside`、`figure`。检查图片后接块级内容是否分段。
- **video / audio**：媒体的 `<source src>` 无文本，可能被静默丢弃；取元素 `src` 或首个 `source`，以绝对 URL 输出媒体链接，并保持块级分段。
- **公式 / normalize_tex / HTML 实体**：公式内需还原 `&lt;`、`&gt;`、`&amp;` 并去除尾部多余空格，但保留 LaTeX 参数分隔及语义空格；行内和 `$$` 块均需覆盖。运行 `uv run pytest -k normalize_tex`。
- **图片 alt / BeautifulSoup**：`el.attrs.get("alt")` 可为字符串，直接 `" ".join(alt)` 会逐字符拆开；使用 `get_attr_text()`。
- **字面量 `<Transition>` / 转义（未修复）**：正文文本中的组件名可能被转成 `&lt;Transition&gt;`；修改前评估 HTML 安全、公式和代码块影响，并保留现有转义测试。

## CLI 与截断

- **click 8.3 / 可选值 / flag_value**：显式 `default=None` 会使裸 `-s` 被要求带参数；统一用 `cli.py::_optional_value_option()`，验证省略、裸 flag、带值三种形式。
- **truncate / 巨型首块**：首块超预算时直接停止会只剩标题；已用预算不足一半时对当前块 `_hard_cut`，其余情况保持块对齐。检查不同预算下的输出长度。
- **token 估算 / CJK**：单一字节系数不能兼顾中英文；按 Unicode 区间分别估算，非空文本至少计 1 token，避免截断循环不前；验证中英文、代码和 URL。

## 站点抓取限制（实测记录）

- **Reddit（2026-12-29）**：网页、JSON 和 Playwright 遇 403，RSS 不可用；oEmbed 仅有标题/作者，无 `selftext`。不要把 oEmbed 当正文或增加裸 JSON reader；主贴需授权 OAuth 或已登录浏览器 DOM。
- **NYT / DataDome（2026-12-28）**：文章页被挑战，官方 RSS 只有摘要；不要把挑战页或摘要当全文，不做绕过；需官方授权或合法数据接口。
- **X / Twitter（2026-11-26）**：Playwright 主文档曾返回 403，requests 返回 200 但只有客户端渲染外壳；先检查主文档状态，403 时调整 selector/等待无效。长文曾通过 FxTwitter 公开 API 的 `tweet.article.content` 获取；普通推文无该字段。
