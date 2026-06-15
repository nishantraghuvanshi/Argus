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


def get_llm(agent_name: str | None = None):
    """
    Return a Featherless LLM with automatic fallbacks: Featherless → AIML → Gemini → Groq.

    LangGraph calls llm.bind_tools(tools) when building the react agent. We
    override bind_tools in a ChatOpenAI subclass to assemble a
    RunnableWithFallbacks — every provider has tools bound before the chain
    is formed, so all four can call tools. Only providers whose API keys are
    set are included in the fallback chain.
    """
    from langchain_openai import ChatOpenAI
    from pydantic import PrivateAttr

    class _FallbackChatOpenAI(ChatOpenAI):
        """ChatOpenAI that falls back to other providers on any exception."""
        _fb: list = PrivateAttr(default_factory=list)

        def bind_tools(self, tools, **kwargs):
            bound = super().bind_tools(tools, **kwargs)
            if not self._fb:
                return bound
            return bound.with_fallbacks(
                [f.bind_tools(tools, **kwargs) for f in self._fb],
                exceptions_to_handle=(Exception,),
            )

    featherless_model = os.getenv(
        f"FEATHERLESS_MODEL_{agent_name.upper()}" if agent_name else "FEATHERLESS_MODEL",
        os.getenv("FEATHERLESS_MODEL", "Qwen/Qwen2.5-14B-Instruct"),
    )

    primary = _FallbackChatOpenAI(
        model=featherless_model,
        base_url="https://api.featherless.ai/v1",
        api_key=os.getenv("FEATHERLESS_API_KEY", "placeholder"),
        max_retries=1,   # 2 attempts × 30s = 60s max before fallback
        timeout=30,
        disable_streaming="tool_calling",
    )

    fallbacks = []

    if os.getenv("AIML_API_KEY"):
        fallbacks.append(ChatOpenAI(
            model=os.getenv("AIML_MODEL", "gpt-4o-mini"),
            base_url="https://api.aimlapi.com/v1",
            api_key=os.getenv("AIML_API_KEY"),
            max_retries=1,
        ))

    if os.getenv("GOOGLE_API_KEY"):
        from langchain_google_genai import ChatGoogleGenerativeAI
        fallbacks.append(ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
            google_api_key=os.getenv("GOOGLE_API_KEY"),
        ))

    if os.getenv("GROQ_API_KEY"):
        from langchain_groq import ChatGroq
        fallbacks.append(ChatGroq(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            api_key=os.getenv("GROQ_API_KEY"),
            max_retries=2,
            disable_streaming="tool_calling",
        ))

    primary._fb = fallbacks

    _llm_log.info(
        "LLM chain for %s: featherless(%s)%s",
        agent_name or "default",
        featherless_model,
        (" → " + " → ".join(type(f).__name__ for f in fallbacks)) if fallbacks else "",
    )

    return primary


# ── Band session config ───────────────────────────────────────────────────────
# enable_context_hydration=False: skip loading room history on connect —
# agents only process messages sent to them, not prior room context.
# max_message_retries left at default (1) — the FilteredLangGraphAdapter
# handles stale backlog messages by returning early before the LLM is called,
# so retries on stale messages are harmless (they return immediately too).
BAND_SESSION_CONFIG = SessionConfig(
    enable_context_hydration=False,
)
