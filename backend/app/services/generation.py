import logging
import os
from typing import List, Dict, Any
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

DEFAULT_LLM_MODEL = "gpt-4o-mini"
LLM_MODEL = os.getenv("RAG_LLM_MODEL") or os.getenv("OPENAI_MODEL") or DEFAULT_LLM_MODEL

client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY") or "missing_api_key")


class GenerationService:
    async def generate_response(self, query: str, context_docs: List[Dict[str, Any]]) -> str:
        if not context_docs:
            return "I could not find any relevant information in the uploaded documents to answer your question."

        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is not configured.")

        context_texts = []
        for i, doc in enumerate(context_docs):
            source = doc['metadata'].get('source', 'Unknown source')
            page = doc['metadata'].get('page', 'Unknown page')
            context_texts.append(f"[Citation {i+1} - {source} (Page {page})]:\n{doc['content']}")

        context_block = "\n\n".join(context_texts)

        system_prompt = (
            "You are an enterprise AI assistant specialized in reading retrieved documents and answering questions factually. "
            "You must ONLY use the provided context to answer the user's question. "
            "If the answer is not contained in the context, you must state that you cannot answer based on the provided documents. "
            "Always include inline citations referencing the context block provided (e.g., [Citation 1]). "
            "Do not hallucinate external information."
        )

        user_prompt = f"Context Information:\n{context_block}\n\nQuestion: {query}"

        try:
            response = await client.chat.completions.create(
                model=LLM_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1
            )
            content = response.choices[0].message.content
            if not content:
                raise RuntimeError("LLM returned an empty response.")
            return content
        except Exception as e:
            logger.exception("OpenAI generation failed using model '%s': %s", LLM_MODEL, e)
            raise RuntimeError(f"LLM generation failed: {e}") from e


generation_service = GenerationService()
