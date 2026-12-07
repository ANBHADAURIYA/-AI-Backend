from django.db import models
from django.conf import settings


class Document(models.Model):
    document_id = models.CharField(max_length=255, unique=True)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.document_id


class DocumentChunk(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='chunks')
    chunk_index = models.IntegerField()
    chunk_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['chunk_index']
        unique_together = ['document', 'chunk_index']

    def __str__(self):
        return f"{self.document.document_id} chunk {self.chunk_index}"


class QueryHistory(models.Model):
    ENDPOINT_CHOICES = [
        ('ask_ai', 'Ask AI'),
        ('rag_query', 'RAG Query'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='query_history',
    )
    query_text = models.TextField()
    response_text = models.TextField()
    endpoint_type = models.CharField(max_length=20, choices=ENDPOINT_CHOICES)
    source_chunks = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.endpoint_type} by {self.user} at {self.created_at}"
