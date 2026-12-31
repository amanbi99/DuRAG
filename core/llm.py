from django.conf import settings
from openai import AsyncOpenAI

llm_client = AsyncOpenAI(
    base_url=settings.LLM_BASE_URL,
    api_key=settings.LLM_API_KEY,
)