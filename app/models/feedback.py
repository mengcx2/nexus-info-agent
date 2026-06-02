from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func
from app.models.database import Base


class UserFeedback(Base):
    __tablename__ = "user_feedback"

    id = Column(Integer, primary_key=True, autoincrement=True)
    article_id = Column(Integer, nullable=False)
    action = Column(String(20), nullable=False)
    value = Column(Float, default=1.0)
    created_at = Column(DateTime, server_default=func.now())
