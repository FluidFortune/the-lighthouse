# Pisces Moon OS — PocketMind Edition
# Copyright (C) 2026 Eric Becker / Fluid Fortune
# SPDX-License-Identifier: AGPL-3.0-or-later

"""DeepSeek bridge — uses your DeepSeek subscription."""
from .base import BridgeBase

class DeepSeekBridge(BridgeBase):
    SERVICE_NAME = "deepseek"
    URL = "https://chat.deepseek.com"
    GRID_POSITION = 3   # bottom-left
    DEFAULT_SELECTORS = {
        "input_box": 'textarea#chat-input, div[contenteditable="true"]',
        "response_block": 'div.ds-markdown, div.message-content',
    }
