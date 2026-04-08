def extract_text_from_image_bytes(data: bytes) -> str:
    try:
        import pytesseract
        from PIL import Image
        from io import BytesIO
        image = Image.open(BytesIO(data))
        text = pytesseract.image_to_string(image)
        return text or ""
    except Exception:
        return ""



