from django.conf import settings
from elasticsearch.helpers import async_bulk

from core.elasticsearch import es
from documents.services.embeddings import embed_texts

INDEX_NAME = settings.ELASTICSEARCH_INDEX
EMBEDDING_DIMENSIONS = settings.EMBEDDING_DIMENSIONS


async def create_index():
    exists = await es.indices.exists(index=INDEX_NAME)

    if exists:
        return

    await es.indices.create(
        index=INDEX_NAME,
        mappings={
            "properties": {
                "chunk_id": {"type": "integer"},
                "document_id": {"type": "integer"},
                "filename": {
                    "type": "keyword"  # exact search
                },
                "page_number": {"type": "integer"},
                "chunk_index": {"type": "integer"},
                "text": {
                    "type": "text"  # natural language. lexical/full-text search
                },
                "embedding": {
                    "type": "dense_vector",  # indexed for similarity search
                    "dims": EMBEDDING_DIMENSIONS,
                    "index": True,
                    "similarity": "cosine",
                },
            }
        },
    )


# single chunch index
async def index_chunk(
    chunk,
    embedding: list[float],
):
    await es.index(
        index=INDEX_NAME,
        id=chunk.id,
        document={
            "chunk_id": chunk.id,
            "document_id": chunk.document_id,
            "filename": chunk.document.filename,
            "page_number": chunk.page_number,
            "chunk_index": chunk.chunk_index,
            "text": chunk.text,
            "embedding": embedding,
        },
    )


# index document (handles embedding here)

async def index_document(document):
    chunks = [
        chunk
        async for chunk in document.chunks.all()
    ]

    if not chunks:
        return 0

    texts = [chunk.text for chunk in chunks]

    embeddings = await embed_texts(texts)

    if len(chunks) != len(embeddings):
        raise ValueError(
            f"Chunk/embedding mismatch: "
            f"{len(chunks)} chunks, "
            f"{len(embeddings)} embeddings"
        )

    actions = []

    for chunk, embedding in zip(chunks, embeddings):
        actions.append({
            "_index": INDEX_NAME,
            "_id": chunk.id,
            "_source": {
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "filename": document.filename,
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,
                "text": chunk.text,
                "embedding": embedding,
            },
        })

    await delete_document_index(document.id) # clear existing indecies for document incase of reindex
    success_count, errors = await async_bulk(
        es,
        actions,
        raise_on_error=False,
    )

    if errors:
        raise RuntimeError(
            f"Failed to index {len(errors)} chunks"
        )

    return success_count


# delete all index with document id

async def delete_document_index(document_id: int):
    await es.delete_by_query(
        index=INDEX_NAME,
        query={
            "term": {
                "document_id": document_id
            }
        },
        conflicts="proceed",
        refresh=True,
    )