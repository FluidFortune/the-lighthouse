"""
THE LIGHTHOUSE — bridge.py
Copyright (C) 2026 Eric Becker / Fluid Fortune
SPDX-License-Identifier: AGPL-3.0-or-later

Architecture:
    User runs: python bridge.py
    Six visible Chromium browsers open
    User is logged into all six with their subscriptions
    HTTP requests come in via FastAPI on port 8000
    Bridge types into the visible browser at human speed
    Bridge reads whatever the browser displays back
    Returns it via HTTP

That's it. No headless. No xvfb. No systemd. No tricks.
Just real browsers being used by a Python helper.

YOUR SIGNAL. YOUR SHORE.
"""

import asyncio
import logging
import json
import time
import signal
import sys
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from bridges.claude import ClaudeBridge
from bridges.gemini import GeminiBridge
from bridges.chatgpt import ChatGPTBridge
from bridges.deepseek import DeepSeekBridge
from bridges.perplexity import PerplexityBridge
from bridges.copilot import CopilotBridge
from memory import MemoryManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S"
)
log = logging.getLogger("lighthouse")

# ─────────────────────────────────────────────────────────────────
# FASTAPI APP
# ─────────────────────────────────────────────────────────────────
app = FastAPI(title="The Lighthouse", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────────────────────────
# GLOBAL STATE
# ─────────────────────────────────────────────────────────────────
bridges = {}
memory = None
startup_time = None

# ─────────────────────────────────────────────────────────────────
# REQUEST MODELS
# ─────────────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    target: str = "claude"
    device_id: str = "default"

class ChatResponse(BaseModel):
    response: str
    target: str
    timestamp: str
    duration_ms: int

# ─────────────────────────────────────────────────────────────────
# ENDPOINTS
# ─────────────────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {
        "service": "The Lighthouse",
        "version": "2.0.0",
        "tagline": "YOUR SIGNAL. YOUR SHORE.",
        "uptime_seconds": int(time.time() - startup_time) if startup_time else 0,
        "bridges": {name: b.is_ready() for name, b in bridges.items()},
    }

@app.get("/health")
async def health():
    ready_count = sum(1 for b in bridges.values() if b.is_ready())
    return {
        "status": "ok" if ready_count > 0 else "starting",
        "bridges_ready": ready_count,
        "bridges_total": len(bridges),
    }

@app.get("/status")
async def status():
    return {
        "uptime_seconds": int(time.time() - startup_time) if startup_time else 0,
        "bridges": {name: b.get_status() for name, b in bridges.items()},
        "timestamp": datetime.now().isoformat(),
    }

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    target = req.target.lower()

    if target not in bridges:
        raise HTTPException(400, f"Unknown target. Available: {list(bridges.keys())}")

    bridge = bridges[target]
    if not bridge.is_ready():
        raise HTTPException(503, f"{target} bridge not ready. Check the browser is open and logged in.")

    log.info(f"[{target}] {req.device_id}: {req.message[:80]}")

    t_start = time.time()
    try:
        response = await bridge.send_message(req.message)
    except Exception as e:
        log.error(f"[{target}] Error: {e}")
        raise HTTPException(500, str(e))

    duration_ms = int((time.time() - t_start) * 1000)
    timestamp = datetime.now().isoformat()

    log.info(f"[{target}] Response in {duration_ms}ms: {response[:80]}")

    if memory:
        memory.log_exchange(
            device_id=req.device_id,
            target=target,
            user_message=req.message,
            ai_response=response,
            timestamp=timestamp,
            duration_ms=duration_ms,
        )

    return ChatResponse(
        response=response,
        target=target,
        timestamp=timestamp,
        duration_ms=duration_ms,
    )

@app.post("/reload_selectors")
async def reload_selectors():
    for bridge in bridges.values():
        bridge.reload_selectors()
    return {"reloaded": True}

# ─────────────────────────────────────────────────────────────────
# STARTUP / SHUTDOWN
# ─────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    global memory, startup_time, bridges
    startup_time = time.time()

    print()
    print("=" * 60)
    print("  THE LIGHTHOUSE")
    print("  Your Signal. Your Shore.")
    print("=" * 60)
    print()
    print("  Six browsers will open. Make sure you're logged into:")
    print("    • Claude.ai")
    print("    • Gemini")
    print("    • ChatGPT")
    print("    • DeepSeek")
    print("    • Perplexity")
    print("    • Copilot")
    print()
    print("  If a browser asks for login, log in. Sessions are saved.")
    print("  Press Ctrl+C to shut down cleanly.")
    print()
    print("=" * 60)
    print()

    memory = MemoryManager(Path(__file__).parent / "memory")

    # Initialize all six bridges
    bridges["claude"] = ClaudeBridge()
    bridges["gemini"] = GeminiBridge()
    bridges["chatgpt"] = ChatGPTBridge()
    bridges["deepseek"] = DeepSeekBridge()
    bridges["perplexity"] = PerplexityBridge()
    bridges["copilot"] = CopilotBridge()

    # Start them in parallel — six browsers opening at once
    log.info("Opening six browsers...")
    await asyncio.gather(
        *(b.start() for b in bridges.values()),
        return_exceptions=True
    )

    ready = [n for n, b in bridges.items() if b.is_ready()]
    log.info(f"Bridges ready: {ready}")
    log.info(f"Lighthouse is lit. Listening on port 8000.")

@app.on_event("shutdown")
async def shutdown():
    log.info("Shutting down — closing all browsers...")
    for bridge in bridges.values():
        try:
            await bridge.stop()
        except Exception as e:
            log.warning(f"Error closing bridge: {e}")
    log.info("All browsers closed. Goodbye.")

# ─────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Trap Ctrl+C cleanly
    def handle_sigint(signum, frame):
        print("\n\nShutting down... please wait.\n")
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_sigint)

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
    )
