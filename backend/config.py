import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b").strip() or "qwen/qwen3.8-27b"
JWT_SECRET = os.getenv("JWT_SECRET", "twiggy-genie-dev-secret-change-in-production").strip()
JWT_ALGORITHM = "HS256"
IS_VERCEL = bool(
    os.getenv("VERCEL", "").strip()
    or os.getenv("VERCEL_ENV", "").strip()
    or os.getenv("VERCEL_URL", "").strip()
    or not os.access(BASE_DIR, os.W_OK)
)
_DEFAULT_SQLITE_PATH = "/tmp/twiggy.db" if IS_VERCEL else (BASE_DIR / "twiggy.db").as_posix()
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{_DEFAULT_SQLITE_PATH}").strip()
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://"):]
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
]
_VERCEL_URL = os.getenv("VERCEL_URL", "").strip()
if _VERCEL_URL:
    _vercel_origin = _VERCEL_URL if _VERCEL_URL.startswith("http") else f"https://{_VERCEL_URL}"
    if _vercel_origin not in CORS_ORIGINS:
        CORS_ORIGINS.append(_vercel_origin)
DATA_DIR = BASE_DIR / "data"
EVAL_API_KEY = os.getenv("EVAL_API_KEY", "").strip()
MCP_USER_TOKEN = os.getenv("MCP_USER_TOKEN", "").strip()

TRAVEL_SPEED_KMPH = 25.0
DISPATCH_BUFFER_MINUTES = 5
HIGH_VALUE_THRESHOLD = 2000
MAX_AGENT_ITERATIONS = 8
CONFIRMATION_TOKEN_TTL_MINUTES = 15

CITY_DEFAULT_COORDS = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}

ORDER_STATUSES = [
    "Confirmed",
    "Preparing",
    "Out for delivery",
    "Delivered",
    "Cancelled",
]
