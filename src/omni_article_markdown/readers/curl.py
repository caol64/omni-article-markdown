from typing import override

from ..http_client import get_html
from ..reader import Reader

TARGET_HOSTS = [
    "https://wallstreetcn.com/articles/",
]


class CurlReader(Reader):
    @override
    def read(self) -> str:
        headers = {"User-Agent": "curl/8.7.1"}
        return get_html(self.session, self.url_or_path, headers=headers)

    @override
    def can_handle(self) -> bool:
        return any(self.url_or_path.startswith(host) for host in TARGET_HOSTS)
