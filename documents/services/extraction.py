import json

from django.conf import settings
from pydantic import ValidationError

from core.llm import llm_client
from documents.services.extraction_schemas import DocumentExtraction

EXTRACTION_SYSTEM_PROMPT = """
You extract structured information from documents.

GROUNDING RULES:
- Use only information explicitly supported by the document.
- Do not use outside knowledge.
- Do not invent missing information.
- Every extracted item must include supporting evidence.
- Evidence must contain the page number and a short exact passage
  supporting the extraction.
- Empty lists are preferable to invented information.
- Do not infer relationships merely because two entities appear
  in the same document.

ENTITY RULES:
- Do not return duplicate people, organizations, or locations.
- Merge repeated mentions of the same entity.
- A person may have multiple roles.
- Preserve multiple pieces of evidence when useful.

CLAIM RULES:
- A claim is an assertion made by a person, organization, or
  document that could potentially be verified or disputed.
- Do not present a source's assertion as an established fact.
- Record who made the claim when attribution is available.
- Do not infer claims that are not explicitly supported.

OUTPUT RULES:
- Return only valid JSON matching the supplied schema.
- Do not include Markdown code fences.
- Do not include commentary before or after the JSON.
""".strip()


REPAIR_SYSTEM_PROMPT = """
You repair JSON that failed schema validation.

Rules:
- Correct only structural or schema errors.
- Preserve the original extracted information.
- Do not add new facts.
- Do not remove supported facts unless required for schema validity.
- Return only valid JSON.
- Do not use Markdown code fences.
""".strip()


# --------------------------------------------------
# CONTEXT
# --------------------------------------------------


def build_document_context(chunks) -> str:
    parts = []

    for chunk in chunks:
        parts.append(
            f"""
[PAGE {chunk.page_number}]
{chunk.text}
""".strip()
        )

    return "\n\n".join(parts)


# --------------------------------------------------
# GENERATION
# --------------------------------------------------


async def generate_extraction(
    context: str,
) -> str:

    schema = DocumentExtraction.model_json_schema()

    response = await llm_client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=[
            {
                "role": "system",
                "content": EXTRACTION_SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": f"""
Extract information from the following document.

JSON SCHEMA:

{json.dumps(schema)}

DOCUMENT:

{context}
""".strip(),
            },
        ],
    )

    return response.choices[0].message.content


# --------------------------------------------------
# REPAIR
# --------------------------------------------------


async def repair_extraction(
    raw: str,
    validation_error: ValidationError,
) -> str:

    schema = DocumentExtraction.model_json_schema()

    response = await llm_client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=[
            {
                "role": "system",
                "content": REPAIR_SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": f"""
The following JSON failed validation.

EXPECTED SCHEMA:

{json.dumps(schema)}

VALIDATION ERRORS:

{validation_error}

INVALID JSON:

{raw}

Return corrected JSON matching the schema exactly.
""".strip(),
            },
        ],
    )

    return response.choices[0].message.content


# --------------------------------------------------
# ORCHESTRATION
# --------------------------------------------------


async def extract_document(
    document,
) -> DocumentExtraction:

    chunks = [chunk async for chunk in document.chunks.all()]

    context = build_document_context(chunks)

    raw = await generate_extraction(context)

    try:
        return DocumentExtraction.model_validate_json(raw)

    except ValidationError as error:
        repaired = await repair_extraction(
            raw,
            error,
        )

        return DocumentExtraction.model_validate_json(repaired)
