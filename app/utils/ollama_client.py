import aiohttp
import asyncio
import time
from typing import Optional, Dict, Any
from app.config import settings


class OllamaClient:
    def __init__(self):
        self.base_url = settings.OLLAMA_HOST
        self.model = settings.GEMMA_MODEL
        self._semaphore = asyncio.Semaphore(3)
        self._failure_count = 0
        self._last_failure_time = 0.0
        self._circuit_open = False
        self._circuit_reset_seconds = 60

    async def _request(self, endpoint: str, payload: Dict[str, Any]) -> Optional[Dict]:
        if self._circuit_open:
            if time.time() - self._last_failure_time < self._circuit_reset_seconds:
                return None
            self._circuit_open = False
            self._failure_count = 0

        async with self._semaphore:
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        f"{self.base_url}{endpoint}",
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=60)
                    ) as resp:
                        if resp.status != 200:
                            self._record_failure()
                            return None
                        self._failure_count = 0
                        return await resp.json()
            except Exception:
                self._record_failure()
                return None

    def _record_failure(self):
        self._failure_count += 1
        self._last_failure_time = time.time()
        if self._failure_count >= 5:
            self._circuit_open = True

    async def generate(self, prompt: str) -> Optional[str]:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False
        }
        result = await self._request("/api/generate", payload)
        if result:
            return result.get("response", "")
        return None

    async def chat(self, messages: list) -> Optional[str]:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False
        }
        result = await self._request("/api/chat", payload)
        if result:
            return result.get("message", {}).get("content", "")
        return None


ollama_client = OllamaClient()
