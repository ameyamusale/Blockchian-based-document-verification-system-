from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import document_pipeline


def test_text_file_uses_common_pipeline(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text("NAME: Test Student\\nCGPA: 8.2", encoding="utf-8")

    result = document_pipeline.extract_document_text(path)

    assert result["extraction_method"] == "plain_text"
    assert "Test Student" in result["raw_text"]
    assert result["warning"] is None


def test_scanned_pdf_falls_back_to_paddleocr(tmp_path, monkeypatch):
    pdf_path = tmp_path / "scan.pdf"
    pdf_path.write_bytes(b"%PDF-test")

    fake_pypdf = SimpleNamespace(
        PdfReader=lambda _: SimpleNamespace(pages=[SimpleNamespace(extract_text=lambda: "")])
    )
    monkeypatch.setitem(sys.modules, "pypdf", fake_pypdf)
    monkeypatch.setattr(document_pipeline, "pdf_to_images", lambda *args, **kwargs: ["page-1.png"])
    monkeypatch.setattr(
        document_pipeline,
        "run_ocr",
        lambda _: {"rec_texts": ["NAME", "Test Student"], "rec_scores": [0.99], "rec_boxes": []},
    )

    result = document_pipeline.extract_document_text(pdf_path)

    assert result["extraction_method"] == "paddleocr_pdf"
    assert "Test Student" in result["raw_text"]
    assert result["rec_scores"] == [0.99]


def test_image_uses_paddleocr(tmp_path, monkeypatch):
    image_path = tmp_path / "scan.png"
    image_path.write_bytes(b"not-a-real-image")
    monkeypatch.setattr(
        document_pipeline,
        "run_ocr",
        lambda _: {"rec_texts": ["CGPA 8.5"], "rec_scores": [0.95], "rec_boxes": []},
    )

    result = document_pipeline.extract_document_text(image_path)

    assert result["extraction_method"] == "paddleocr_image"
    assert result["raw_text"] == "CGPA 8.5"
