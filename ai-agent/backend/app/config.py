"""Central configuration for AI Agent FastAPI backend."""

import os
from pathlib import Path
from pydantic import BaseModel, Field

BACKEND_DIR = Path(__file__).resolve().parent.parent
AI_AGENT_DIR = BACKEND_DIR.parent
PROJECT_ROOT = AI_AGENT_DIR.parent

BASE_MODEL_NAME = "Qwen/Qwen3-0.6B"
ADAPTER_PATH = AI_AGENT_DIR / "outputs" / "qwen3_06b_full_bf16_lora_8192" / "final_adapter"
EXPECTED_ADAPTER_SHA256 = "FAAFE7B407FC4AD2A87DB542E342429CF70508FB0D5EA98F0FD31C370BAD4AF4"

JUICE_SHOP_URL = os.getenv("JUICE_SHOP_URL", "http://127.0.0.1:3000")
BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = 8000
ALLOWED_ORIGINS = [
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:3002",
    "http://localhost:3002",
]
