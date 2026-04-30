# Pisces Moon OS — PocketMind Edition
# Copyright (C) 2026 Eric Becker / Fluid Fortune
# SPDX-License-Identifier: AGPL-3.0-or-later

"""ChatGPT bridge — uses your ChatGPT subscription."""
from .base import BridgeBase

class ChatGPTBridge(BridgeBase):
    SERVICE_NAME = "chatgpt"
    URL = "https://chatgpt.com"
    GRID_POSITION = 2   # top-right
    DEFAULT_SELECTORS = {
        "input_box": 'div#prompt-textarea, textarea[placeholder]',
        "response_block": 'div[data-message-author-role="assistant"] .markdown',
    }
