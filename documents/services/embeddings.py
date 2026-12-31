from django.conf import settings
from openai import AsyncOpenAI

client = AsyncOpenAI(
    base_url=settings.EMBEDDING_BASE_URL,
    api_key=settings.EMBEDDING_API_KEY,
)


async def embed_texts(texts: list[str], is_query: bool = False, batch_size: int = 32) -> list[list[float]]:
    if is_query and settings.EMBEDDING_USE_QWEN_PREFIX:
        texts = [
            f"Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery: {t}"
            for t in texts
        ]

    embeddings = []
    for start in range(0, len(texts), batch_size): # embed chunks in batch
        batch = texts[start:start + batch_size]

        response = await client.embeddings.create(
            model=settings.EMBEDDING_MODEL,
            input=batch,
            dimensions=settings.EMBEDDING_DIMENSIONS,
        )
        embeddings.extend(item.embedding for item in response.data)

    return embeddings


async def embed_text(text: str) -> list[float]:

    embeddings = await embed_texts([text])

    return embeddings[0]


# embedding test code begin
# import numpy as np
# import asyncio
# texts = [
#     "The company is bankrupt.",
#     "The business has severe financial problems.",
#     "The corporation is struggling financially.",
#     "The company made record profits.",
#     "The company had its best financial year ever.",
#     "The CEO resigned yesterday.",
#     "Manchester United won the football match.",
#     "I cooked pasta for dinner.",
# ]

# def cosine_similarity(a, b):
#     a = np.array(a)
#     b = np.array(b)

#     return np.dot(a, b) / (
#         np.linalg.norm(a) * np.linalg.norm(b)
#     )

# vectors = asyncio.run( embed_texts(texts))

# def rank_similar(query_index, vectors, texts):
#     results = []

#     for i, vector in enumerate(vectors):
#         if i == query_index:
#             continue

#         score = cosine_similarity(
#             vectors[query_index],
#             vector
#         )

#         results.append((texts[i], score))

#     return sorted(
#         results,
#         key=lambda x: x[1],
#         reverse=True
#     )

# for text, score in rank_similar(0, vectors, texts):
#     print(round(score, 3), text)

# test code end
