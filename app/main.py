from fastapi import FastAPI, Query, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import func
from app.models.database import init_db, SessionLocal
from app.models.article import Article
from app.models.cluster import Cluster, ArticleCluster
from app.services.crawler_manager import crawler_manager
from app.services.github_crawler import GitHubCrawler
from app.services.hackernews_crawler import HackerNewsCrawler
from app.services.arxiv_crawler import ArxivCrawler
from app.services.zhihu_crawler import ZhihuCrawler
from app.services.rss_crawler import RSSCrawler
from app.core.heterogeneous_graph import heterogeneous_graph
from app.core.online_ranking import online_ranking
from app.core.clustering import text_clustering
from app.config import settings
import asyncio
import os
import jieba
from datetime import datetime

app = FastAPI(title="Nexus Info Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

crawler_manager.register(GitHubCrawler())
crawler_manager.register(HackerNewsCrawler())
crawler_manager.register(ArxivCrawler())
crawler_manager.register(ZhihuCrawler())
crawler_manager.register(RSSCrawler())


def _update_graph_and_clusters():
    db = SessionLocal()
    try:
        all_articles = db.query(Article).all()
        article_dicts = [
            {
                "id": a.id,
                "title": a.title,
                "summary": a.summary,
                "source": a.source,
                "published_at": a.published_at,
                "anomaly_score": a.anomaly_score or 0
            }
            for a in all_articles
        ]

        for art in article_dicts:
            keywords = [w for w in jieba.cut(art["title"]) if len(w) > 1]
            heterogeneous_graph.add_article(art["id"], art["title"], art["source"], keywords)
            heterogeneous_graph.add_source(art["id"], art["source"])
            if art["published_at"]:
                heterogeneous_graph.add_time_slot(art["id"], art["published_at"])

        labels = text_clustering.cluster(article_dicts)
        cluster_keywords = text_clustering.get_cluster_keywords(article_dicts, labels)
        text_clustering.save_model()

        db.query(ArticleCluster).delete()
        for art, label in zip(article_dicts, labels):
            if label >= 0:
                db.query(Article).filter(Article.id == art["id"]).update({"cluster_id": int(label)})
                db.add(ArticleCluster(article_id=art["id"], cluster_id=int(label), confidence=0.8))

        db.query(Cluster).delete()
        for cid, kws in cluster_keywords.items():
            db.add(Cluster(
                id=cid,
                name=f"Cluster {cid}",
                keywords=str(kws),
                article_count=labels.count(cid),
                updated_at=datetime.now()
            ))

        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


async def background_fetch():
    while True:
        try:
            articles = await crawler_manager.fetch_all()
            if articles:
                crawler_manager.save_articles(articles)
                _update_graph_and_clusters()
        except Exception:
            pass
        await asyncio.sleep(settings.FETCH_INTERVAL_MINUTES * 60)


@app.on_event("startup")
async def startup_event():
    init_db()
    text_clustering.load_model()
    asyncio.create_task(background_fetch())


@app.get("/")
async def root():
    return {"message": "Nexus Info Agent API", "status": "running"}


@app.post("/fetch")
async def trigger_fetch(background_tasks: BackgroundTasks):
    async def do_fetch():
        articles = await crawler_manager.fetch_all()
        if articles:
            crawler_manager.save_articles(articles)
            _update_graph_and_clusters()
    background_tasks.add_task(do_fetch)
    return {"message": "Fetch started"}


@app.get("/articles")
async def get_articles(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    source: str = Query(default=None)
):
    db = SessionLocal()
    try:
        query = db.query(Article)
        if source:
            query = query.filter(Article.source == source)
        total = query.count()
        articles = query.order_by(
            Article.anomaly_score.desc(),
            Article.fetched_at.desc()
        ).offset(offset).limit(limit).all()

        result = []
        for a in articles:
            hours_ago = 0.0
            if a.published_at:
                delta = datetime.now() - a.published_at
                hours_ago = delta.total_seconds() / 3600
            art_dict = {
                "id": a.id,
                "title": a.title,
                "summary": a.summary,
                "url": a.url,
                "source": a.source,
                "author": a.author,
                "published_at": str(a.published_at) if a.published_at else None,
                "fetched_at": str(a.fetched_at) if a.fetched_at else None,
                "anomaly_score": a.anomaly_score,
                "cluster_id": a.cluster_id,
                "triggered_by": a.triggered_by
            }
            art_dict["importance_score"] = online_ranking.predict_score(
                {"source": a.source, "anomaly_score": a.anomaly_score or 0}, hours_ago
            )
            result.append(art_dict)

        result.sort(key=lambda x: x["importance_score"], reverse=True)
        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "articles": result[:limit]
        }
    finally:
        db.close()


@app.get("/articles/{article_id}")
async def get_article(article_id: int):
    db = SessionLocal()
    try:
        article = db.query(Article).filter(Article.id == article_id).first()
        if not article:
            return {"error": "Not found"}
        related_ids = heterogeneous_graph.get_related_articles(article_id)
        return {
            "id": article.id,
            "title": article.title,
            "summary": article.summary,
            "content": article.content,
            "url": article.url,
            "source": article.source,
            "author": article.author,
            "published_at": str(article.published_at) if article.published_at else None,
            "anomaly_score": article.anomaly_score,
            "cluster_id": article.cluster_id,
            "triggered_by": article.triggered_by,
            "related_articles": related_ids[:10]
        }
    finally:
        db.close()


class FeedbackRequest(BaseModel):
    article_id: int
    action: str


@app.post("/feedback")
async def submit_feedback(feedback: FeedbackRequest):
    if feedback.action not in ("like", "dislike", "click"):
        return {"error": "Invalid action, must be like/dislike/click"}
    online_ranking.update_from_feedback(feedback.article_id, feedback.action)
    return {"message": "Feedback recorded"}


@app.get("/stats")
async def get_stats():
    db = SessionLocal()
    try:
        total = db.query(Article).count()
        sources = db.query(Article.source, func.count(Article.id)).group_by(Article.source).all()
        by_source = {s: c for s, c in sources}
        hot_keywords = heterogeneous_graph.get_hot_keywords(20)
        graph_stats = heterogeneous_graph.get_graph_stats()
        return {
            "total_articles": total,
            "by_source": by_source,
            "graph_stats": graph_stats,
            "hot_keywords": hot_keywords
        }
    finally:
        db.close()
