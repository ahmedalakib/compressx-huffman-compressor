import gzip
import time
import uuid
import zlib
from pathlib import Path
from flask import Blueprint, current_app, jsonify, request

from huffman.analyzer import analyze_text
from huffman.container import CXHError, VERSION, create_cxh, create_cxh_bytes, parse_cxh


compression_bp = Blueprint("compression", __name__, url_prefix="/api")


def cleanup_old_compressed_files(storage_folder: Path, max_age_seconds: int = 86400) -> int:
    if not storage_folder.exists():
        return 0
    cutoff = time.time() - max_age_seconds
    removed = 0
    for path in storage_folder.glob("*.cxh"):
        try:
            if path.is_file() and path.stat().st_mtime < cutoff:
                path.unlink()
                removed += 1
        except OSError:
            continue
    return removed


def json_error(message, status=400):
    return jsonify({"success": False, "error": message}), status


@compression_bp.post("/analyze")
def analyze():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "text" not in data:
        return json_error("JSON field 'text' is required")
    text = data["text"]
    if not isinstance(text, str):
        return json_error("'text' must be a string")
    if len(text.encode("utf-8")) > current_app.config["MAX_CONTENT_LENGTH"]:
        return json_error("text exceeds the maximum allowed size", 413)
    try:
        return jsonify(analyze_text(text))
    except (TypeError, ValueError) as exc:
        return json_error(str(exc))


