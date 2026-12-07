from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import (
    UserRegistrationSerializer,
    UserLoginSerializer,
    AskAISerializer,
    RAGQuerySerializer,
    IngestDocSerializer,
    QueryHistorySerializer,
)
from .models import Document, QueryHistory
from .pagination import StandardPagination
from .services.llm_service import llm_service
from .services import rag_service


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            'message': 'User registered successfully.',
            'username': user.username,
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        })


# ---------------------------------------------------------------------------
# AI endpoints
# ---------------------------------------------------------------------------

class AskAIView(APIView):
    """POST /api/ask-ai — LLM Q&A with a fixed prompt template."""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = AskAISerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        prompt = serializer.validated_data['prompt']

        try:
            response_text = llm_service.ask_ai(prompt)
        except Exception as exc:
            return Response(
                {'error': f'LLM call failed: {str(exc)}'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # Save to query history (user may be anonymous)
        user = request.user if request.user.is_authenticated else None
        QueryHistory.objects.create(
            user=user,
            query_text=prompt,
            response_text=response_text,
            endpoint_type='ask_ai',
        )

        return Response({'response': response_text})


class IngestDocView(APIView):
    """POST /api/ingest-doc — chunk document, embed, store in FAISS."""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = IngestDocSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        document_id = serializer.validated_data['document_id']
        content = serializer.validated_data['content']

        if Document.objects.filter(document_id=document_id).exists():
            return Response(
                {'error': f"document_id '{document_id}' already exists. Use a unique ID."},
                status=status.HTTP_409_CONFLICT,
            )

        try:
            chunk_count = rag_service.ingest_document(document_id, content)
        except Exception as exc:
            return Response(
                {'error': f'Ingestion failed: {str(exc)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response({
            'status': 'success',
            'document_id': document_id,
            'chunk_count': chunk_count,
        }, status=status.HTTP_201_CREATED)


class RAGQueryView(APIView):
    """POST /api/rag-query — retrieve relevant chunks, generate answer."""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RAGQuerySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        query_text = serializer.validated_data['query']

        try:
            result = rag_service.rag_query(query_text)
        except Exception as exc:
            return Response(
                {'error': f'RAG query failed: {str(exc)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # Save to query history
        user = request.user if request.user.is_authenticated else None
        QueryHistory.objects.create(
            user=user,
            query_text=query_text,
            response_text=result['answer'],
            endpoint_type='rag_query',
            source_chunks=result['source_chunks'],
        )

        return Response({
            'answer': result['answer'],
            'source_chunks': result['source_chunks'],
        })


class QueryHistoryView(APIView):
    """GET /api/query-history — paginated list of the requester's AI query history."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = QueryHistory.objects.filter(user=request.user)
        paginator = StandardPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = QueryHistorySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
