import io

from app import create_app
from config import TestingConfig


def test_home_page():
    app = create_app(TestingConfig)
    client = app.test_client()

    response = client.get("/")
    assert response.status_code == 200
    assert b"CompressX" in response.data


def test_health_endpoint():
    app = create_app(TestingConfig)
    client = app.test_client()

    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_compress_download_and_decompress_api():
    app = create_app(TestingConfig)
    client = app.test_client()

    compressed = client.post("/api/compress", json={"text": "BANANA"})
    assert compressed.status_code == 200
    data = compressed.get_json()
    assert data["round_trip_valid"] is True
    assert data["container_bytes"] > 0
    assert data["download_url"].startswith("/api/download/")

    download = client.get(data["download_url"])
    assert download.status_code == 200
    assert download.mimetype == "application/octet-stream"

    restored = client.post(
        "/api/decompress",
        data={"file": (io.BytesIO(download.data), "BANANA.cxh")},
        content_type="multipart/form-data",
    )
    assert restored.status_code == 200
    assert restored.get_json()["text"] == "BANANA"


def test_api_rejects_invalid_upload_type():
    app = create_app(TestingConfig)
    client = app.test_client()
    response = client.post(
        "/api/upload",
        data={"file": (io.BytesIO(b"BANANA"), "data.bin")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
