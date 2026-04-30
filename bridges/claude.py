# Pisces Moon OS — PocketMind Edition
# Copyright (C) 2026 Eric Becker / Fluid Fortune
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Claude.ai bridge — uses your Claude subscription."""
from .base import BridgeBase

class ClaudeBridge(BridgeBase):
    SERVICE_NAME = "claude"
    URL = "https://claude.ai"
    GRID_POSITION = 0   # top-left
    DEFAULT_SELECTORS = {
        "input_box": 'div[contenteditable="true"]',
        "response_block": 'div.font-claude-message, [data-testid="assistant-message"]',
    }
