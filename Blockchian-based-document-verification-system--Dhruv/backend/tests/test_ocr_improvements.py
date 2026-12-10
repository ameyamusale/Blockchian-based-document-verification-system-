from pathlib import Path
import sys
from types import SimpleNamespace

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import document_pipeline, field_extractor, ocr_service, preprocessing


def test_preprocessing_creates_enhanced_image(tmp_path):
    source = tmp_path / "scan.png"
    Image.new("RGB", (500, 700), "white").save(source)

    enhanced = preprocessing.preprocess_image(str(source), str(tmp_path / "enhanced.png"))

    assert Path(enhanced).exists()
    with Image.open(enhanced) as image:
        assert image.mode == "L"
        assert image.width >= 1000


def test_ocr_chooses_higher_confidence_variant(monkeypatch, tmp_path):
    source = tmp_path / "scan.png"
    Image.new("RGB", (600, 800), "white").save(source)

    class FakeEngine:
        def __init__(self):
            self.calls = 0

        def predict(self, _path):
            self.calls += 1
            score = 0.60 if self.calls == 1 else 0.96
            return [{"rec_texts": ["CGPA 8.25"], "rec_scores": [score], "rec_boxes": []}]

    monkeypatch.setattr(ocr_service, "ocr", FakeEngine())
    result = ocr_service.extract_text(str(source))

    assert result["rec_scores"] == [0.96]
    assert result["preprocessing_used"] is True


def test_ocr_result_supports_json_string_wrapper():
    wrapped = SimpleNamespace(json='{"res": {"rec_texts": ["Name: A Student"], "rec_scores": [0.9]}}')
    normalized = ocr_service._as_mapping(wrapped)
    assert normalized["rec_texts"] == ["Name: A Student"]


def test_subject_extraction_handles_full_ocr_rows():
    result = field_extractor.extract_fields([
        "EE2302 POWER ELECTRONICS 3 B",
        "EE2402 RENEWABLE ENERGY SYSTEMS 2 B+",
    ])

    assert [subject["code"] for subject in result["subjects"]] == ["EE2302", "EE2402"]
    assert result["subjects"][0]["grade"] == "B"
    assert result["subjects"][1]["grade"] == "B+"


def test_token_join_uses_real_newlines():
    assert document_pipeline._join_tokens(["NAME: A Student", "CGPA: 8.2"]) == "NAME: A Student\nCGPA: 8.2"


def test_missing_identity_fields_are_not_guessed():
    from app.services.document_parser import extract_document_details

    result = extract_document_details("Some unrelated text with the word student")

    assert result["name"] is None
    assert result["university"] is None


def test_legacy_paddleocr_rows_are_supported():
    class LegacyEngine:
        def ocr(self, _path):
            return [[[[0, 0, 10, 10], ("CGPA 8.25", 0.93)]]]

    result = ocr_service._run_once(LegacyEngine(), "unused.png")

    assert result["rec_texts"] == ["CGPA 8.25"]
    assert result["rec_scores"] == [0.93]
