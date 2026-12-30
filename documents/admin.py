from django.contrib import admin

from .models import Document, DocumentChunk


# Register your models here.
@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "filename",
        "status",
        "page_count",
        "created_at",
    )

    list_filter = ("status",)

    search_fields = ("filename", "title")


@admin.register(DocumentChunk)
class DocumentChunkAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "document",
        "page_number",
        "chunk_index",
    )

    search_fields = ("text",)
