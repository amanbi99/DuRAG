import asyncio

from django.conf import settings

from core.elasticsearch import es
from documents.services.embeddings import embed_text

INDEX_NAME = settings.ELASTICSEARCH_INDEX


async def keyword_search(
    query: str,
    top_k: int = 5,
) -> list[dict]:

    response = await es.search(
        index=INDEX_NAME,
        query={"match": {"text": query}},
        size=top_k,
        source=[
            "chunk_id",
            "document_id",
            "filename",
            "page_number",
            "chunk_index",
            "text",
        ],
    )

    return [
        {
            "chunk_id": hit["_source"]["chunk_id"],
            "document_id": hit["_source"]["document_id"],
            "filename": hit["_source"]["filename"],
            "page_number": hit["_source"]["page_number"],
            "chunk_index": hit["_source"]["chunk_index"],
            "text": hit["_source"]["text"],
            "score": hit["_score"],
        }
        for hit in response["hits"]["hits"]
    ]


async def vector_search(
    query: str,
    top_k: int = 5,
) -> list[dict]:

    query_embedding = await embed_text(query)

    response = await es.search(
        index=INDEX_NAME,
        knn={
            "field": "embedding",
            "query_vector": query_embedding,
            "k": top_k,
            "num_candidates": max(top_k * 10, 100),
        },
        source=[
            "chunk_id",
            "document_id",
            "filename",
            "page_number",
            "chunk_index",
            "text",
        ],
    )

    return [
        {
            "chunk_id": hit["_source"]["chunk_id"],
            "document_id": hit["_source"]["document_id"],
            "filename": hit["_source"]["filename"],
            "page_number": hit["_source"]["page_number"],
            "chunk_index": hit["_source"]["chunk_index"],
            "text": hit["_source"]["text"],
            "score": hit["_score"],
        }
        for hit in response["hits"]["hits"]
    ]


# avoids builtin RRF because it requires licence
# might want to adjust weights to bias towards knn
async def hybrid_search(
    query: str,
    top_k: int = 5,
    rank_constant: int = 60,
    keyword_weight: float = 1.0,
    vector_weight: float = 1.0,
) -> list[dict]:

    # Retrieve more candidates than the return.
    candidate_count = max(top_k * 4, 20)

    # execute search concurrently
    keyword_results, vector_results = await asyncio.gather(
        keyword_search(
            query,
            candidate_count,
        ),
        vector_search(
            query,
            candidate_count,
        ),
    )

    fused = {}

    # BM25 ranking
    for rank, result in enumerate(
        keyword_results,
        start=1,
    ):
        chunk_id = result["chunk_id"]

        if chunk_id not in fused:
            fused[chunk_id] = {
                **result,
                "score": 0.0,
            }

        # Reciprocal Rank Fusion (RRF) with weight
        fused[chunk_id]["score"] += keyword_weight / (rank_constant + rank)

    # Vector ranking
    for rank, result in enumerate(
        vector_results,
        start=1,
    ):
        chunk_id = result["chunk_id"]

        if chunk_id not in fused:
            fused[chunk_id] = {
                **result,
                "score": 0.0,
            }

        fused[chunk_id]["score"] += vector_weight / (rank_constant + rank)

    results = sorted(
        fused.values(),
        key=lambda result: result["score"],
        reverse=True,
    )

    return results[:top_k]
