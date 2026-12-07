import numpy as np

_model = None
EMBEDDING_MODEL = 'all-MiniLM-L6-v2'
EMBEDDING_DIM = 384


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model


def embed(texts: list) -> np.ndarray:
    """Return a float32 numpy array of shape (len(texts), 384)."""
    model = _get_model()
    embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
    return embeddings.astype(np.float32)


def embed_one(text: str) -> np.ndarray:
    """Return a float32 numpy array of shape (1, 384)."""
    return embed([text])
