"""
╔══════════════════════════════════════════════════════════════════╗
║           PocketMind Bridge Server — bridge.py                   ║
║      Part of the Fluid Fortune / Pisces Moon Ecosystem           ║
╠══════════════════════════════════════════════════════════════════╣
║  This is the FastAPI server that sits between the ESP32-S3       ║
║  PocketMind device and your existing Claude.ai / Gemini Pro      ║
║  browser sessions running in Chromium on the VM.                 ║
║                                                                  ║
║  The device sends a message. The bridge types it into the        ║
║  active browser session. The browser session responds.           ║
║  The bridge sends the response back to the device.               ║
║                                                                  ║
║  No API keys. No extra cost. Your subscriptions do the work.     ║
╚══════════════════════════════════════════════════════════════════╝

Usage:
    python bridge.py

    Optional flags:
    --host      Host to bind to (default: 0.0.0.0)
    --port      Port to bind to (default: 8000)
    --target    Default AI target: claude | gemini (default: claude)
    --debug     Enable debug logging
"""

import asyncio
import argparse
import logging
import json
import time
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn

from claude_bridge import ClaudeBridge
from gemini_bridge import GeminiBridge
from memory import MemoryManager

# ─────────────────────────────────────────────────────────────────
# LOGGING
# ─────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
log = logging.getLogger("pocketmind.bridge")

