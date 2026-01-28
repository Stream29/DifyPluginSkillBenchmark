from collections.abc import Generator, Mapping
from typing import Any

import httpx
from dify_plugin.entities.datasource import (
    WebSiteInfo,
    WebSiteInfoDetail,
    WebsiteCrawlMessage,
)
from dify_plugin.interfaces.datasource.website import WebsiteCrawlDatasource


class WebsiteCrawlImpl(WebsiteCrawlDatasource):
    def _get_website_crawl(
        self, datasource_parameters: Mapping[str, Any]
    ) -> Generator[WebsiteCrawlMessage, None, None]:
        url = str(datasource_parameters.get("url", ""))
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
            website_info = WebSiteInfo(
                status="success",
                web_info_list=[
                    WebSiteInfoDetail(
                        source_url=url,
                        content=str(result),
                        title="Mock Title",
                        description="Mock Description",
                    )
                ],
                total=1,
                completed=1,
            )
            yield self.create_crawl_message(website_info)
        except httpx.HTTPError as e:
            raise RuntimeError(f"Crawl error: {e}")
