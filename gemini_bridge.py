"""
╔══════════════════════════════════════════════════════════════════╗
║         PocketMind — gemini_bridge.py                            ║
║         Playwright controller for Gemini Pro                     ║
╠══════════════════════════════════════════════════════════════════╣
║  Controls a persistent Chromium session logged into Gemini.      ║
║  Structurally identical to claude_bridge.py —                    ║
║  same pattern, different selectors and URL.                      ║
╚══════════════════════════════════════════════════════════════════╝
"""

import asyncio
import json
import logging
import time
from pathlib import Path

from playwright.async_api import async_playwright, Page, Browser, BrowserContext

log = logging.getLogger("pocketmind.gemini")

PROFILE_DIR = Path(__file__).parent / "browser_profiles" / "gemini"
SELECTORS_FILE = Path(__file__).parent / "selectors.json"
GEMINI_URL = "https://gemini.google.com"


class GeminiBridge:

    def __init__(self):
        self._playwright = None
        self._browser: Browser = None
        self._context: BrowserContext = None
        self._page: Page = None
        self._ready = False
        self._selectors = self._load_selectors()

    # ─────────────────────────────────────────────────────────────
    # SELECTORS
    # ─────────────────────────────────────────────────────────────
    def _load_selectors(self) -> dict:
        if SELECTORS_FILE.exists():
            with open(SELECTORS_FILE) as f:
                data = json.load(f)
                return data.get("gemini", {})
        return {
            "input_box":            'div[contenteditable="true"][role="textbox"], rich-textarea div[contenteditable="true"]',
            "send_button":          'button[aria-label="Send message"], button.send-button',
            "stop_button":          'button[aria-label="Stop generating"], button[aria-label="Stop"]',
            "response_block":       'div.response-content, model-response .markdown, .model-response-text',
            "streaming_indicator":  'button[aria-label="Stop generating"]',
        }

    def reload_selectors(self):
        self._selectors = self._load_selectors()
        log.info("Gemini selectors reloaded")

    # ─────────────────────────────────────────────────────────────
    # LIFECYCLE
    # ─────────────────────────────────────────────────────────────
    async def start(self):
        """Launch Chromium with persistent Gemini profile."""
        log.info("Starting Gemini bridge...")
        PROFILE_DIR.mkdir(parents=True, exist_ok=True)

        self._playwright = await async_playwright().start()

        self._context = await self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            slow_mo=50,
            viewport={"width": 1280, "height": 900},
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
            ]
        )

        pages = self._context.pages
        self._page = pages[0] if pages else await self._context.new_page()

        current_url = self._page.url
        if "gemini.google.com" not in current_url:
            log.info("Navigating to Gemini...")
            await self._page.goto(GEMINI_URL, wait_until="domcontentloaded")
            await asyncio.sleep(2)

        if await self._is_logged_in():
            log.info("✓ Gemini session active")
            self._ready = True
        else:
            log.warning(
                "Gemini not logged in. "
                "Please log in manually in the Chromium window."
            )
            asyncio.create_task(self._wait_for_login())

    async def stop(self):
        self._ready = False
        if self._context:
            await self._context.close()
        if self._playwright:
            await self._playwright.stop()

    # ─────────────────────────────────────────────────────────────
    # LOGIN DETECTION
    # ─────────────────────────────────────────────────────────────
    async def _is_logged_in(self) -> bool:
        try:
            await self._page.wait_for_selector(
                self._selectors["input_box"],
                timeout=5000
            )
            return True
        except Exception:
            return False

    async def _wait_for_login(self):
        log.info("Waiting for manual Gemini login...")
        while not self._ready:
            await asyncio.sleep(3)
            if await self._is_logged_in():
                log.info("✓ Gemini login detected — bridge ready")
                self._ready = True

    # ─────────────────────────────────────────────────────────────
    # STATUS
    # ─────────────────────────────────────────────────────────────
    def is_ready(self) -> bool:
        return self._ready

    def get_status(self) -> dict:
        return {
            "ready": self._ready,
            "url": self._page.url if self._page else None,
            "profile": str(PROFILE_DIR)
        }

    # ─────────────────────────────────────────────────────────────
    # CORE: SEND MESSAGE
    # ─────────────────────────────────────────────────────────────
    async def send_message(self, message: str) -> str:
        if not self._ready:
            raise RuntimeError("Gemini bridge not ready")

        page = self._page

        # ── 1. Find input ─────────────────────────────────────────
        input_box = await page.wait_for_selector(
            self._selectors["input_box"],
            timeout=10000
        )
        await input_box.click()
        await asyncio.sleep(0.3)

        # ── 2. Clear existing text ────────────────────────────────
        await page.keyboard.press("Control+a")
        await page.keyboard.press("Backspace")
        await asyncio.sleep(0.2)

        # ── 3. Type message ───────────────────────────────────────
        await input_box.type(message, delay=30)
        await asyncio.sleep(0.5)

        # ── 4. Count existing responses ───────────────────────────
        before_count = await page.locator(
            self._selectors["response_block"]
        ).count()

        # ── 5. Submit ─────────────────────────────────────────────
        await page.keyboard.press("Enter")
        log.debug("Message sent to Gemini, waiting for response...")

        await asyncio.sleep(1.5)

        # ── 6. Wait for completion ────────────────────────────────
        await self._wait_for_stream_complete(timeout=120)

        # ── 7. Extract response ───────────────────────────────────
        response = await self._extract_latest_response(before_count)

        return response

    async def _wait_for_stream_complete(self, timeout: int = 120):
        page = self._page
        deadline = time.time() + timeout

        # Wait for stop button to appear
        try:
            await page.wait_for_selector(
                self._selectors["streaming_indicator"],
                timeout=10000
            )
            log.debug("Gemini streaming started...")
        except Exception:
            log.debug("Gemini streaming indicator not detected")

        # Wait for stop button to disappear
        while time.time() < deadline:
            try:
                count = await page.locator(
                    self._selectors["streaming_indicator"]
                ).count()
                if count == 0:
                    log.debug("Gemini streaming complete")
                    break
            except Exception:
                break
            await asyncio.sleep(0.5)

        await asyncio.sleep(1.0)

    async def _extract_latest_response(self, before_count: int) -> str:
        page = self._page
        selector = self._selectors["response_block"]

        try:
            await page.wait_for_selector(selector, timeout=30000)

            blocks = page.locator(selector)
            total = await blocks.count()

            if total == 0:
                return "[No response received]"

            last_block = blocks.nth(total - 1)
            text = await last_block.inner_text()
            text = text.strip()

            return text if text else "[Empty response]"

        except Exception as e:
            log.error(f"Failed to extract Gemini response: {e}")
            return f"[Error extracting response: {str(e)}]"