@compression_bp.post("/compress")
def compress():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "text" not in data:
        return json_error("JSON field 'text' is required")
    text = data["text"]
    if not isinstance(text, str):
        return json_error("'text' must be a string")
    if len(text.encode("utf-8")) > current_app.config["MAX_CONTENT_LENGTH"]:
        return json_error("text exceeds the maximum allowed size", 413)

    try:
        analysis = analyze_text(text)
        cxh_bytes = create_cxh(text)
        container_bits = len(cxh_bytes) * 8
        original_bits = analysis["original_bits"]
        file_ratio = None
        space_saved_file = None
        if original_bits:
            file_ratio = round(100 * container_bits / original_bits, 2)
            space_saved_file = round(100 * (original_bits - container_bits) / original_bits, 2)

        analysis.update({
            "container_bytes": len(cxh_bytes),
            "container_bits": container_bits,
            "file_ratio_percent": file_ratio,
            "space_saved_file_percent": space_saved_file,
            "download_available": True,
        })

        filename = data.get("filename", "compressx")
        safe_name = "".join(character for character in str(filename) if character.isalnum() or character in "-_ .").strip()
        if not safe_name:
            safe_name = "compressx"
        storage_key = uuid.uuid4().hex + ".cxh"
        storage_folder = current_app.config["INSTANCE_FOLDER"] / "compressed"
        storage_folder.mkdir(parents=True, exist_ok=True)
        cleanup_old_compressed_files(storage_folder)
        (storage_folder / storage_key).write_bytes(cxh_bytes)

        from database import get_connection
        with get_connection(current_app.config["DATABASE_PATH"]) as connection:
            cursor = connection.execute(
                """
                INSERT INTO compression_history
                (original_filename, original_bytes, original_symbols, payload_bits,
                 container_bytes, payload_ratio, file_ratio, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    safe_name,
                    analysis["original_bytes"],
                    len(text),
                    analysis["payload_bits"],
                    len(cxh_bytes),
                    analysis["payload_ratio_percent"],
                    file_ratio,
                    "success",
                ),
            )
            history_id = cursor.lastrowid
            connection.execute(
                "INSERT INTO compression_files (history_id, storage_key, format_version) VALUES (?, ?, ?)",
                (history_id, storage_key, VERSION),
            )

        analysis["download_url"] = f"/api/download/{storage_key}"
        return jsonify(analysis)
    except (CXHError, TypeError, ValueError) as exc:
        return json_error(str(exc))


@compression_bp.post("/visualize")
def visualize():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "text" not in data:
        return json_error("JSON field 'text' is required")
    text = data["text"]
    if not isinstance(text, str):
        return json_error("'text' must be a string")
    if len(text.encode("utf-8")) > current_app.config["MAX_CONTENT_LENGTH"]:
        return json_error("text exceeds the maximum allowed size", 413)
    try:
        analysis = analyze_text(text)
        return jsonify({
            "success": True,
            "frequency": analysis["frequency"],
            "tree": analysis["tree"],
            "merge_events": analysis["merge_events"],
            "codes": analysis["codes"],
        })
    except (TypeError, ValueError) as exc:
        return json_error(str(exc))


@compression_bp.post("/upload")
def upload():
    file = request.files.get("file")
    if file is None or file.filename == "":
        return json_error("a .txt file is required")
    filename = file.filename.lower()
    if not filename.endswith(".txt"):
        return json_error("only .txt files are accepted")
    try:
        bytes_data = file.read(current_app.config["MAX_CONTENT_LENGTH"] + 1)
        if len(bytes_data) > current_app.config["MAX_CONTENT_LENGTH"]:
            return json_error("file exceeds the maximum allowed size", 413)
        text = bytes_data.decode("utf-8")
        return jsonify({
            "success": True,
            "filename": file.filename,
            "text": text,
        })
    except UnicodeDecodeError:
        return json_error("file is not valid UTF-8")


@compression_bp.post("/compress-file")
def compress_file():
    file = request.files.get("file")
    if file is None or not file.filename:
        return json_error("a file is required")
    max_len = current_app.config["MAX_CONTENT_LENGTH"]
    raw_bytes = file.read(max_len + 1)
    if len(raw_bytes) > max_len:
        return json_error("file exceeds the maximum allowed size", 413)

    try:
        cxh_bytes = create_cxh_bytes(raw_bytes)
        parsed = parse_cxh(cxh_bytes)
        original_bytes = len(raw_bytes)
        original_bits = original_bytes * 8
        container_bytes = len(cxh_bytes)
        container_bits = container_bytes * 8
        payload_bits = parsed["payload_bit_length"]

        payload_ratio = round(100 * payload_bits / original_bits, 2) if original_bits else None
        file_ratio = round(100 * container_bits / original_bits, 2) if original_bits else None
        zlib_bytes = len(zlib.compress(raw_bytes)) if original_bytes else 0
        gzip_bytes = len(gzip.compress(raw_bytes)) if original_bytes else 0

        safe_name = "".join(c for c in str(file.filename) if c.isalnum() or c in "-_ .").strip() or "upload.bin"
        storage_key = uuid.uuid4().hex + ".cxh"
        storage_folder = current_app.config["INSTANCE_FOLDER"] / "compressed"
        storage_folder.mkdir(parents=True, exist_ok=True)
        cleanup_old_compressed_files(storage_folder)
        (storage_folder / storage_key).write_bytes(cxh_bytes)

        from database import get_connection
        with get_connection(current_app.config["DATABASE_PATH"]) as connection:
            cursor = connection.execute(
                """
                INSERT INTO compression_history
                (original_filename, original_bytes, original_symbols, payload_bits,
                 container_bytes, payload_ratio, file_ratio, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    safe_name,
                    original_bytes,
                    original_bytes,
                    payload_bits,
                    container_bytes,
                    payload_ratio,
                    file_ratio,
                    "success",
                ),
            )
            history_id = cursor.lastrowid
            connection.execute(
                "INSERT INTO compression_files (history_id, storage_key, format_version) VALUES (?, ?, ?)",
                (history_id, storage_key, VERSION),
            )

        return jsonify({
            "success": True,
            "filename": safe_name,
            "is_raw_bytes": True,
            "original_bytes": original_bytes,
            "original_bits": original_bits,
            "payload_bits": payload_bits,
            "container_bytes": container_bytes,
            "container_bits": container_bits,
            "payload_ratio_percent": payload_ratio,
            "file_ratio_percent": file_ratio,
            "zlib_bytes": zlib_bytes,
            "gzip_bytes": gzip_bytes,
            "download_url": f"/api/download/{storage_key}",
        })
    except (CXHError, TypeError, ValueError) as exc:
        return json_error(str(exc))
