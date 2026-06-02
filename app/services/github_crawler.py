import aiohttp
from typing import List, Dict
from bs4 import BeautifulSoup
from app.services.base_crawler import BaseCrawler
from app.config import settings


class GitHubCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.source_name = "github"

    async def fetch(self) -> List[Dict]:
        articles = []
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://github.com/trending",
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status != 200:
                        return []
                    html = await resp.text()

            soup = BeautifulSoup(html, "lxml")
            repos = soup.select("article.Box-row")[:settings.MAX_PAGES_PER_SOURCE]

            for repo in repos:
                title_tag = repo.select_one("h2 a")
                if not title_tag:
                    continue
                full_name = title_tag.get("href", "").strip("/")
                title = full_name
                url = f"https://github.com/{full_name}"
                desc_tag = repo.select_one("p")
                summary = desc_tag.text.strip() if desc_tag else ""
                articles.append(self._make_article(
                    title=title,
                    url=url,
                    summary=summary
                ))
        except Exception:
            pass
        return articles
