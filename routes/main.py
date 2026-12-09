from flask import Blueprint, jsonify, render_template


main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    return render_template("index.html")


@main_bp.get("/health")
def health():
    return jsonify({"status": "ok"})


@main_bp.get("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@main_bp.get("/compressor")
def compressor():
    return render_template("compressor.html")


@main_bp.get("/visualizer")
def visualizer():
    return render_template("visualizer.html")


@main_bp.get("/encoding")
def encoding():
    return render_template("compressor.html")


@main_bp.get("/analytics")
def analytics():
    return render_template("analytics.html")


@main_bp.get("/history")
def history():
    return render_template("history.html")


@main_bp.get("/documentation")
def documentation():
    return render_template("documentation.html")

