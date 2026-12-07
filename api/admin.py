from django.contrib import admin
from .models import Document, DocumentChunk, QueryHistory


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('document_id', 'created_at')
    search_fields = ('document_id',)


@admin.register(DocumentChunk)
class DocumentChunkAdmin(admin.ModelAdmin):
    list_display = ('document', 'chunk_index', 'created_at')
    list_filter = ('document',)


@admin.register(QueryHistory)
class QueryHistoryAdmin(admin.ModelAdmin):
    list_display = ('endpoint_type', 'user', 'created_at')
    list_filter = ('endpoint_type', 'user')
    search_fields = ('query_text',)
