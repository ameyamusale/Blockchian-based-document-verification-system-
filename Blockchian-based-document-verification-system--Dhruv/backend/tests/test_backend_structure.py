from pathlib import Path
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import app, extract_document_details


def test_legacy_entrypoint_and_parser_imports_remain_available():
    assert app is not None
    assert callable(extract_document_details)


def test_existing_api_routes_remain_registered():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

    paths = {route.path for route in app.routes}
    assert "/" in paths
    assert "/upload" in paths
    assert "/result" in paths
    assert "/details" in paths
    assert "/api/upload" in paths
    assert "/api/document/{document_id}" in paths
