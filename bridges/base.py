# Pisces Moon OS — PocketMind Edition
# Copyright (C) 2026 Eric Becker / Fluid Fortune
# SPDX-License-Identifier: AGPL-3.0-or-later

"""
THE LIGHTHOUSE — bridges/base.py
Base class for all AI bridges. Each subclass defines:
  - SERVICE_NAME (e.g. "claude")
  - URL (e.g. "https://claude.ai")
  - DEFAULT_SELECTORS dict
  - GRID_POSITION (0-5) for tiled window layout

Browser windows tile in a 3x2 grid by default (works for 1080p+ desktops).
Override LIGHTHOUSE_GRID_COLS / LIGHTHOUSE_GRID_ROWS env vars to change.
"""

import asyncio
import json
import logging
import os
import time
import random
from pathlib import Path

from playwright.async_api import async_playwright

PROFILES_DIR = Path(__file__).parent.parent / "browser_profiles"
SELECTORS_FILE = Path(__file__).parent.parent / "selectors.json"

# Grid configuration — overridable via env
GRID_COLS = int(os.environ.get("LIGHTHOUSE_GRID_COLS", "3"))
GRID_ROWS = int(os.environ.get("LIGHTHOUSE_GRID_ROWS", "2"))
SCREEN_W = int(os.environ.get("LIGHTHOUSE_SCREEN_W", "1920"))
SCREEN_H = int(os.environ.get("LIGHTHOUSE_SCREEN_H", "1080"))

# Each tile size
TILE_W = SCREEN_W // GRID_COLS
TILE_H = SCREEN_H // GRID_ROWS


