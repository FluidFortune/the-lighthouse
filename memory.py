"""
╔══════════════════════════════════════════════════════════════════╗
║         PocketMind — memory.py                                   ║
║         Phantom-compatible conversation memory manager           ║
╠══════════════════════════════════════════════════════════════════╣
║  Writes JSONL logs in the same format as The Phantom.            ║
║  Every PocketMind conversation is readable by Phantom's          ║
║  memory distillation and vector search systems.                  ║
║                                                                  ║
║  File structure:                                                  ║
║  memory/                                                         ║
║  ├── conversations/                                              ║
║  │   ├── 2026-04-25.jsonl   ← daily conversation logs           ║
║  │   └── 2026-04-26.jsonl                                        ║
║  ├── ideas/                                                      ║
║  │   └── ideas.jsonl        ← captured ideas                    ║
║  └── profile/                                                    ║
║      └── user_profile.json  ← persistent user facts             ║
╚══════════════════════════════════════════════════════════════════╝
"""

import json
import logging
from datetime import datetime
from pathlib import Path

log = logging.getLogger("pocketmind.memory")

MEMORY_DIR = Path(__file__).parent / "memory"


class MemoryManager:

    def __init__(self):
        self.log_dir = MEMORY_DIR
        self._init_dirs()

    def _init_dirs(self):
        """Create memory directory structure."""
        (self.log_dir / "conversations").mkdir(parents=True, exist_ok=True)
        (self.log_dir / "ideas").mkdir(parents=True, exist_ok=True)
        (self.log_dir / "profile").mkdir(parents=True, exist_ok=True)
        log.info(f"Memory directories ready at {self.log_dir}")

    # ─────────────────────────────────────────────────────────────
    # CONVERSATION LOGGING
    # ─────────────────────────────────────────────────────────────
    def log_exchange(
        self,
        device_id: str,
        target: str,
        user_message: str,
        ai_response: str,
        timestamp: str,
        duration_ms: int
    ):
        """
        Append a conversation exchange to today's JSONL log.
        Format is Phantom-compatible.
        """
        today = datetime.now().strftime("%Y-%m-%d")
        log_file = self.log_dir / "conversations" / f"{today}.jsonl"

        # Write user turn
        user_entry = {
            "timestamp": timestamp,
            "device_id": device_id,
            "target": target,
            "role": "user",
            "content": user_message
        }

        # Write assistant turn
        assistant_entry = {
            "timestamp": timestamp,
            "device_id": device_id,
            "target": target,
            "role": "assistant",
            "content": ai_response,
            "duration_ms": duration_ms
        }

        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(user_entry, ensure_ascii=False) + "\n")
                f.write(json.dumps(assistant_entry, ensure_ascii=False) + "\n")
        except Exception as e:
            log.error(f"Failed to write conversation log: {e}")

    # ─────────────────────────────────────────────────────────────
    # IDEA CAPTURE
    # ─────────────────────────────────────────────────────────────
    def log_idea(self, raw_text: str, structured: str = None):
        """
        Save a captured idea to the ideas log.
        Both raw and structured versions are stored.
        """
        idea_file = self.log_dir / "ideas" / "ideas.jsonl"

        entry = {
            "timestamp": datetime.now().isoformat(),
            "raw": raw_text,
            "structured": structured
        }

        try:
            with open(idea_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            log.info(f"Idea logged: '{raw_text[:50]}...'")
        except Exception as e:
            log.error(f"Failed to write idea log: {e}")

    # ─────────────────────────────────────────────────────────────
    # HISTORY RETRIEVAL
    # ─────────────────────────────────────────────────────────────
    def get_recent(self, limit: int = 20, target: str = None) -> list:
        """
        Return recent conversation exchanges from logs.
        Optionally filter by target (claude/gemini).
        """
        conv_dir = self.log_dir / "conversations"
        entries = []

        # Read log files newest first
        log_files = sorted(conv_dir.glob("*.jsonl"), reverse=True)

        for log_file in log_files:
            if len(entries) >= limit:
                break
            try:
                with open(log_file, encoding="utf-8") as f:
                    lines = f.readlines()
                for line in reversed(lines):
                    if len(entries) >= limit:
                        break
                    try:
                        entry = json.loads(line.strip())
                        if target and entry.get("target") != target:
                            continue
                        entries.append(entry)
                    except json.JSONDecodeError:
                        continue
            except Exception as e:
                log.error(f"Failed to read log {log_file}: {e}")

        return list(reversed(entries))

    # ─────────────────────────────────────────────────────────────
    # USER PROFILE
    # ─────────────────────────────────────────────────────────────
    def get_profile(self) -> dict:
        """Load user profile / facts file."""
        profile_file = self.log_dir / "profile" / "user_profile.json"
        if profile_file.exists():
            try:
                with open(profile_file) as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def update_profile(self, updates: dict):
        """Merge updates into user profile."""
        profile = self.get_profile()
        profile.update(updates)
        profile["last_updated"] = datetime.now().isoformat()

        profile_file = self.log_dir / "profile" / "user_profile.json"
        try:
            with open(profile_file, "w") as f:
                json.dump(profile, f, indent=2)
        except Exception as e:
            log.error(f"Failed to update profile: {e}")

    # ─────────────────────────────────────────────────────────────
    # STATS
    # ─────────────────────────────────────────────────────────────
    def get_stats(self) -> dict:
        """Quick stats for status display."""
        conv_dir = self.log_dir / "conversations"
        idea_file = self.log_dir / "ideas" / "ideas.jsonl"

        total_exchanges = 0
        total_days = 0

        for log_file in conv_dir.glob("*.jsonl"):
            total_days += 1
            try:
                with open(log_file) as f:
                    total_exchanges += sum(1 for _ in f) // 2  # pairs
            except Exception:
                pass

        total_ideas = 0
        if idea_file.exists():
            try:
                with open(idea_file) as f:
                    total_ideas = sum(1 for _ in f)
            except Exception:
                pass

        return {
            "total_exchanges": total_exchanges,
            "total_days": total_days,
            "total_ideas": total_ideas
        }
