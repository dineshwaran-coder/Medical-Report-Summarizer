from typing import List


def extract_text_from_pdf_bytes(data: bytes) -> str:
    try:
        from pdfminer.high_level import extract_text
        from io import BytesIO
        return extract_text(BytesIO(data)) or ""
    except Exception:
        # fallback to PyPDF2 minimal
        try:
            from PyPDF2 import PdfReader
            from io import BytesIO
            reader = PdfReader(BytesIO(data))
            pages: List[str] = []
            for p in reader.pages:
                pages.append(p.extract_text() or "")
            return "\n".join(pages)
        except Exception:
            return ""



