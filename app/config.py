
import os
from dotenv import load_dotenv

# Load environment variables from the project .env file
load_dotenv(override=True)

class Config:
    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "development-secret"
    )

    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")

    if not SQLALCHEMY_DATABASE_URI:
        raise RuntimeError("DATABASE_URL is missing from .env")

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ALLOWED_ORIGINS = os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "null,http://localhost:5000,http://127.0.0.1:5000,"
        "http://localhost:5500,http://127.0.0.1:5500,"
        "http://localhost:8080,http://127.0.0.1:8080"
    ).split(",")
