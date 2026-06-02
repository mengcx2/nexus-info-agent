import asyncio
from typing import List, Dict
from datetime import datetime
from sqlalchemy import select
from app.models.database import SessionLocal
from app.models.article import Article
from app.core.anomaly_detection import anomaly_detector
from app.config import settings


class CrawlerManager:
    def __init__(self):
        self._crawlers = []
        self._semaphore = asyncio.Semaphore(3)

    def register(self, crawler):
        self._crawlers.append(crawler)

    async def fetch_all(self) -> List[Dict]:
        async def fetch_one(crawler):
            async with self._semaphore:
                return await crawler.fetch()

        tasks = [fetch_one(c) for c in self._crawlers]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_articles = []
        for result in results:
            if isinstance(result, list):
                all_articles.extend(result)
        return all_articles

    def save_articles(self, articles: List[Dict]) -> int:
        db = SessionLocal()
        saved_count = 0
        try:
            for art in articles:
                exists = db.execute(
                    select(Article).where(Article.url == art["url"])
                ).scalar_one_or_none()
                if exists:
                    continue

                anomaly_score, is_hotspot = anomaly_detector.detect(
                    art["title"], art["source"]
                )

                article = Article(
                    title=art["title"],
                    summary=art.get("summary", ""),
                    content=art.get("content", ""),
                    url=art["url"],
                    source=art["source"],
                    author=art.get("author", ""),
                    published_at=art.get("published_at", datetime.now()),
                    fetched_at=art.get("fetched_at", datetime.now()),
                    anomaly_score=anomaly_score,
                    triggered_by="hotspot" if is_hotspot else None
                )
                db.add(article)
                saved_count += 1

            db.commit()
        except Exception as e:
            db.rollback()
        finally:
            db.close()
        return saved_count


crawler_manager = CrawlerManager()
