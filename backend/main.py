"""
ARGUS — main runner.
Starts all agents AND the FastAPI server in a single process / event loop.

Run:  uv run python -m backend.main
Stop: Ctrl+C
"""
from __future__ import annotations
import asyncio
import logging
import os
import signal
from backend.agents import (
    create_sentinel_agent,
    create_iris_agent,
    create_phantom_agent,
    create_oracle_agent,
    create_guardian_agent,
    create_skeptic_agent,
)

# ── Logging setup ─────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)

# Our own logs stay readable
for name in ("backend", "__main__"):
    logging.getLogger(name).setLevel(logging.INFO)


class _OneLiner(logging.Filter):
    """
    Compresses multi-line SDK error logs to a single readable line.
    Strips the full Python traceback — keeps only the error message itself.
    This is what produces the 40-line floods on every 429 or processing error.
    """
    _RATE_LIMIT_HINT = " (rate limit — will retry)"
    _MAX_LEN = 120

    def filter(self, record: logging.LogRecord) -> bool:
        if record.exc_info:
            record.exc_info = None   # kill the traceback
            record.exc_text = None

        msg = str(record.getMessage())

        # Collapse to the useful first part
        first_line = msg.split("\n")[0].strip()

        # Make rate-limit errors self-explanatory
        if "429" in first_line or "rate_limit_exceeded" in first_line or "RESOURCE_EXHAUSTED" in first_line:
            record.msg = f"[rate-limited]{self._RATE_LIMIT_HINT}"
            record.args = ()
            return True

        # Truncate any remaining long messages
        if len(first_line) > self._MAX_LEN:
            first_line = first_line[:self._MAX_LEN] + "…"

        record.msg = first_line
        record.args = ()
        return True


_one_liner = _OneLiner()

# Apply to every noisy Band/LangChain logger
_NOISY = [
    "band.adapters.langgraph",
    "band.runtime.execution",
    "band.runtime.retry_tracker",
    "band.platform.link",
    "langchain_core",
    "langchain_groq",
    "langchain_google_genai",
    "httpx",
]
for _name in _NOISY:
    _log = logging.getLogger(_name)
    _log.setLevel(logging.WARNING)
    _log.addFilter(_one_liner)

# ── Banner ────────────────────────────────────────────────────────────────────

BANNER = """
╔══════════════════════════════════════════════════════════╗
║         ARGUS — AI Infrastructure SOC                    ║
║         Multi-Agent Security Operations Center           ║
╚══════════════════════════════════════════════════════════╝
"""


# ── Main ──────────────────────────────────────────────────────────────────────

async def main() -> None:
    print(BANNER)

    def _shutdown(*_):
        print("\n[ARGUS]  Stopped.")
        os._exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    agents = {
        "SENTINEL": create_sentinel_agent(),
        "IRIS":     create_iris_agent(),
        "PHANTOM":  create_phantom_agent(),
        "ORACLE":   create_oracle_agent(),
        "GUARDIAN": create_guardian_agent(),
        "SKEPTIC":  create_skeptic_agent(),
    }

    async def run(name: str, agent):
        try:
            async with agent:
                print(f"[{name}]  online ✓")
                await asyncio.Event().wait()
        except Exception as e:
            logging.getLogger("backend").warning("%s stopped: %s", name, e)

    # ── API server (uvicorn in the same event loop) ───────────────────────────
    import uvicorn
    from backend.api.main import app

    port = int(os.getenv("PORT", "8000"))
    api_config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=port,
        log_level="warning",
    )
    api_server = uvicorn.Server(api_config)

    print(f"[ARGUS]  Starting all agents + API on port {port}...\n")
    await asyncio.gather(
        api_server.serve(),
        *[run(name, agent) for name, agent in agents.items()],
    )


if __name__ == "__main__":
    asyncio.run(main())
