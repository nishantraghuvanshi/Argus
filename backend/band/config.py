"""
Shared Band agent config and LLM provider factory.

Primary provider is always Featherless. On any failure (rate limit, timeout,
bad response) the call automatically falls through the chain:

  Featherless → AIML API → Gemini → Groq

Only providers whose API keys are set are included in the fallback chain.
Per-agent model overrides: FEATHERLESS_MODEL_<NAME> (e.g. FEATHERLESS_MODEL_IRIS)
"""
from __future__ import annotations
import os
import asyncio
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
    """Load agent_config.yaml if it exists; return empty dict otherwise."""
    path = _ROOT / "agent_config.yaml"
    if not path.exists():
        return {}
    with open(path) as f:
        return yaml.safe_load(f) or {}


def agent_creds(name: str) -> tuple[str, str]:
    """Return (agent_id, api_key).
    Env vars <NAME>_AGENT_ID / <NAME>_API_KEY take precedence over the yaml
    file, so production deployments never need agent_config.yaml on disk.
    """
    prefix = name.upper()
    agent_id = os.getenv(f"{prefix}_AGENT_ID")
    api_key  = os.getenv(f"{prefix}_API_KEY")
    if agent_id and api_key:
        return agent_id, api_key
    cfg = load_cfg()
    if name not in cfg:
        raise RuntimeError(
            f"No credentials for agent '{name}'. "
            f"Set {prefix}_AGENT_ID and {prefix}_API_KEY env vars, "
            "or provide agent_config.yaml."
        )
    return cfg[name]["agent_id"], cfg[name]["api_key"]


def agent_handle(name: str) -> str:
    """Return the agent handle (without leading @).
    Env var <NAME>_HANDLE takes precedence over agent_config.yaml.
    """
    prefix = name.upper()
    handle = os.getenv(f"{prefix}_HANDLE")
    if handle:
        return handle.lstrip("@")
    cfg = load_cfg()
    if name not in cfg:
        raise RuntimeError(
            f"No handle for agent '{name}'. "
            f"Set {prefix}_HANDLE env var, or provide agent_config.yaml."
        )
    return cfg[name]["handle"].lstrip("@")

WS_URL   = os.getenv("THENVOI_WS_URL",  "wss://app.band.ai/api/v1/socket/websocket")
REST_URL = os.getenv("THENVOI_REST_URL", "https://app.band.ai/")

# ── LLM provider factory ──────────────────────────────────────────────────────

import logging as _logging
_llm_log = _logging.getLogger(__name__)

DEFAULT_PROVIDER = os.getenv("LLM_PROVIDER", "groq")

# ── Featherless concurrency gate ─────────────────────────────────────────────
# feather_pro_plus caps concurrency at 4 units (14B model = 1 unit, 32B = 2).
# ARGUS runs 6 agents on one event loop; when several fire at once (handoffs
# plus Band redeliveries) they breach the cap. Featherless answers with a 429
# that the OpenAI client (max 1 retry) and the Band SDK fail permanently on —
# leaving incidents stuck mid-workflow. A global semaphore makes excess calls
# *wait* for a slot instead of colliding, and we retry 429s with backoff.
_LLM_GATE: asyncio.Semaphore | None = None


def _llm_gate() -> asyncio.Semaphore:
    """Lazily-created global gate shared by every agent (same event loop)."""
    global _LLM_GATE
    if _LLM_GATE is None:
        _LLM_GATE = asyncio.Semaphore(int(os.getenv("FEATHERLESS_CONCURRENCY", "3")))
    return _LLM_GATE


def _is_concurrency_429(exc: BaseException) -> bool:
    return "concurrency_limit_exceeded" in str(exc)


def _make_gated_chat():
    """A ChatOpenAI subclass that gates async generation behind the global
    concurrency semaphore, with a 429 backoff as a safety net."""
    from langchain_openai import ChatOpenAI
    gate = _llm_gate

    class _GatedChatOpenAI(ChatOpenAI):
        async def _agenerate(self, messages, stop=None, run_manager=None, **kwargs):
            for attempt in range(4):
                try:
                    async with gate():
                        return await super()._agenerate(
                            messages, stop=stop, run_manager=run_manager, **kwargs
                        )
                except Exception as exc:
                    if not _is_concurrency_429(exc) or attempt == 3:
                        raise
                    wait = 1.5 * (attempt + 1)
                    _llm_log.warning(
                        "[ARGUS] Featherless concurrency cap — retry in %.1fs (%d/4)",
                        wait, attempt + 1,
                    )
                    await asyncio.sleep(wait)

        async def _astream(self, messages, stop=None, run_manager=None, **kwargs):
            async with gate():
                async for chunk in super()._astream(
                    messages, stop=stop, run_manager=run_manager, **kwargs
                ):
                    yield chunk

    return _GatedChatOpenAI


def get_llm(agent_name: str | None = None):
    """Return a LangChain BaseChatModel for the given agent.

    Provider is chosen by LLM_PROVIDER (default groq), overridable per agent via
    LLM_PROVIDER_<NAME> (e.g. LLM_PROVIDER_SENTINEL=featherless). groq is the
    default because it has no concurrency cap and matches the known-good deploy.
    When featherless is selected, every call passes through the global gate
    (_make_gated_chat) so the 6 agents never breach Featherless's 4-unit cap.
    """
    provider = DEFAULT_PROVIDER
    if agent_name:
        provider = os.getenv(f"LLM_PROVIDER_{agent_name.upper()}", DEFAULT_PROVIDER)

    if provider == "groq":
        from langchain_groq import ChatGroq
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        # disable_streaming="tool_calling": Groq's streaming tool-call decoder
        # rejects valid function calls with "Failed to call a function"; force
        # the non-streaming path whenever tools are bound.
        return ChatGroq(
            model=model,
            api_key=os.getenv("GROQ_API_KEY"),
            max_retries=3,
            disable_streaming="tool_calling",
        )

    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        return ChatGoogleGenerativeAI(model=model, google_api_key=os.getenv("GOOGLE_API_KEY"))

    if provider == "featherless":
        model = os.getenv(
            f"FEATHERLESS_MODEL_{agent_name.upper()}" if agent_name else "FEATHERLESS_MODEL",
            os.getenv("FEATHERLESS_MODEL", "Qwen/Qwen2.5-14B-Instruct"),
        )
        _llm_log.info("LLM for %s: featherless(%s) [gated]", agent_name or "default", model)
        return _make_gated_chat()(
            model=model,
            base_url="https://api.featherless.ai/v1",
            api_key=os.getenv("FEATHERLESS_API_KEY", "placeholder"),
            max_retries=3,
            timeout=120,  # cold start can take up to 90s on first request
            # Featherless sometimes returns empty streaming bodies; the
            # non-streaming path avoids "No generations found in stream".
            disable_streaming="tool_calling",
        )

    if provider == "aiml":
        from langchain_openai import ChatOpenAI
        model = os.getenv("AIML_MODEL", "gpt-4o-mini")
        return ChatOpenAI(
            model=model,
            base_url="https://api.aimlapi.com/v1",
            api_key=os.getenv("AIML_API_KEY", "placeholder"),
        )

    raise ValueError(
        f"Unknown LLM_PROVIDER '{provider}'. Choose: groq, gemini, featherless, aiml"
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
