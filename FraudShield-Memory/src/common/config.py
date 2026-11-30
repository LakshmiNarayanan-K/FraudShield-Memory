"""Central configuration. Local development convenience only.

Never commit real secrets: .env is gitignored. MEKO_TOKEN may be left empty locally,
in which case we attempt `meko token` (the local Meko CLI prints the local agent token).
"""
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

def _resolve_meko_token() -> str:
    tok = os.getenv("MEKO_TOKEN", "").strip()
    if tok:
        return tok
    import pathlib
    candidates = [os.path.expanduser("~/.local/bin/meko"), "meko"]
    for c in candidates:
        try:
            out = subprocess.run([c, "token"], capture_output=True, text=True, timeout=10,
                                 env={**os.environ, "PATH": os.environ.get("PATH", "") + ":" + os.path.expanduser("~/.local/bin")})
            last = (out.stdout or "").strip().splitlines()
            if last and last[-1]:
                return last[-1]
        except Exception:
            continue
    return ""

@dataclass(frozen=True)
class Settings:
    db_dsn: str = os.getenv("FRAUDSHIELD_DB_DSN", "").strip()
    meko_mode: str = os.getenv("FS_MEKO_MODE", "live").strip().lower()  # live | fallback
    meko_mcp_url: str = os.getenv("MEKO_MCP_URL", "http://127.0.0.1:7777/mcp")
    meko_token: str = _resolve_meko_token()
    risk_datapack_id: str = os.getenv("MEKO_RISK_DATAPACK_ID", "")
    confirmed_datapack_id: str = os.getenv("MEKO_CONFIRMED_DATAPACK_ID", "")
    llm_api_key: str = os.getenv("FS_LLM_API_KEY", "").strip()
    llm_base_url: str = os.getenv("FS_LLM_BASE_URL", "").strip()
    llm_model: str = os.getenv("FS_LLM_MODEL", "gpt-4o-mini").strip()
    benchmark_seed: int = int(os.getenv("FS_BENCHMARK_SEED", "20261128"))

settings = Settings()
