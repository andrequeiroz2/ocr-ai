import io
from typing import Any

import numpy as np
from PIL import Image

_ocr_instance: Any = None


def _get_ocr():
    global _ocr_instance
    if _ocr_instance is None:
        from paddleocr import PaddleOCR
        # use_gpu=False — CPU only conforme decisão de arquitetura
        _ocr_instance = PaddleOCR(use_angle_cls=True, lang="pt", use_gpu=False, show_log=False)
    return _ocr_instance


def _run_ocr(img_array: np.ndarray) -> str:
    ocr = _get_ocr()
    result = ocr.ocr(img_array, cls=True)
    if not result or not result[0]:
        return ""
    lines = [line[1][0] for block in result for line in block if line]
    return "\n".join(lines)


async def ocr_image_bytes(content: bytes, ext: str) -> str:
    if ext in ("tiff", "tif"):
        return await _ocr_tiff(content)

    img = Image.open(io.BytesIO(content)).convert("RGB")
    return _run_ocr(np.array(img))


async def _ocr_tiff(content: bytes) -> str:
    img = Image.open(io.BytesIO(content))
    texts: list[str] = []
    n_frames = getattr(img, "n_frames", 1)

    for frame in range(n_frames):
        img.seek(frame)
        texts.append(_run_ocr(np.array(img.convert("RGB"))))

    return "\n".join(texts)


async def ocr_pdf(content: bytes) -> str:
    from pdf2image import convert_from_bytes

    images = convert_from_bytes(content)
    texts = [_run_ocr(np.array(img)) for img in images]
    return "\n".join(texts)
