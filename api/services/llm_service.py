import anthropic
from django.conf import settings

ASK_AI_TEMPLATE = """You are a helpful AI assistant. Answer the following question clearly and accurately.

Question: {user_prompt}

Provide a detailed, well-structured response."""

RAG_TEMPLATE = """You are a helpful AI assistant. Use ONLY the context provided below to answer the question.
If the context does not contain enough information, say so explicitly.

Context:
{context}

Question: {query}

Answer based on the provided context."""


class LLMService:
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            self._client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        return self._client

    def _call(self, prompt: str) -> str:
        client = self._get_client()
        message = client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text

    def ask_ai(self, user_prompt: str) -> str:
        prompt = ASK_AI_TEMPLATE.format(user_prompt=user_prompt)
        return self._call(prompt)

    def rag_generate(self, query: str, context: str) -> str:
        prompt = RAG_TEMPLATE.format(context=context, query=query)
        return self._call(prompt)


llm_service = LLMService()
