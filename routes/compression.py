from flask import Blueprint, current_app, jsonify, request

from huffman.analyzer import analyze_text
from huffman.container import CXHError, create_cxh, parse_cxh


compression_bp = Blueprint("compression", __name__, url_prefix="/api")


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
        storage_key = __import__("uuid").uuid4().hex + ".cxh"
        storage_folder = current_app.config["INSTANCE_FOLDER"] / "compressed"
        storage_folder.mkdir(parents=True, exist_ok=True)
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
                (history_id, storage_key, 1),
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
