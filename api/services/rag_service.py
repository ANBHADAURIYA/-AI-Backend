from .embedding_service import embed, embed_one
from .vector_store import FAISSVectorStore
from .llm_service import llm_service

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list:
    """
    Sliding-window character-level chunking.
    size=500 chars, overlap=50 chars.
    Splits on paragraph/sentence/word boundaries first to avoid mid-word cuts.
    """
    # Normalise line endings
    text = text.strip()
    if not text:
        return []

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))

        # If we're not at the end, try to break on a natural boundary
        if end < len(text):
            for sep in ('\n\n', '\n', '. ', ' '):
                boundary = text.rfind(sep, start, end)
                if boundary != -1 and boundary > start:
                    end = boundary + len(sep)
                    break

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end - overlap if end - overlap > start else end

    return chunks


def ingest_document(document_id: str, content: str):
    """
    Chunk content, embed each chunk, store in FAISS + DB.
    Returns the number of chunks created.
    """
    from api.models import Document, DocumentChunk

    chunks = chunk_text(content)
    if not chunks:
        return 0

    # Persist document and chunks to DB
    doc = Document.objects.create(document_id=document_id, content=content)
    db_chunks = [
        DocumentChunk(document=doc, chunk_index=i, chunk_text=c)
        for i, c in enumerate(chunks)
    ]
    DocumentChunk.objects.bulk_create(db_chunks)

    # Embed and store in FAISS
    embeddings = embed(chunks)
    metadata = [
        {'document_id': document_id, 'chunk_index': i, 'chunk_text': c}
        for i, c in enumerate(chunks)
    ]
    store = FAISSVectorStore.get_instance()
    store.add(embeddings, metadata)

    return len(chunks)


def rag_query(query_text: str, top_k: int = 5) -> dict:
    """
    Retrieve top_k relevant chunks, build context, call LLM, return answer + sources.
    """
    store = FAISSVectorStore.get_instance()
    query_embedding = embed_one(query_text)
    retrieved = store.search(query_embedding, top_k=top_k)

    if not retrieved:
        return {
            'answer': 'No documents have been ingested yet. Please ingest documents before querying.',
            'source_chunks': [],
        }

    context = '\n\n---\n\n'.join(c['chunk_text'] for c in retrieved)
    answer = llm_service.rag_generate(query_text, context)

    source_chunks = [
        {'document_id': c['document_id'], 'chunk_text': c['chunk_text']}
        for c in retrieved
    ]

    return {'answer': answer, 'source_chunks': source_chunks}
