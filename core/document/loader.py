from pathlib import Path

import fitz  # PyMuPDF

ALLOWED_EXTENSIONS = {"pdf", "jpg", "jpeg", "png", "tiff", "tif"}
MIN_NATIVE_TEXT_LEN = 50


async def load_document(content: bytes, filename: str) -> tuple[str, str]:
    """
    Carrega documento e extrai texto. Retorna (texto, método).
    método: "native_pdf" | "ocr_pdf" | "ocr_image"
    """
    ext = Path(filename).suffix.lower().lstrip(".")

    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Formato não suportado: {ext}")

    if ext == "pdf":
        return await _load_pdf(content)

    return await _load_image(content, ext)


async def _load_pdf(content: bytes) -> tuple[str, str]:
    doc = fitz.open(stream=content, filetype="pdf")
    pages_text = [page.get_text() for page in doc]
    text = "\n".join(pages_text).strip()

    if len(text) >= MIN_NATIVE_TEXT_LEN:
        return text, "native_pdf"

    # PDF escaneado — fallback para OCR
    from core.document.ocr import ocr_pdf

    text = await ocr_pdf(content)
    return text, "ocr_pdf"


async def _load_image(content: bytes, ext: str) -> tuple[str, str]:
    from core.document.ocr import ocr_image_bytes

    text = await ocr_image_bytes(content, ext)
    return text, "ocr_image"
