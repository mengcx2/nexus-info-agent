import aiohttp
from typing import List, Dict
from app.services.base_crawler import BaseCrawler
from app.config import settings


class HackerNewsCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.source_name = "hackernews"

    async def fetch(self) -> List[Dict]:
        articles = []
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://hacker-news.firebaseio.com/v0/topstories.json",
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status != 200:
                        return []
                    ids = await resp.json()

                for item_id in ids[:settings.MAX_PAGES_PER_SOURCE]:
                    try:
                        async with session.get(
                            f"https://hacker-news.firebaseio.com/v0/item/{item_id}.json",
                            timeout=aiohttp.ClientTimeout(total=15)
                        ) as detail_resp:
                            if detail_resp.status != 200:
                                continue
                            item = await detail_resp.json()
                            if item and item.get("title"):
                                articles.append(self._make_article(
                                    title=item.get("title", ""),
                                    url=item.get("url", f"https://news.ycombinator.com/item?id={item_id}"),
                                    summary=item.get("text", "")[:500] if item.get("text") else "",
                                    author=item.get("by", "")
                                ))
                    except Exception:
                        continue
        except Exception:
            pass
        return articles
