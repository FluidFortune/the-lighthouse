# Pisces Moon OS — PocketMind Edition
# Copyright (C) 2026 Eric Becker / Fluid Fortune
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Gemini bridge — uses your Google AI subscription."""
from .base import BridgeBase

class GeminiBridge(BridgeBase):
    SERVICE_NAME = "gemini"
    URL = "https://gemini.google.com"
    GRID_POSITION = 1   # top-middle
    DEFAULT_SELECTORS = {
        "input_box": 'div.ql-editor[contenteditable="true"], rich-textarea div[contenteditable="true"]',
        "response_block": 'message-content, .markdown',
    }
