import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-me")
    DEBUG = False
    INSTANCE_FOLDER = BASE_DIR / "instance"
    DATABASE_PATH = INSTANCE_FOLDER / "compressx.sqlite"
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
    ALLOWED_TEXT_EXTENSIONS = {".txt"}
    ALLOWED_COMPRESSED_EXTENSIONS = {".cxh"}
    STORAGE_FOLDER = INSTANCE_FOLDER / "compressed"
    TESTING = False


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    DEBUG = False
    TESTING = True
    SECRET_KEY = "test-secret-key"
    MAX_CONTENT_LENGTH = 1024 * 1024

