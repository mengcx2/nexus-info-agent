import aiohttp
from typing import List, Dict
from datetime import datetime
from bs4 import BeautifulSoup
from app.services.base_crawler import BaseCrawler
from app.config import settings


class RSSCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.source_name = "rss"
        self.feeds = [
            "https://36kr.com/feed",
            "https://www.huxiu.com/rss/0.xml"
        ]

    async def fetch(self) -> List[Dict]:
        articles = []
        async with aiohttp.ClientSession() as session:
            for feed_url in self.feeds:
                try:
                    async with session.get(feed_url, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                        if resp.status != 200:
                            continue
                        xml_text = await resp.text()

                    soup = BeautifulSoup(xml_text, "lxml-xml")
                    items = soup.find_all("item")[:settings.MAX_PAGES_PER_SOURCE]

                    for item in items:
                        title_tag = item.find("title")
                        link_tag = item.find("link")
                        desc_tag = item.find("description")
                        pub_tag = item.find("pubDate")

                        title = title_tag.text.strip() if title_tag else ""
                        url = link_tag.text.strip() if link_tag else ""
                        summary = desc_tag.text.strip()[:500] if desc_tag else ""
                        published_at = None
                        if pub_tag:
                            try:
                                from email.utils import parsedate_to_datetime
                                published_at = parsedate_to_datetime(pub_tag.text.strip())
                            except Exception:
                                published_at = datetime.now()

                        if title:
                            articles.append(self._make_article(
                                title=title,
                                url=url,
                                summary=summary,
                                published_at=published_at
                            ))
                except Exception:
                    continue
        return articles
