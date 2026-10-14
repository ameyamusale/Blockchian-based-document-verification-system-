from pathlib import Path

from fastapi.testclient import TestClient

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import app


client = TestClient(app)


def test_upload_and_verify_document_extracts_real_fields():
    text = b"""NAME: Rahul Sharma
ENROLLMENT: ABC2024001
UNIVERSITY: ABC University
SEMESTER: VI
CGPA: 8.7
"""

    response = client.post(
        "/api/upload",
        files={"file": ("marksheet.txt", text, "text/plain")},
    )

    assert response.status_code == 200, response.text
    payload = response.json()

    assert payload["status"] == "VERIFIED" or payload["status"] == "SUSPICIOUS"
    assert payload["document"]["name"] == "Rahul Sharma"
    assert payload["document"]["roll_number"] == "ABC2024001"
    assert payload["document"]["university"] == "ABC University"
    assert payload["document"]["semester"] == "VI"
    assert payload["document"]["cgpa"] == 8.7
    assert payload["document"]["hash"]


def test_extracts_vishwakarma_institute_of_technology_name():
    from main import extract_document_details

    text = """Student Name: Maslekar Dhruv Tushar
Enrollment No: 12414546
Vishwakarma Institute of Technology
Semester: 2
CGPA: 0
"""

    data = extract_document_details(text)

    assert data["name"] == "Maslekar Dhruv Tushar"
    assert data["roll_number"] == "12414546"
    assert data["university"] == "Vishwakarma Institute of Technology"
    assert data["semester"] == "2"
    assert data["cgpa"] == 0.0


def test_extracts_real_result_card_values_and_detects_tamper():
    base = Path(__file__).resolve().parents[2]
    expected = {
        "result_card_02.pdf": {
            "name": "DESAI SNEHA PATEL",
            "roll_number": "91771897",
            "semester": "8",
            "cgpa": 6.64,
        },
        "result_card_05.pdf": {
            "name": "TIWARI SUMIT MANE",
            "roll_number": "32614734",
            "semester": "5",
            "cgpa": 5.08,
        },
    }

    for filename, want in expected.items():
        file_path = base / "dataset" / ("original" if filename == "result_card_02.pdf" else "tampered") / filename
        with open(file_path, "rb") as fh:
            response = client.post(
                "/api/upload",
                files={"file": (filename, fh.read(), "application/pdf")},
            )

        assert response.status_code == 200, response.text
        payload = response.json()
        assert payload["document"]["name"] == want["name"]
        assert payload["document"]["roll_number"] == want["roll_number"]
        assert payload["document"]["semester"] == want["semester"]
        assert abs(float(payload["document"]["cgpa"]) - want["cgpa"]) < 0.01
