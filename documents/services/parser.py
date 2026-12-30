import pymupdf


def parse_pdf(file_path: str) -> list[dict]:
    document = pymupdf.open(file_path)

    pages = []

    try:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text")

            if not text.strip():
                continue

            pages.append({
                "page_number": page_number,
                "text": text.strip(),
            })

        return pages

    finally:
        document.close()