# ─────────────────────────────────────────────────────────────────
# FASTAPI APP
# ─────────────────────────────────────────────────────────────────
app = FastAPI(
    title="PocketMind Bridge",
    description="Phantom-compatible bridge between ESP32 PocketMind device and Claude.ai / Gemini Pro",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────────────────────────
# GLOBAL STATE
# ─────────────────────────────────────────────────────────────────
bridges = {}          # target_name -> bridge instance
memory  = None        # MemoryManager instance
startup_time = None

# ─────────────────────────────────────────────────────────────────
# REQUEST / RESPONSE MODELS
# ─────────────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    target: str = "claude"      # "claude" or "gemini"
    device_id: str = "pocketmind"

class IdeaRequest(BaseModel):
    text: str
    device_id: str = "pocketmind"

class ChatResponse(BaseModel):
    response: str
    target: str
    timestamp: str
    duration_ms: int

class StatusResponse(BaseModel):
    status: str
    uptime_seconds: int
    bridges: dict
    memory_ok: bool
    timestamp: str

# ─────────────────────────────────────────────────────────────────
# STARTUP / SHUTDOWN
# ─────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    global bridges, memory, startup_time
    startup_time = time.time()
    log.info("PocketMind Bridge starting up...")

    # Init memory manager
    memory = MemoryManager()
    log.info(f"Memory manager ready — logs at: {memory.log_dir}")

    # Init bridges (they launch Chromium sessions)
    bridges["claude"] = ClaudeBridge()
    bridges["gemini"] = GeminiBridge()

    # Start browser sessions
    for name, bridge in bridges.items():
        try:
            await bridge.start()
            log.info(f"✓ {name} bridge ready")
        except Exception as e:
            log.error(f"✗ {name} bridge failed to start: {e}")

    log.info("PocketMind Bridge ready — listening for device connections")


@app.on_event("shutdown")
async def shutdown():
    log.info("PocketMind Bridge shutting down...")
    for name, bridge in bridges.items():
        try:
            await bridge.stop()
            log.info(f"✓ {name} bridge stopped")
        except Exception as e:
            log.error(f"✗ {name} bridge stop error: {e}")


# ─────────────────────────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    """Quick health check — ESP32 polls this to verify server is alive."""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


@app.get("/status", response_model=StatusResponse)
async def status():
    """Full status — bridge states, uptime, memory."""
    bridge_states = {}
    for name, bridge in bridges.items():
        bridge_states[name] = bridge.get_status()

    return StatusResponse(
        status="ok",
        uptime_seconds=int(time.time() - startup_time) if startup_time else 0,
        bridges=bridge_states,
        memory_ok=memory is not None,
        timestamp=datetime.now().isoformat()
    )


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """
    Main endpoint. ESP32 sends a message here.
    Bridge types it into the active browser session.
    Returns the AI response.
    """
    target = req.target.lower()

    if target not in bridges:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown target '{target}'. Valid targets: {list(bridges.keys())}"
        )

    bridge = bridges[target]

    if not bridge.is_ready():
        raise HTTPException(
            status_code=503,
            detail=f"{target} bridge is not ready. Check that Chromium is running and logged in."
        )

    log.info(f"[{target}] Device '{req.device_id}' → '{req.message[:60]}...'")

    t_start = time.time()
    try:
        response = await bridge.send_message(req.message)
    except Exception as e:
        log.error(f"[{target}] Bridge error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    duration_ms = int((time.time() - t_start) * 1000)
    timestamp = datetime.now().isoformat()

    log.info(f"[{target}] Response in {duration_ms}ms: '{response[:60]}...'")

    # Save to memory (Phantom-compatible JSONL format)
    if memory:
        memory.log_exchange(
            device_id=req.device_id,
            target=target,
            user_message=req.message,
            ai_response=response,
            timestamp=timestamp,
            duration_ms=duration_ms
        )

    return ChatResponse(
        response=response,
        target=target,
        timestamp=timestamp,
        duration_ms=duration_ms
    )


@app.post("/idea")
async def capture_idea(req: IdeaRequest):
    """
    Rorolee-style idea capture. Device sends a quick thought.
    Bridge sends it to Claude with a structuring prompt.
    Returns structured version + saves to ideas log.
    """
    target = "claude"   # Ideas always go to Claude
    bridge = bridges.get(target)

    if not bridge or not bridge.is_ready():
        # Fallback: save raw idea even if bridge is down
        if memory:
            memory.log_idea(req.text, structured=None)
        return {"saved": True, "structured": None, "raw": req.text}

    # Ask Claude to structure the idea
    structuring_prompt = (
        f"I just had an idea I want to capture quickly. "
        f"Please structure this into a clear, actionable note with a title, "
        f"one sentence summary, and 2-3 bullet points of next steps. "
        f"Keep it concise. The idea: {req.text}"
    )

    try:
        structured = await bridge.send_message(structuring_prompt)
    except Exception as e:
        log.error(f"Idea structuring failed: {e}")
        structured = None

    if memory:
        memory.log_idea(req.text, structured=structured)

    return {
        "saved": True,
        "raw": req.text,
        "structured": structured
    }


@app.get("/history")
async def get_history(limit: int = 20, target: str = None):
    """
    Returns recent conversation history.
    ESP32 can use this to show past exchanges on device.
    """
    if not memory:
        return {"history": []}

    history = memory.get_recent(limit=limit, target=filter)
    return {"history": history, "count": len(history)}


@app.post("/reload_selectors")
async def reload_selectors():
    """
    Hot-reload selectors.json without restarting the server.
    Call this when Claude.ai or Gemini updates their UI.
    """
    reloaded = []
    for name, bridge in bridges.items():
        try:
            bridge.reload_selectors()
            reloaded.append(name)
        except Exception as e:
            log.error(f"Selector reload failed for {name}: {e}")

    return {"reloaded": reloaded}


# ─────────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PocketMind Bridge Server")
    parser.add_argument("--host",   default="0.0.0.0",  help="Host to bind")
    parser.add_argument("--port",   default=8000, type=int, help="Port to bind")
    parser.add_argument("--debug",  action="store_true",  help="Debug logging")
    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    log.info(f"Starting PocketMind Bridge on {args.host}:{args.port}")
    uvicorn.run(
        "bridge:app",
        host=args.host,
        port=args.port,
        reload=False,
        log_level="debug" if args.debug else "info"
    )
