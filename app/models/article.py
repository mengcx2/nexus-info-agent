from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from sqlalchemy.sql import func
from app.models.database import Base


class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    summary = Column(Text, default="")
    content = Column(Text, default="")
    url = Column(String(1000), unique=True, nullable=False)
    source = Column(String(100), nullable=False)
    author = Column(String(200), default="")
    published_at = Column(DateTime, nullable=True)
    fetched_at = Column(DateTime, server_default=func.now())
    embedding_vector = Column(Text, nullable=True)
    cluster_id = Column(Integer, nullable=True)
    anomaly_score = Column(Float, default=0.0)
    importance_score = Column(Float, default=0.0)
    triggered_by = Column(String(100), nullable=True)
