from django.apps import AppConfig


class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'

    def ready(self):
        # Load the FAISS index once at startup so the first request isn't slow.
        # Import is deferred to avoid loading heavy dependencies during test collection.
        try:
            from .services.vector_store import FAISSVectorStore
            FAISSVectorStore.get_instance()
        except Exception:
            # If FAISS hasn't been installed yet (e.g., during pip install), skip gracefully.
            pass
