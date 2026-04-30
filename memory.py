# Pisces Moon OS — PocketMind Edition
# Copyright (C) 2026 Eric Becker / Fluid Fortune
# SPDX-License-Identifier: AGPL-3.0-or-later

"""
THE LIGHTHOUSE — memory.py
Phantom-compatible JSONL conversation log.
Every exchange written to disk for audit and replay.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

log = logging.getLogger("lighthouse.memory")


class MemoryManager:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.exchanges_file = self.base_dir / "exchanges.jsonl"
        self.ideas_file = self.base_dir / "ideas.jsonl"
        log.info(f"Memory ready at {self.base_dir}")

    def log_exchange(self, device_id, target, user_message, ai_response,
                     timestamp=None, duration_ms=0):
        record = {
            "timestamp": timestamp or datetime.now().isoformat(),
            "device_id": device_id,
            "target": target,
            "user_message": user_message,
            "ai_response": ai_response,
            "duration_ms": duration_ms,
        }
        with open(self.exchanges_file, "a") as f:
            f.write(json.dumps(record) + "\n")

    def log_idea(self, raw_text, structured=None):
        record = {
            "timestamp": datetime.now().isoformat(),
            "raw": raw_text,
            "structured": structured,
        }
        with open(self.ideas_file, "a") as f:
            f.write(json.dumps(record) + "\n")
