from django.shortcuts import get_list_or_404, get_object_or_404
from ninja import File, Router, Status

from .models import Document, DocumentChunk
from .schemas import DocumentChunkOut, DocumentFile, DocumentIn, DocumentOut
from .services.processor import process_document

router = Router(tags=["documents"])


@router.post("/", response={201: DocumentOut})
def create_document(request, payload: DocumentIn, file: File[DocumentFile]):
    document = Document.objects.create(
        file=file,
        filename=payload.filename or file.filename,
        title=payload.title or None,
    )
    process_document(document)
    return Status(201, document)


@router.get("/", response=list[DocumentOut])
def list_documents(request):
    return Document.objects.order_by("id")


@router.get("/{document_id}", response=DocumentOut)
def get_document(request, document_id: int):
    return get_object_or_404(Document, id=document_id)


@router.get("/{document_id}/chunks", response=list[DocumentChunkOut])
def get_document_chunks(request, document_id: int):
    return get_list_or_404(DocumentChunk, document_id=document_id)


# TODO
# POST /search
# POST /ask


# @router.post("/", response={201: DocumentOut})
# def create_project(request, payload: DocumentIn):
#     return Status(201, Document.objects.create(**payload.dict()))