class BridgeBase:
    SERVICE_NAME = "override_me"
    URL = "https://example.com"
    DEFAULT_SELECTORS = {}
    GRID_POSITION = 0   # 0=top-left, 1=top-mid, 2=top-right, 3=bot-left, etc.

    def __init__(self):
        self.log = logging.getLogger(f"lighthouse.{self.SERVICE_NAME}")
        self._playwright = None
        self._context = None
        self._page = None
        self._ready = False
        self._selectors = self._load_selectors()

    # ─────────────────────────────────────────────────────────────
    # SELECTORS
    # ─────────────────────────────────────────────────────────────
    def _load_selectors(self):
        if SELECTORS_FILE.exists():
            with open(SELECTORS_FILE) as f:
                data = json.load(f)
                return data.get(self.SERVICE_NAME, self.DEFAULT_SELECTORS)
        return self.DEFAULT_SELECTORS

    def reload_selectors(self):
        self._selectors = self._load_selectors()
        self.log.info("Selectors reloaded")

    # ─────────────────────────────────────────────────────────────
    # GRID POSITIONING
    # ─────────────────────────────────────────────────────────────
    def _get_window_position(self):
        """Calculate (x, y, w, h) for this bridge's tile in the grid."""
        col = self.GRID_POSITION % GRID_COLS
        row = self.GRID_POSITION // GRID_COLS
        x = col * TILE_W
        y = row * TILE_H
        return x, y, TILE_W, TILE_H

    # ─────────────────────────────────────────────────────────────
    # LIFECYCLE
    # ─────────────────────────────────────────────────────────────
    async def start(self):
        """Open a visible browser tile. User logs in if needed. Stay open."""
        x, y, w, h = self._get_window_position()
        self.log.info(f"Opening {self.SERVICE_NAME} at tile ({x},{y}) size {w}x{h}")

        profile_dir = PROFILES_DIR / self.SERVICE_NAME
        profile_dir.mkdir(parents=True, exist_ok=True)

        self._playwright = await async_playwright().start()

        # Browser args — position window via Chromium flags
        chromium_args = [
            "--no-sandbox",
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            f"--window-position={x},{y}",
            f"--window-size={w},{h}",
        ]

        self._context = await self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            slow_mo=0,
            viewport={"width": w - 20, "height": h - 80},  # account for browser chrome
            args=chromium_args,
        )

        # Use existing tab or open new
        pages = self._context.pages
        self._page = pages[0] if pages else await self._context.new_page()

        # Navigate to the target site
        if self.URL not in self._page.url:
            self.log.info(f"Navigating to {self.URL}")
            try:
                await self._page.goto(self.URL, wait_until="domcontentloaded", timeout=30000)
                await asyncio.sleep(3)
            except Exception as e:
                self.log.warning(f"Navigation slow or failed: {e}")

        # Check if logged in
        if await self._is_logged_in():
            self.log.info(f"✓ {self.SERVICE_NAME} session active — ready")
            self._ready = True
        else:
            self.log.warning(
                f"⚠ {self.SERVICE_NAME} not logged in — "
                f"please log in manually in the {self.SERVICE_NAME} window. "
                f"Bridge will become ready automatically once you're in."
            )
            asyncio.create_task(self._poll_for_login())

    async def stop(self):
        """Close the browser cleanly."""
        self._ready = False
        if self._context:
            try:
                await self._context.close()
            except Exception:
                pass
        if self._playwright:
            try:
                await self._playwright.stop()
            except Exception:
                pass

    async def _is_logged_in(self):
        """Check for the input box — only present when logged in."""
        try:
            await self._page.wait_for_selector(
                self._selectors["input_box"],
                timeout=8000,
                state="visible"
            )
            return True
        except Exception:
            return False

    async def _poll_for_login(self):
        """Wait patiently for user to log in."""
        while not self._ready:
            await asyncio.sleep(5)
            try:
                if await self._is_logged_in():
                    self.log.info(f"✓ {self.SERVICE_NAME} login detected — ready")
                    self._ready = True
            except Exception:
                continue

    # ─────────────────────────────────────────────────────────────
    # STATUS
    # ─────────────────────────────────────────────────────────────
    def is_ready(self):
        return self._ready

    def get_status(self):
        return {
            "ready": self._ready,
            "service": self.SERVICE_NAME,
            "url": self._page.url if self._page else None,
            "tile": self.GRID_POSITION,
        }

    # ─────────────────────────────────────────────────────────────
    # SEND MESSAGE — TYPE LIKE A HUMAN, READ THE BROWSER
    # ─────────────────────────────────────────────────────────────
    async def send_message(self, message):
        """
        1. Click the input box
        2. Clear any leftover text
        3. Type at human speed
        4. Press Enter
        5. Wait for the response to render
        6. Read the latest response block
        """
        if not self._ready:
            raise RuntimeError(f"{self.SERVICE_NAME} bridge not ready")

        page = self._page

        input_box = await page.wait_for_selector(
            self._selectors["input_box"],
            timeout=15000,
            state="visible"
        )

        await input_box.click()
        await asyncio.sleep(0.4)

        await page.keyboard.press("Control+A")
        await asyncio.sleep(0.1)
        await page.keyboard.press("Backspace")
        await asyncio.sleep(0.3)

        response_selector = self._selectors["response_block"]
        before_count = await page.locator(response_selector).count()

        # Type at human speed — random delay per character
        for char in message:
            await page.keyboard.type(char)
            await asyncio.sleep(random.uniform(0.02, 0.08))

        await asyncio.sleep(0.5)

        await page.keyboard.press("Enter")
        self.log.info(f"Message sent: {message[:60]}")

        await asyncio.sleep(2)
        response_text = await self._wait_and_read_response(before_count)

        return response_text

    async def _wait_and_read_response(self, before_count, timeout=180):
        """Wait for new response block, wait for text to stabilize, return it."""
        page = self._page
        response_selector = self._selectors["response_block"]
        deadline = time.time() + timeout

        # Wait for new block
        while time.time() < deadline:
            try:
                count = await page.locator(response_selector).count()
                if count > before_count:
                    break
            except Exception:
                pass
            await asyncio.sleep(0.5)
        else:
            return "[Timeout — no response appeared]"

        # Wait for streaming to stop
        last_text = ""
        stable_count = 0
        while time.time() < deadline:
            try:
                blocks = page.locator(response_selector)
                total = await blocks.count()
                latest = blocks.nth(total - 1)
                current_text = await latest.inner_text()

                if current_text == last_text and current_text:
                    stable_count += 1
                    if stable_count >= 4:
                        return current_text.strip()
                else:
                    stable_count = 0
                    last_text = current_text
            except Exception as e:
                self.log.debug(f"Read attempt failed (will retry): {e}")

            await asyncio.sleep(0.5)

        if last_text:
            return last_text.strip()
        return "[Response timed out while reading]"
