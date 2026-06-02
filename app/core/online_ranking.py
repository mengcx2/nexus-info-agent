import numpy as np
from typing import List, Dict
from app.models.database import SessionLocal
from app.models.feedback import UserFeedback
from sqlalchemy import func


class OnlineRanking:
    def __init__(self):
        self.source_quality = {
            "arxiv": 0.9,
            "hackernews": 0.85,
            "github": 0.8,
            "zhihu": 0.75,
            "rss": 0.7
        }
        self.user_source_prefs = {}
        self.decay_rate = 0.01

    def get_source_quality(self, source: str) -> float:
        base = self.source_quality.get(source, 0.5)
        pref_bonus = self.user_source_prefs.get(source, 0.0)
        return min(base + pref_bonus, 1.0)

    def time_decay(self, hours_ago: float) -> float:
        return np.exp(-self.decay_rate * max(hours_ago, 0))

    def predict_score(self, article: Dict, hours_ago: float = 0) -> float:
        quality = self.get_source_quality(article.get("source", ""))
        decay = self.time_decay(hours_ago)
        anomaly = article.get("anomaly_score", 0)
        return round(0.4 * quality + 0.3 * decay + 0.3 * min(anomaly, 1.0), 4)

    def update_from_feedback(self, article_id: int, action: str):
        db = SessionLocal()
        try:
            if action in ("like", "dislike", "click"):
                feedback = UserFeedback(
                    article_id=article_id,
                    action=action,
                    value=1.0 if action == "like" else 0.5
                )
                db.add(feedback)
                db.commit()

            if action == "like":
                article = db.execute(
                    "SELECT source FROM articles WHERE id = :aid",
                    {"aid": article_id}
                ).fetchone()
                if article:
                    src = article[0]
                    self.user_source_prefs[src] = self.user_source_prefs.get(src, 0) + 0.05
            elif action == "dislike":
                article = db.execute(
                    "SELECT source FROM articles WHERE id = :aid",
                    {"aid": article_id}
                ).fetchone()
                if article:
                    src = article[0]
                    self.user_source_prefs[src] = self.user_source_prefs.get(src, 0) - 0.03
        except Exception:
            db.rollback()
        finally:
            db.close()


online_ranking = OnlineRanking()
