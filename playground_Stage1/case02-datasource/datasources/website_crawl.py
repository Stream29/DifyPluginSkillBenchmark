from collections.abc import Generator, Mapping
from typing import Any

import httpx
from dify_plugin.interfaces.datasource.website_crawl import WebsiteCrawlDatasource
from dify_plugin.entities.datasource import (
    DatasourceMessage,
    WebsiteCrawlGetCrawlRequest,
)
from dify_plugin.errors.datasource import DatasourceInvokeError


class WebsiteCrawlImpl(WebsiteCrawlDatasource):
    def _get_crawl(
        self, request: WebsiteCrawlGetCrawlRequest
    ) -> Generator[DatasourceMessage, None, None]:
        url = request.url
        credentials = self.runtime.credentials
        api_key = credentials.get("api_key")
        base_url = credentials.get("base_url", "http://127.0.0.1:5102")

        try:
            response = httpx.post(
                f"{base_url}/datasource/crawl",
                json={"url": url, "api_key": api_key},
                timeout=30,
            )
            response.raise_for_status()
            result = response.json()
            yield self.create_json_message(result)
        except httpx.HTTPError as e:
            raise DatasourceInvokeError(f"Crawl error: {e}")
