from django.utils import timezone

from documents.models import Document, DocumentChunk
from documents.services.chunker import chunk_pages
from documents.services.parser import parse_pdf


def process_document(document: Document):
    document.status = Document.Status.PROCESSING
    document.save(update_fields=["status"])

    try:
        pages = parse_pdf(document.file.path)

        chunks = chunk_pages(pages)

        DocumentChunk.objects.bulk_create([
            DocumentChunk(
                document=document,
                text=chunk["text"],
                page_number=chunk["page_number"],
                chunk_index=chunk["chunk_index"],
            )
            for chunk in chunks
        ])

        document.page_count = len(pages)
        document.status = Document.Status.READY
        document.processed_at = timezone.now()

        document.save(
            update_fields=[
                "page_count",
                "status",
                "processed_at",
            ]
        )

    except Exception:
        document.status = Document.Status.FAILED
        document.save(update_fields=["status"])
        raise