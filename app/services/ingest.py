import io
from typing import Tuple, Dict, Any

from fastapi import UploadFile

from ..utils.pdf import extract_text_from_pdf_bytes
from ..utils.ocr import extract_text_from_image_bytes


SUPPORTED_MIME = {
    "application/pdf": "pdf",
    "image/png": "image",
    "image/jpeg": "image",
    "image/jpg": "image",
    "image/tiff": "image",
}


async def extract_text_from_upload(file: UploadFile) -> Tuple[str, Dict[str, Any]]:
    content = await file.read()
    mime = file.content_type or ""

    if mime not in SUPPORTED_MIME:
        raise ValueError(f"Unsupported content type: {mime}")

    if SUPPORTED_MIME[mime] == "pdf":
        # Extract actual text from PDF documents
        text = extract_text_from_pdf_bytes(content)
    else:
        # For any image, just return "image"
        text = "image"

    metadata = {"filename": file.filename, "mime": mime, "size_bytes": len(content)}
    return text, metadata



