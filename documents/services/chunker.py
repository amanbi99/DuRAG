def chunk_pages(
    pages: list[dict],
    chunk_size: int = 300,
    overlap: int = 50,
) -> list[dict]:

    chunks = []
    chunk_index = 0

    for page in pages:
        words = page["text"].split()

        start = 0

        while start < len(words):
            end = start + chunk_size

            chunk_words = words[start:end]

            chunk_text = " ".join(chunk_words)

            chunks.append({
                "page_number": page["page_number"],
                "chunk_index": chunk_index,
                "text": chunk_text,
            })

            chunk_index += 1

            if end >= len(words):
                break

            start += chunk_size - overlap

    return chunks

# TODO
# refine chunker