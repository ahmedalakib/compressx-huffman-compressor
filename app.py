from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from config import Config, DevelopmentConfig
from database import initialize_database
from routes.main import main_bp
from routes.compression import cleanup_old_compressed_files, compression_bp
from routes.files import files_bp


def create_app(config_object=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object or Config)

    app.config["INSTANCE_FOLDER"].mkdir(parents=True, exist_ok=True)
    cleanup_old_compressed_files(app.config["STORAGE_FOLDER"])
    initialize_database(app.config["DATABASE_PATH"])
    app.register_blueprint(main_bp)
    app.register_blueprint(compression_bp)
    app.register_blueprint(files_bp)

    @app.errorhandler(RequestEntityTooLarge)
    def handle_file_too_large(_error):
        return {"success": False, "error": "request exceeds the maximum allowed size"}, 413

    @app.errorhandler(404)
    def handle_not_found(_error):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "endpoint not found"}), 404
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def handle_server_error(_error):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "internal server error"}), 500
        return render_template("500.html"), 500

    return app


if __name__ == "__main__":
    create_app(DevelopmentConfig).run(host="127.0.0.1", port=5000)

