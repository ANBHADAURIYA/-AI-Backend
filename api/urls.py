from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    # Auth
    path('auth/register', views.RegisterView.as_view(), name='register'),
    path('auth/login', views.LoginView.as_view(), name='login'),
    path('auth/token/refresh', TokenRefreshView.as_view(), name='token_refresh'),

    # AI endpoints
    path('ask-ai', views.AskAIView.as_view(), name='ask_ai'),
    path('rag-query', views.RAGQueryView.as_view(), name='rag_query'),
    path('ingest-doc', views.IngestDocView.as_view(), name='ingest_doc'),
    path('query-history', views.QueryHistoryView.as_view(), name='query_history'),
]
