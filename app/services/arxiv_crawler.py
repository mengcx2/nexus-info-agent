import aiohttp
from typing import List, Dict
from datetime import datetime
from app.services.base_crawler import BaseCrawler
from app.config import settings


class ArxivCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.source_name = "arxiv"

    async def fetch(self) -> List[Dict]:
        articles = []
        try:
            url = f"http://export.arxiv.org/api/query?search_query=cat:cs.AI&sortBy=submittedDate&sortOrder=descending&max_results={settings.MAX_PAGES_PER_SOURCE}"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                    if resp.status != 200:
                        return []
                    xml_text = await resp.text()

            from bs4 import BeautifulSoup
            soup = BeautifulSoup(xml_text, "lxml-xml")
            entries = soup.find_all("entry")

            for entry in entries:
                title_tag = entry.find("title")
                summary_tag = entry.find("summary")
                link_tag = entry.find("id")
                published_tag = entry.find("published")
                author_tag = entry.find("author")

                title = title_tag.text.strip() if title_tag else ""
                summary = summary_tag.text.strip()[:500] if summary_tag else ""
                url = link_tag.text.strip() if link_tag else ""
                author = author_tag.find("name").text.strip() if author_tag and author_tag.find("name") else ""
                published_at = None
                if published_tag:
                    try:
                        published_at = datetime.fromisoformat(published_tag.text.replace("Z", "+00:00"))
                    except Exception:
                        published_at = datetime.now()

                if title:
                    articles.append(self._make_article(
                        title=title,
                        url=url,
                        summary=summary,
                        author=author,
                        published_at=published_at
                    ))
        except Exception:
            pass
        return articles
