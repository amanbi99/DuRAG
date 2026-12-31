from django.shortcuts import get_list_or_404, get_object_or_404
from ninja import File, Router, Status

from documents.services.processor import process_document
from documents.services.rag import answer_question
from documents.services.retrieval import hybrid_search, keyword_search, vector_search

from .models import Document, DocumentChunk
from .schemas import (
    AskIn,
    AskOut,
    DocumentChunkOut,
    DocumentFile,
    DocumentIn,
    DocumentOut,
    SearchIn,
    SearchOut,
)

documents_router = Router(tags=["Documents"])
intelligence_router = Router(tags=["Intelligence"])


@documents_router.post("/", response={201: DocumentOut})
def create_document(request, payload: DocumentIn, file: File[DocumentFile]):
    document = Document.objects.create(
        file=file,
        filename=payload.filename or file.filename,
        title=payload.title or None,
    )
    process_document(document)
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


@intelligence_router.post("/ask",response=AskOut)
async def ask(request, payload: AskIn):

    return await answer_question(
        question=payload.question,
        top_k=payload.top_k,
    )

# TODO

# human in the loop, ocr, more intelegence


# @router.post("/", response={201: DocumentOut})
# def create_project(request, payload: DocumentIn):
#     return Status(201, Document.objects.create(**payload.dict()))
