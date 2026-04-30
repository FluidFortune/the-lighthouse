# Pisces Moon OS — PocketMind Edition
# Copyright (C) 2026 Eric Becker / Fluid Fortune
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Perplexity bridge — uses your Perplexity subscription."""
from .base import BridgeBase

class PerplexityBridge(BridgeBase):
    SERVICE_NAME = "perplexity"
    URL = "https://www.perplexity.ai"
    GRID_POSITION = 4   # bottom-middle
    DEFAULT_SELECTORS = {
        "input_box": 'textarea[placeholder*="Ask"], div[contenteditable="true"]',
        "response_block": 'div.prose',
    }
