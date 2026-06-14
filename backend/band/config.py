"""
Shared Band agent config and LLM provider factory.

Set LLM_PROVIDER in .env to switch all agents at once:
  LLM_PROVIDER=groq        (default — free, fast, no billing needed)
  LLM_PROVIDER=gemini      (Google AI Studio key)
  LLM_PROVIDER=featherless (hackathon partner, $25 credits)
  LLM_PROVIDER=aiml        (hackathon partner, $10 credits)

Per-agent overrides (optional — for partner prize routing):
  LLM_PROVIDER_IRIS=aiml
  LLM_PROVIDER_PHANTOM=featherless
  LLM_PROVIDER_ORACLE=featherless
  LLM_PROVIDER_GUARDIAN=groq
  LLM_PROVIDER_SENTINEL=groq
"""
from __future__ import annotations
import os
import yaml
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv
from band.runtime.types import SessionConfig

# Recorded once at import time — used by FilteredLangGraphAdapter to drop
# backlog messages from before this process started.
AGENT_STARTUP_TIME: datetime = datetime.now(timezone.utc)

load_dotenv()

_ROOT = Path(__file__).resolve().parents[2]   # argus/

def load_cfg() -> dict:
    path = _ROOT / "agent_config.yaml"
    with open(path) as f:
        return yaml.safe_load(f)

def agent_creds(name: str) -> tuple[str, str]:
    cfg = load_cfg()
    return cfg[name]["agent_id"], cfg[name]["api_key"]

def agent_handle(name: str) -> str:
    cfg = load_cfg()
    return cfg[name]["handle"].lstrip("@")

WS_URL   = os.getenv("THENVOI_WS_URL",  "wss://app.band.ai/api/v1/socket/websocket")
REST_URL = os.getenv("THENVOI_REST_URL", "https://app.band.ai/")

# ── LLM provider factory ──────────────────────────────────────────────────────

DEFAULT_PROVIDER = os.getenv("LLM_PROVIDER", "groq")


def get_llm(agent_name: str | None = None):
    """
    Return a LangChain BaseChatModel for the given agent (or the default).
    Provider is resolved from LLM_PROVIDER_<AGENT_NAME> first, then LLM_PROVIDER.
    """
    provider = DEFAULT_PROVIDER
    if agent_name:
        provider = os.getenv(f"LLM_PROVIDER_{agent_name.upper()}", DEFAULT_PROVIDER)

    if provider == "groq":
        from langchain_groq import ChatGroq
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        # max_retries=3: Groq SDK retries 429s with exponential backoff,
        # respecting the Retry-After header. Prevents the retry storm where
        # Band re-delivers messages while Groq is rate-limited.
        return ChatGroq(model=model, api_key=os.getenv("GROQ_API_KEY"), max_retries=3)

    elif provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        return ChatGoogleGenerativeAI(model=model, google_api_key=os.getenv("GOOGLE_API_KEY"))

    elif provider == "featherless":
        from langchain_openai import ChatOpenAI
        model = os.getenv("FEATHERLESS_MODEL", "Qwen/Qwen2.5-72B-Instruct")
        return ChatOpenAI(
            model=model,
            base_url="https://api.featherless.ai/v1",
            api_key=os.getenv("FEATHERLESS_API_KEY", "placeholder"),
            max_retries=3,
            timeout=120,   # 72B cold start can take up to 90s on first request
        )

    elif provider == "aiml":
        from langchain_openai import ChatOpenAI
        model = os.getenv("AIML_MODEL", "gpt-4o-mini")
        return ChatOpenAI(
            model=model,
            base_url="https://api.aimlapi.com/v1",
            api_key=os.getenv("AIML_API_KEY", "placeholder"),
        )

    else:
        raise ValueError(
            f"Unknown LLM_PROVIDER '{provider}'. "
            "Choose: groq, gemini, featherless, aiml"
        )


# ── Band session config ───────────────────────────────────────────────────────
# enable_context_hydration=False: skip loading room history on connect —
# agents only process messages sent to them, not prior room context.
# max_message_retries left at default (1) — the FilteredLangGraphAdapter
# handles stale backlog messages by returning early before the LLM is called,
# so retries on stale messages are harmless (they return immediately too).
BAND_SESSION_CONFIG = SessionConfig(
    enable_context_hydration=False,
)
