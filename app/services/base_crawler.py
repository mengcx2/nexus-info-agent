from abc import ABC, abstractmethod
from typing import List, Dict
from datetime import datetime
import asyncio


class BaseCrawler(ABC):
    def __init__(self):
        self.source_name = self.__class__.__name__

    @abstractmethod
    async def fetch(self) -> List[Dict]:
        pass

    def _make_article(
        self,
        title: str,
        url: str,
        summary: str = "",
        content: str = "",
        author: str = "",
        published_at: datetime = None
    ) -> Dict:
        return {
            "title": title.strip(),
            "url": url.strip(),
            "summary": summary.strip(),
            "content": content.strip(),
            "source": self.source_name,
            "author": author.strip(),
            "published_at": published_at or datetime.now(),
            "fetched_at": datetime.now()
        }
