import aiohttp
from typing import List, Dict
from app.services.base_crawler import BaseCrawler
from app.config import settings


class ZhihuCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.source_name = "zhihu"

    async def fetch(self) -> List[Dict]:
        articles = []
        try:
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total",
                    params={"limit": settings.MAX_PAGES_PER_SOURCE},
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status != 200:
                        return []
                    data = await resp.json()

            for item in data.get("data", []):
                target = item.get("target", {})
                title = target.get("title", "")
                url = target.get("url", f"https://www.zhihu.com/question/{target.get('id', '')}")
                summary = target.get("excerpt", "")[:500]
                articles.append(self._make_article(
                    title=title,
                    url=url,
                    summary=summary
                ))
        except Exception:
            pass
        return articles
