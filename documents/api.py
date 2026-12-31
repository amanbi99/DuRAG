from django.shortcuts import get_list_or_404, get_object_or_404
from django.utils import timezone
from ninja import File, Router, Status

from documents.services.extraction import extract_document
from documents.services.extraction_schemas import DocumentExtraction
from documents.services.processor import process_document
from documents.services.rag import answer_question
from documents.services.retrieval import hybrid_search, keyword_search, vector_search

from .models import Document, DocumentChunk, Extraction
from .schemas import (
    AskIn,
    AskOut,
    DocumentChunkOut,
    DocumentFile,
    DocumentIn,
    DocumentOut,
    ExtractionOut,
    ReviewIn,
    SearchIn,
    SearchOut,
)

documents_router = Router(tags=["Documents"])
intelligence_router = Router(tags=["Intelligence"])


@documents_router.post("/", response={201: DocumentOut})
async def create_document(request, payload: DocumentIn, file: File[DocumentFile]):
    document = await Document.objects.acreate(
        file=file,
        filename=payload.filename or file.filename,
        title=payload.title or None,
    )
    await process_document(document)
    return Status(201, document)


@documents_router.get("/", response=list[DocumentOut])
def list_documents(request):
    return Document.objects.order_by("id")


# moved here because of routing conflict, fixed now with separate router
@intelligence_router.post("/search", response=SearchOut)
async def search(request, payload: SearchIn):
    if payload.mode == "keyword":
        results = await keyword_search(
            payload.query,
            payload.top_k,
        )

    elif payload.mode == "vector":
        results = await vector_search(
            payload.query,
            payload.top_k,
        )

    else:
        results = await hybrid_search(
            payload.query,
            payload.top_k,
        )

    return {
        "query": payload.query,
        "mode": payload.mode,
        "results": results,
    }


@documents_router.get("/{document_id}", response=DocumentOut)
def get_document(request, document_id: int):
    return get_object_or_404(Document, id=document_id)


@documents_router.get("/{document_id}/chunks", response=list[DocumentChunkOut])
def get_document_chunks(request, document_id: int):
    return get_list_or_404(DocumentChunk, document_id=document_id)


@intelligence_router.post("/ask", response=AskOut)
async def ask(request, payload: AskIn):

    return await answer_question(
        question=payload.question,
        top_k=payload.top_k,
    )


@intelligence_router.get("/extractions/{document_id}", response=list[ExtractionOut])
async def get_extraction(request, document_id: int):

    extractions = [
        extraction
        async for extraction in Extraction.objects.filter(
            document_id=document_id
        ).order_by("id")
    ]
    # extraction = await Extraction.objects.aget(document_id=document_id)
    return extractions


@intelligence_router.post("/extractions/{document_id}", response={201: ExtractionOut})
async def extract(request, document_id: int):
    document = await Document.objects.aget(id=document_id)

    extraction_data = await extract_document(document)

    extraction = await Extraction.objects.acreate(
        document=document,
        data=extraction_data.model_dump(),
    )

    return Status(201, extraction)


# @intelligence_router.get(
#     "/extractions/{extraction_id}/review",
#     response=ReviewDraftOut,
# )
# async def get_review_draft(
#     request,
#     extraction_id: int,
# ):
#     extraction = await Extraction.objects.aget(id=extraction_id)

#     return {
#         "status": extraction.status,
#         "notes": extraction.reviewer_notes,
#         "data": (
#             extraction.reviewed_data
#             if extraction.reviewed_data is not None
#             else extraction.data
#         ),
#     }


@intelligence_router.post("/extractions/{extraction_id}/review", response=ExtractionOut)
async def review_extraction(request, extraction_id: int, payload: ReviewIn):

    extraction = await Extraction.objects.aget(id=extraction_id)

    # if extraction.status != Extraction.Status.PENDING:
    #     return 409, {
    #         "detail": "Extraction has already been reviewed."
    #     }

    if payload.data is not None:
        validated_data = DocumentExtraction.model_validate(payload.data)

        extraction.reviewed_data = validated_data.model_dump()

    extraction.status = payload.status
    extraction.reviewer_notes = payload.notes
    extraction.reviewed_at = timezone.now()

    await extraction.asave(
        update_fields=[
            "reviewed_data",
            "status",
            "reviewer_notes",
            "reviewed_at",
        ]
    )

    return extraction


# TODO

# human in the loop, ocr, more intelegence


# @router.post("/", response={201: DocumentOut})
# def create_project(request, payload: DocumentIn):
#     return Status(201, Document.objects.create(**payload.dict()))
