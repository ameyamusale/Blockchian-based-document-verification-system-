"""PDF rendering and image enhancement helpers for OCR."""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional


def pdf_to_images(
    pdf_path: str,
    output_dir: Optional[str] = None,
    dpi: int = 300,
    poppler_path: Optional[str] = None,
) -> List[str]:
    """Render every PDF page to a high-resolution PNG for OCR.

    Poppler is resolved from PATH by default. Set POPPLER_PATH when it is
    installed in a non-standard location. The caller owns output_dir cleanup.
    """
    try:
        from pdf2image import convert_from_path
    except ImportError as exc:
        raise RuntimeError("pdf2image is required to render scanned PDFs") from exc

    if not 72 <= dpi <= 600:
        raise ValueError("dpi must be between 72 and 600")

    if output_dir is None:
        output_dir = os.path.abspath("uploads/pages")
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    resolved_poppler = poppler_path or os.getenv("POPPLER_PATH") or None
    pages = convert_from_path(str(pdf_path), poppler_path=resolved_poppler, dpi=dpi)

    image_paths: List[str] = []
    for index, page in enumerate(pages, start=1):
        image_path = output_path / f"page_{index}.png"
        page.save(image_path, "PNG")
        image_paths.append(str(image_path))
    return image_paths


def preprocess_image(image_path: str, output_path: Optional[str] = None) -> str:
    """Create an OCR-friendly grayscale, contrast-enhanced image.

    Pillow is used because it is already part of the PDF/image workflow; this
    avoids making OpenCV a mandatory dependency. The original image is kept
    unchanged so OCR can compare both versions and choose the better result.
    """
    try:
        from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    except ImportError as exc:  # pragma: no cover - Pillow is a runtime dependency
        raise RuntimeError("Pillow is required for image preprocessing") from exc

    source = Path(image_path)
    if output_path is None:
        output_path = str(source.with_name(f"{source.stem}_enhanced.png"))

    with Image.open(source) as opened:
        image = ImageOps.exif_transpose(opened).convert("L")
        image = ImageOps.autocontrast(image, cutoff=1)

        # Small scans benefit from upscaling before text detection/recognition.
        min_dimension = min(image.size)
        if min_dimension < 1200:
            scale = min(2.0, 1200 / max(1, min_dimension))
            image = image.resize(
                (max(1, round(image.width * scale)), max(1, round(image.height * scale))),
                Image.Resampling.LANCZOS,
            )

        image = image.filter(ImageFilter.MedianFilter(size=3))
        image = ImageEnhance.Contrast(image).enhance(1.35)
        image = ImageEnhance.Sharpness(image).enhance(1.4)
        image.save(output_path, format="PNG", optimize=True)

    return str(output_path)
