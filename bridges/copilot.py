# Pisces Moon OS — PocketMind Edition
# Copyright (C) 2026 Eric Becker / Fluid Fortune
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Copilot bridge — uses your Microsoft Copilot subscription."""
from .base import BridgeBase

class CopilotBridge(BridgeBase):
    SERVICE_NAME = "copilot"
    URL = "https://copilot.microsoft.com"
    GRID_POSITION = 5   # bottom-right
    DEFAULT_SELECTORS = {
        "input_box": 'textarea[placeholder*="Message"], div[contenteditable="true"]',
        "response_block": 'div[data-content="ai-message"]',
    }
