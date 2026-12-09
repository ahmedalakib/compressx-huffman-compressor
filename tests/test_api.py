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


def test_api_rejects_oversized_text_and_corrupt_cxh():
    app = create_app(TestingConfig)
    client = app.test_client()

    oversized = "A" * (TestingConfig.MAX_CONTENT_LENGTH + 1)
    res_big = client.post("/api/compress", json={"text": oversized})
    assert res_big.status_code == 413

    res_empty_cxh = client.post(
        "/api/decompress",
        data={"file": (io.BytesIO(b""), "empty.cxh")},
        content_type="multipart/form-data",
    )
    assert res_empty_cxh.status_code == 400
    assert "empty" in res_empty_cxh.get_json()["error"].lower()

    res_bad_cxh = client.post(
        "/api/decompress",
        data={"file": (io.BytesIO(b"NOTACXHFILE"), "bad.cxh")},
        content_type="multipart/form-data",
    )
    assert res_bad_cxh.status_code == 400


def test_config_debug_and_secret_key(monkeypatch):
    from config import Config, DevelopmentConfig
    assert Config.DEBUG is False
    assert TestingConfig.DEBUG is False
    assert DevelopmentConfig.DEBUG is True
    app = create_app(Config)
    assert app.debug is False


def test_raw_file_compress_and_decompress_and_clear_history():
    app = create_app(TestingConfig)
    client = app.test_client()

    raw_payload = bytes(range(256)) + b"\x00\xff\xfe\x01BANANA"
    res = client.post(
        "/api/compress-file",
        data={"file": (io.BytesIO(raw_payload), "sample.bin")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["is_raw_bytes"] is True
    assert data["original_bytes"] == len(raw_payload)

    dl = client.get(data["download_url"])
    assert dl.status_code == 200

    decomp = client.post(
        "/api/decompress",
        data={"file": (io.BytesIO(dl.data), "sample.cxh")},
        content_type="multipart/form-data",
    )
    assert decomp.status_code == 200
    decomp_data = decomp.get_json()
    assert decomp_data["is_raw_bytes"] is True
    import base64
    assert base64.b64decode(decomp_data["raw_base64"]) == raw_payload

    cleared = client.delete("/api/history")
    assert cleared.status_code == 200
    hist = client.get("/api/history").get_json()
    assert hist["total"] == 0


def test_custom_404_handlers():
    app = create_app(TestingConfig)
    client = app.test_client()

    html_404 = client.get("/this-page-does-not-exist")
    assert html_404.status_code == 404
    assert b"Page Not Found" in html_404.data

    api_404 = client.get("/api/this-endpoint-does-not-exist")
    assert api_404.status_code == 404
    assert api_404.get_json()["success"] is False


def test_logo_asset_and_home_brand():
    app = create_app(TestingConfig)
    client = app.test_client()

    logo = client.get("/static/assets/compressx-logo.svg")
    assert logo.status_code == 200
    assert logo.mimetype == "image/svg+xml"

    home = client.get("/")
    assert b"compressx-logo.svg" in home.data
