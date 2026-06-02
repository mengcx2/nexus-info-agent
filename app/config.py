import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))


class Settings:
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    GEMMA_MODEL: str = os.getenv("GEMMA_MODEL", "gemma4:e4b")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///D:/agent1/data/agent.db")
    FETCH_INTERVAL_MINUTES: int = int(os.getenv("FETCH_INTERVAL_MINUTES", "15"))
    MAX_PAGES_PER_SOURCE: int = int(os.getenv("MAX_PAGES_PER_SOURCE", "20"))
    PROJECT_ROOT: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


settings = Settings()
