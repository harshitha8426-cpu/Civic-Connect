"""Core configuration for CivicConnect application."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Application settings
APP_NAME = "CivicConnect"
APP_VERSION = "1.0.0"
DEBUG = os.getenv("DEBUG", "False").lower() == "true"

# Security settings
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

# Database settings
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "civicconnect")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

# Connection string
SQLALCHEMY_DATABASE_URL = (
    f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# PostGIS settings
POSTGIS_ENABLED = os.getenv("POSTGIS_ENABLED", "True").lower() == "true"

# Redis settings
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))

# Storage settings
STORAGE_TYPE = os.getenv("STORAGE_TYPE", "local")  # local or s3
OBJECT_STORAGE_BUCKET = os.getenv("OBJECT_STORAGE_BUCKET")
OBJECT_STORAGE_ENDPOINT = os.getenv("OBJECT_STORAGE_ENDPOINT")
OBJECT_STORAGE_ACCESS_KEY = os.getenv("OBJECT_STORAGE_ACCESS_KEY")
OBJECT_STORAGE_SECRET_KEY = os.getenv("OBJECT_STORAGE_SECRET_KEY")

# API settings
API_V1_STR = "/api/v1"
PREPARE_UPLOAD_DIR = "uploads"

# CORS settings
BACKEND_CORS_ORIGINS = os.getenv(
    "BACKEND_CORS_ORIGINS", "http://localhost:3000"
).split(",")

# Feature flags
ENABLE_AI_CLASSIFICATION = os.getenv("ENABLE_AI_CLASSIFICATION", "True").lower() == "true"
ENABLE_DUPLICATE_DETECTION = os.getenv("ENABLE_DUPLICATE_DETECTION", "True").lower() == "true"
ENABLE_SLA_MONITORING = os.getenv("ENABLE_SLA_MONITORING", "True").lower() == "true"

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

print(f"CivicConnect Config: {APP_NAME} v{APP_VERSION}")
print(f"Debug mode: {DEBUG}")
print(f"Database: {DB_NAME}")
print(f"PostGIS enabled: {POSTGIS_ENABLED}")
print(f"AI Classification: {ENABLE_AI_CLASSIFICATION}")