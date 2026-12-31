import asyncio

from django.utils import timezone

from documents.models import Document, DocumentChunk
from documents.services.chunker import chunk_pages
from documents.services.indexing import index_document
from documents.services.parser import parse_pdf

# synchronous ingestion, moved to async bellow
# def process_document(document: Document):
#     document.status = Document.Status.PROCESSING
#     document.save(update_fields=["status"])

#     try:
#         pages = parse_pdf(document.file.path)

#         chunks = chunk_pages(pages)

#         DocumentChunk.objects.bulk_create([
#             DocumentChunk(
#                 document=document,
#                 text=chunk["text"],
#                 page_number=chunk["page_number"],
#                 chunk_index=chunk["chunk_index"],
#             )
#             for chunk in chunks
#         ])

#         document.page_count = len(pages)
#         document.status = Document.Status.READY
#         document.processed_at = timezone.now()
#         index_document(document)
#         document.save(
#             update_fields=[
#                 "page_count",
#                 "status",
#                 "processed_at",
#             ]
#         )

#     except Exception:
#         document.status = Document.Status.FAILED
#         document.save(update_fields=["status"])
#         raise


async def process_document(document):
    document.status = Document.Status.PROCESSING
    await document.asave(update_fields=["status"])

    try:
        # synchronous file/CPU work outside event loop
        pages = await asyncio.to_thread(
            parse_pdf,
            document.file.path,
        )

        chunks = await asyncio.to_thread(
            chunk_pages,
            pages,
        )

        chunk_objects = [
            DocumentChunk(
                document=document,
                text=chunk["text"],
                page_number=chunk["page_number"],
                chunk_index=chunk["chunk_index"],
            )
            for chunk in chunks
        ]

        await DocumentChunk.objects.abulk_create(
            chunk_objects
        )

        # Network I/O, async
        await index_document(document)

        document.page_count = len(pages)
        document.status = Document.Status.READY
        document.processed_at = timezone.now()

        await document.asave(
            update_fields=[
                "page_count",
                "status",
                "processed_at",
            ]
        )

    except Exception:
        document.status = Document.Status.FAILED
        await document.asave(
            update_fields=["status"]
        )
        raise