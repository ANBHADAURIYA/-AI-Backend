import json
import os
import numpy as np
from pathlib import Path
from django.conf import settings

from .embedding_service import EMBEDDING_DIM

INDEX_FILE = 'index.faiss'
META_FILE = 'metadata.json'


class FAISSVectorStore:
    _instance = None

    def __init__(self):
        self._index = None
        self._metadata: list = []
        self._store_dir: Path = settings.FAISS_STORE_DIR
        self._store_dir.mkdir(parents=True, exist_ok=True)
        self._load()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _index_path(self):
        return str(self._store_dir / INDEX_FILE)

    def _meta_path(self):
        return str(self._store_dir / META_FILE)

    def _load(self):
        import faiss
        idx_path = self._index_path()
        meta_path = self._meta_path()
        if os.path.exists(idx_path) and os.path.exists(meta_path):
            self._index = faiss.read_index(idx_path)
            with open(meta_path, 'r', encoding='utf-8') as f:
                self._metadata = json.load(f)
        else:
            self._index = faiss.IndexFlatL2(EMBEDDING_DIM)
            self._metadata = []

    def _save(self):
        import faiss
        faiss.write_index(self._index, self._index_path())
        with open(self._meta_path(), 'w', encoding='utf-8') as f:
            json.dump(self._metadata, f, ensure_ascii=False)

    def add(self, embeddings: np.ndarray, metadata: list):
        """Add embeddings and their metadata dicts to the index."""
        self._index.add(embeddings)
        self._metadata.extend(metadata)
        self._save()

    def search(self, query_embedding: np.ndarray, top_k: int = 5) -> list:
        """Return top_k metadata dicts closest to query_embedding."""
        if self._index.ntotal == 0:
            return []
        k = min(top_k, self._index.ntotal)
        distances, indices = self._index.search(query_embedding, k)
        results = []
        for idx in indices[0]:
            if idx != -1 and idx < len(self._metadata):
                results.append(self._metadata[idx])
        return results

    def total(self) -> int:
        return self._index.ntotal if self._index else 0
