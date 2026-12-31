from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, Literal

from ninja import Schema, UploadedFile
from pydantic import AfterValidator
from pydantic_core import PydanticCustomError

MAX_UPLOAD_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".txt", ".md"}


def check_upload(file: UploadedFile) -> UploadedFile:
    if file.size > MAX_UPLOAD_SIZE:
        raise PydanticCustomError("file_too_large", "Files can be at most 5 MB")
    if Path(file.name).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise PydanticCustomError(
            "file_type", "Only PDF, PNG, JPEG and text files are allowed"
        )
    return file


DocumentFile = Annotated[UploadedFile, AfterValidator(check_upload)]


class DocumentIn(Schema):
    title: str | None = None
    filename: str | None = None


class DocumentOut(Schema):
    id: int
    title: str
    filename: str
    status: str
    page_count: int | None
    created_at: datetime
    processed_at: datetime | None
    url: str

    @staticmethod
    def resolve_url(obj, context):
        return context["request"].build_absolute_uri(obj.file.url)


# class DocumentChunkIn(Schema):
#     document_id: int
#     text: str
#     page_number: int
#     chunk_index: int


class DocumentChunkOut(Schema):
    id: int
    document_id: int
    text: str
    page_number: int
    chunk_index: int
    created_at: datetime


# using modelschema
# class DocumentOut(ModelSchema):
#     class Meta:
#         model = Document
#         fields = [
#             "id",
#             "title",
#             "filename",
#             "status",
#             "page_count",
#             "created_at",
#             "processed_at",
#         ]


class SearchIn(Schema):
    query: str
    top_k: int = 5

    mode: Literal[
        "keyword",
        "vector",
        "hybrid",
    ] = "hybrid"


class SearchResultOut(Schema):
    chunk_id: int
    document_id: int
    filename: str
    page_number: int
    chunk_index: int
    text: str
    score: float


class SearchOut(Schema):
    query: str
    mode: str
    results: list[SearchResultOut]


class AskIn(Schema):
    question: str
    top_k: int = 5


class AskOut(Schema):
    answer: str
    # reusing existing SearchResultOut instead of creating SourceOut cause they're identical
    sources: list[SearchResultOut]


class ExtractionOut(Schema):
    id: int
    document_id: int
    status: str

    data: dict[str, Any]

    reviewed_data: dict[str, Any] | None

    reviewer_notes: str

    created_at: datetime
    reviewed_at: datetime | None


class ReviewIn(Schema):
    status: Literal["approved", "rejected"]
    notes: str = ""
    data: dict[str, Any] | None = None

class ReviewDraftOut(Schema):
    status: str
    notes: str
    data: dict[str, Any]