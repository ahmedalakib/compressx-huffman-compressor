import base64
from flask import Blueprint, jsonify, request, send_file

from huffman.container import CXHError, parse_cxh
from database import get_connection
from io import BytesIO


files_bp = Blueprint("files", __name__, url_prefix="/api")


@files_bp.post("/decompress")
def decompress():
    from flask import current_app
    max_len = current_app.config["MAX_CONTENT_LENGTH"]
    uploaded = request.files.get("file")
    if uploaded is not None:
        if not uploaded.filename:
            return jsonify({"success": False, "error": "no file selected"}), 400
        if not uploaded.filename.lower().endswith(".cxh"):
            return jsonify({"success": False, "error": "only .cxh files are accepted"}), 400
        data = uploaded.read(max_len + 1)
        if len(data) > max_len:
            return jsonify({"success": False, "error": "file exceeds the maximum allowed size"}), 413
        if not data:
            return jsonify({"success": False, "error": "uploaded .cxh file is empty"}), 400
    else:
        data = request.get_data(cache=False)
        if not data:
            return jsonify({"success": False, "error": "upload a .cxh file"}), 400
        if len(data) > max_len:
            return jsonify({"success": False, "error": "file exceeds the maximum allowed size"}), 413

    try:
        parsed = parse_cxh(data)
        if parsed.get("is_raw_bytes"):
            raw_bytes = parsed.pop("raw_bytes", b"")
            return jsonify({
                "success": True,
                **parsed,
                "raw_base64": base64.b64encode(raw_bytes).decode("ascii"),
                "original_bytes": len(raw_bytes),
            })
        return jsonify({"success": True, **parsed, "text": parsed["text"]})
    except CXHError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400


@files_bp.get("/download/<storage_key>")
def download(storage_key):
    if not storage_key or "/" in storage_key or "\\" in storage_key:
        return jsonify({"success": False, "error": "invalid storage key"}), 400
    from flask import current_app
    path = current_app.config["INSTANCE_FOLDER"] / "compressed" / storage_key
    if not path.is_file():
        return jsonify({"success": False, "error": "download not found"}), 404
    return send_file(
        BytesIO(path.read_bytes()),
        as_attachment=True,
        download_name="compressx.cxh",
        mimetype="application/octet-stream",
    )


@files_bp.get("/history")
def history():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    page = max(page, 1)
    per_page = min(max(per_page, 1), 100)
    offset = (page - 1) * per_page
    from flask import current_app
    storage_folder = current_app.config["INSTANCE_FOLDER"] / "compressed"
    with get_connection(current_app.config["DATABASE_PATH"]) as connection:
        rows = connection.execute(
            """
            SELECT h.*, f.storage_key
            FROM compression_history h
            LEFT JOIN compression_files f ON f.history_id = h.id
            ORDER BY h.id DESC
            LIMIT ? OFFSET ?
            """,
            (per_page, offset),
        ).fetchall()
        total = connection.execute("SELECT COUNT(*) AS count FROM compression_history").fetchone()["count"]

    items = []
    for row in rows:
        item = dict(row)
        key = item.get("storage_key")
        if key and (storage_folder / key).is_file():
            item["download_url"] = f"/api/download/{key}"
        else:
            item["download_url"] = None
        items.append(item)

    return jsonify({
        "success": True,
        "items": items,
        "page": page,
        "per_page": per_page,
        "total": total,
    })


@files_bp.delete("/history/<int:history_id>")
def delete_history(history_id):
    from flask import current_app
    with get_connection(current_app.config["DATABASE_PATH"]) as connection:
        files = connection.execute(
            "SELECT storage_key FROM compression_files WHERE history_id = ?",
            (history_id,),
        ).fetchall()
        storage_folder = current_app.config["INSTANCE_FOLDER"] / "compressed"
        for record in files:
            path = storage_folder / record["storage_key"]
            if path.is_file():
                path.unlink()
        connection.execute("DELETE FROM compression_files WHERE history_id = ?", (history_id,))
        cursor = connection.execute("DELETE FROM compression_history WHERE id = ?", (history_id,))
    if cursor.rowcount == 0:
        return jsonify({"success": False, "error": "history item not found"}), 404
    return jsonify({"success": True})


@files_bp.delete("/history")
def clear_history():
    from flask import current_app
    with get_connection(current_app.config["DATABASE_PATH"]) as connection:
        files = connection.execute("SELECT storage_key FROM compression_files").fetchall()
        storage_folder = current_app.config["INSTANCE_FOLDER"] / "compressed"
        for record in files:
            path = storage_folder / record["storage_key"]
            if path.is_file():
                path.unlink()
        connection.execute("DELETE FROM compression_files")
        connection.execute("DELETE FROM compression_history")
    return jsonify({"success": True})
