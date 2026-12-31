from django.conf import settings

from core.llm import llm_client
from documents.services.retrieval import hybrid_search


def build_context(chunks: list[dict]) -> str:
    context_parts = []

    for i, chunk in enumerate(chunks, start=1):
        context_parts.append(
            f"""
[SOURCE {i}]
Document: {chunk["filename"]}
Page: {chunk["page_number"]}

{chunk["text"]}
""".strip()
        )

    return "\n\n".join(context_parts)


async def answer_question(
    question: str,
    top_k: int = 5,
) -> dict:

    chunks = await hybrid_search(
        question,
        top_k=top_k,
    )

    if not chunks:
        return {
            "answer": (
                "I could not find relevant information in the indexed documents."
            ),
            "sources": [],
        }

    context = build_context(chunks)

    response = await llm_client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=[
            {
                "role": "system",
                "content": """
You are a document research assistant.

Answer the user's question using only the provided
document sources.

Rules:
- Do not use outside knowledge.
- Do not invent information.
- If the sources do not contain enough information,
  say so clearly.
- Cite supporting sources using [SOURCE N].
- Distinguish clearly between what the sources state
  and any uncertainty.
- Only attribute a fact to a specific person, project, organization,
  or event when the provided sources explicitly support that
  relationship.
- Do not combine separate facts from different passages unless
  the sources support the connection.
- When making an inference rather than reporting an explicit fact,
  label it clearly as an inference.
""".strip(),
            },
            {
                "role": "user",
                "content": f"""
DOCUMENT SOURCES

{context}

QUESTION

{question}
""".strip(),
            },
        ],
    )

    answer = response.choices[0].message.content

    return {
        "answer": answer,
        "sources": chunks,
    }
