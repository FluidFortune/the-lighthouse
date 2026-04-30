# The Lighthouse v2.0

**Your Signal. Your Shore.**

## What This Is

The Lighthouse uses your existing AI subscriptions (Claude.ai, Gemini, ChatGPT, etc.) instead of paying for API tokens. It opens real browser windows logged into your accounts and types your queries at human speed. No headless tricks. No detection. Just six browsers and a Python helper.

## Architecture

```
You run: python bridge.py
   ↓
Six visible Chromium browsers open
   ↓
Log into each one with your subscription
   (sessions are saved — only needed once)
   ↓
HTTP requests come in on port 8000
   ↓
Bridge types your query into the visible browser
   ↓
Browser displays the AI response naturally
   ↓
Bridge reads what's on screen
   ↓
Returns it via HTTP
```

That's it. No servers. No daemons. No headless mode. The browsers stay open as long as you want them to. You can watch them work.

## Setup

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## Run

```bash
python bridge.py
```

Six browsers will open. Log into each one. Sessions save automatically.

## Use

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello", "target": "claude"}'
```

Available targets: `claude`, `gemini`, `chatgpt`, `deepseek`, `perplexity`, `copilot`

## License

AGPL-3.0-or-later
