"""
╔══════════════════════════════════════════════════════════════════╗
║         PocketMind — claude_bridge.py                            ║
║         Playwright controller for Claude.ai                      ║
╠══════════════════════════════════════════════════════════════════╣
║  Controls a persistent Chromium session logged into Claude.ai.   ║
║  Sends messages, waits for streaming to complete, returns text.  ║
║                                                                  ║
║  Selectors live in selectors.json — update that file when        ║
║  Claude.ai updates their UI. No code changes needed.             ║
╚══════════════════════════════════════════════════════════════════╝
"""

import asyncio
import json
import logging
import time
from pathlib import Path

from playwright.async_api import async_playwright, Page, Browser, BrowserContext

log = logging.getLogger("pocketmind.claude")

# Path to persistent browser profile — survives restarts
PROFILE_DIR = Path(__file__).parent / "browser_profiles" / "claude"
SELECTORS_FILE = Path(__file__).parent / "selectors.json"

# Claude.ai URL — point to your specific Project if you have one set up
CLAUDE_URL = "https://claude.ai"


class ClaudeBridge:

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
                return data.get("claude", {})
        # Fallback defaults — update selectors.json when UI changes
        return {
            "input_box":        '[data-placeholder="How can I help you today?"], div[contenteditable="true"], textarea[placeholder]',
            "send_button":      'button[aria-label="Send message"], button[type="submit"]',
            "stop_button":      'button[aria-label="Stop"], button[aria-label="Stop generating"]',
            "response_block":   'div[data-testid="assistant-message"], .assistant-message, [data-message-author-role="assistant"]',
            "streaming_indicator": 'button[aria-label="Stop"], button[aria-label="Stop generating"]',
        }

    def reload_selectors(self):
        self._selectors = self._load_selectors()
        log.info("Claude selectors reloaded")

    # ─────────────────────────────────────────────────────────────
    # LIFECYCLE
    # ─────────────────────────────────────────────────────────────
    async def start(self):
        """Launch Chromium with persistent profile, navigate to Claude.ai."""
        log.info("Starting Claude bridge...")
        PROFILE_DIR.mkdir(parents=True, exist_ok=True)

        self._playwright = await async_playwright().start()

        # Launch with persistent context so login session survives restarts
        self._context = await self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,         # Visible window — you can manually interact
            slow_mo=50,             # Human-like timing
            viewport={"width": 1280, "height": 900},
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",  # Don't announce automation
            ]
        )

        # Use existing page or open new one
        pages = self._context.pages
        self._page = pages[0] if pages else await self._context.new_page()

        # Navigate to Claude.ai if not already there
        current_url = self._page.url
        if "claude.ai" not in current_url:
            log.info("Navigating to Claude.ai...")
            await self._page.goto(CLAUDE_URL, wait_until="domcontentloaded")
            await asyncio.sleep(2)

        # Check if we're logged in
        if await self._is_logged_in():
            log.info("✓ Claude.ai session active")
            self._ready = True
        else:
            log.warning(
                "Claude.ai not logged in. "
                "Please log in manually in the Chromium window, then the bridge will be ready."
            )
            # Start a background task to wait for login
            asyncio.create_task(self._wait_for_login())

    async def stop(self):
        """Close browser gracefully."""
        self._ready = False
        if self._context:
            await self._context.close()
        if self._playwright:
            await self._playwright.stop()

    # ─────────────────────────────────────────────────────────────
    # LOGIN DETECTION
    # ─────────────────────────────────────────────────────────────
    async def _is_logged_in(self) -> bool:
        """Check if we have an active Claude.ai session."""
        try:
            # Look for the input box — only present when logged in
            await self._page.wait_for_selector(
                self._selectors["input_box"],
                timeout=5000
            )
            return True
        except Exception:
            return False

    async def _wait_for_login(self):
        """Poll until user logs in manually."""
        log.info("Waiting for manual Claude.ai login...")
        while not self._ready:
            await asyncio.sleep(3)
            if await self._is_logged_in():
                log.info("✓ Claude.ai login detected — bridge ready")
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
    # CORE: SEND MESSAGE AND GET RESPONSE
    # ─────────────────────────────────────────────────────────────
    async def send_message(self, message: str) -> str:
        """
        Type message into Claude.ai, submit it, wait for
        streaming to complete, return the response text.
        """
        if not self._ready:
            raise RuntimeError("Claude bridge not ready")

        page = self._page

        # ── 1. Find and focus the input box ──────────────────────
        input_box = await page.wait_for_selector(
            self._selectors["input_box"],
            timeout=10000
        )
        await input_box.click()
        await asyncio.sleep(0.3)

        # ── 2. Clear any existing text ────────────────────────────
        await input_box.select_all()
        await page.keyboard.press("Backspace")
        await asyncio.sleep(0.2)

        # ── 3. Type the message with human-like timing ────────────
        await input_box.type(message, delay=30)
        await asyncio.sleep(0.5)

        # ── 4. Count existing response blocks before sending ──────
        before_count = await page.locator(
            self._selectors["response_block"]
        ).count()

        # ── 5. Send the message ───────────────────────────────────
        await page.keyboard.press("Enter")
        log.debug(f"Message sent, waiting for response...")

        # ── 6. Wait for streaming to start ───────────────────────
        await asyncio.sleep(1.5)

        # ── 7. Wait for streaming to finish ──────────────────────
        await self._wait_for_stream_complete(timeout=120)

        # ── 8. Extract the latest response ───────────────────────
        response = await self._extract_latest_response(before_count)

        return response

    async def _wait_for_stream_complete(self, timeout: int = 120):
        """
        Wait until Claude finishes generating.
        Strategy: wait for stop button to disappear.
        Falls back to polling response text for stability.
        """
        page = self._page
        deadline = time.time() + timeout

        # First wait for stop button to appear (streaming started)
        try:
            await page.wait_for_selector(
                self._selectors["streaming_indicator"],
                timeout=10000
            )
            log.debug("Streaming started...")
        except Exception:
            log.debug("Streaming indicator not detected — may have completed quickly")

        # Now wait for stop button to disappear (streaming done)
        while time.time() < deadline:
            try:
                stop_btn = page.locator(self._selectors["streaming_indicator"])
                count = await stop_btn.count()
                if count == 0:
                    log.debug("Streaming complete")
                    break
            except Exception:
                break
            await asyncio.sleep(0.5)

        # Extra buffer to ensure final tokens are rendered
        await asyncio.sleep(1.0)

    async def _extract_latest_response(self, before_count: int) -> str:
        """
        Get the text of the most recently added assistant response block.
        Uses before_count to identify the new response vs existing ones.
        """
        page = self._page
        selector = self._selectors["response_block"]

        try:
            # Wait for at least one new response block
            await page.wait_for_selector(selector, timeout=30000)

            # Get all response blocks
            blocks = page.locator(selector)
            total = await blocks.count()

            if total == 0:
                log.warning("No response blocks found")
                return "[No response received]"

            # Get the last block (newest response)
            last_block = blocks.nth(total - 1)
            text = await last_block.inner_text()
            text = text.strip()

            if not text:
                log.warning("Response block found but empty")
                return "[Empty response]"

            return text

        except Exception as e:
            log.error(f"Failed to extract response: {e}")
            return f"[Error extracting response: {str(e)}]"
