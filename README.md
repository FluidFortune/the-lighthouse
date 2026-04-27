# The Lighthouse

**A signal in the dark between your device and your AI.**  
No API key. No extra cost. No middleman.

Licensed under AGPL 3.0. See LICENSE file.

---

## What This Is

The Lighthouse is a lightweight Python server that sits between any HTTP client and your existing Claude.ai, Gemini, or other AI browser sessions. It uses Playwright to control a persistent Chromium instance logged into your account — typing your messages, waiting for responses, and returning the text over a simple REST API.

The AI sees a human typing. You see a JSON response. Your device gets intelligence.

---

## Why This Exists

Every other approach to putting AI on a device requires an API key. API keys cost money per token — separate from, and on top of, whatever subscription you already pay for. The AI you get through an API is also frequently a different, lesser model than what your subscription provides. Your Projects, your memory, your conversation history — none of that carries over.

The Lighthouse uses your actual subscription. The full model. Your existing Projects and memory. Everything you've already built up in your account. The bridge is just the hands — it types what your device tells it to type and reads what the AI writes back.

The subscription you already pay for now has a programmable interface.

---

## How It Works

```
Your Device (ESP32, Pi, curl, anything)
        │
        │ HTTP POST {"message": "...", "target": "claude"}
        ▼
The Lighthouse (Python / FastAPI)
        │
        │ Playwright types into Chromium
        ▼
Claude.ai / Gemini (your account, your subscription)
        │
        │ AI responds in browser
        ▼
Playwright reads the response
        │
        │ HTTP 200 {"response": "..."}
        ▼
Your Device displays the answer
```

No API. No tokens. No additional cost.

---

## Supported Targets

| Target | URL | Account Required |
|--------|-----|-----------------|
| Claude | claude.ai | Free or any paid tier |
| Gemini | gemini.google.com | Free or any paid tier |
| More coming | See bridges/ | — |

Any AI with a web interface can be added. Each new bridge is one Python file and a selector entry. Pull requests welcome.

---

## Requirements

- Python 3.10+
- A machine that can run Chromium (Linux, Mac, Windows)
- An account with at least one supported AI provider

---

## Installation

```bash
git clone https://github.com/FluidFortune/the-lighthouse
cd the-lighthouse
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

---

## First Run

```bash
python bridge.py
```

Two Chromium windows will open. Log into Claude.ai and Gemini manually. This happens once — sessions are saved permanently to `browser_profiles/` on your machine.

After login the terminal prints:
```
✓ claude bridge ready
✓ gemini bridge ready
The Lighthouse ready — listening on 0.0.0.0:8000
```

---

## Testing

```bash
# Test Claude
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello, are you there?", "target": "claude"}'

# Test Gemini
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello, are you there?", "target": "gemini"}'

# Health check
curl http://localhost:8000/health

# Full status
curl http://localhost:8000/status
```

---

## API Reference

### POST /chat
```json
Request:  {"message": "...", "target": "claude", "device_id": "my-device"}
Response: {"response": "...", "target": "claude", "timestamp": "...", "duration_ms": 4200}
```

### POST /idea
Capture and structure a quick idea via Claude.
```json
Request:  {"text": "What if we built a thing that does X"}
Response: {"saved": true, "raw": "...", "structured": "..."}
```

### GET /health
Quick health check.

### GET /status
Full status — bridge states, uptime, memory.

### GET /history
Recent conversation history. Optional `?limit=20&target=claude`.

### POST /reload_selectors
Hot-reload `selectors.json` without restarting. Use when Claude.ai or Gemini updates their UI.

---

## Adding New AI Targets

Copy `gemini_bridge.py`. Change the URL, selectors, and log name. Add a new entry to `selectors.json`. Register it in `bridge.py`:

```python
bridges["newai"] = NewAIBridge()
```

Done. The new target is available as `"target": "newai"` in API calls.

---

## When The UI Changes

1. Open `selectors.json`
2. Right-click the broken element in browser DevTools → Copy → Copy selector
3. Update the relevant selector
4. Call `POST /reload_selectors`
5. No restart needed

---

## Memory and Logging

All conversations logged in Phantom-compatible JSONL format:

```
memory/
├── conversations/
│   └── 2026-04-26.jsonl
├── ideas/
│   └── ideas.jsonl
└── profile/
    └── user_profile.json
```

Compatible with The Phantom's memory distillation system. PocketMind conversations become part of your unified AI memory.

---

## Security Notes

- Browser profiles stored locally only — never transmitted
- All conversation logs stay on your machine
- Operates entirely within your local network
- Use Tailscale for secure remote access
- Never commit `browser_profiles/` to git — excluded by .gitignore automatically

---

## The Hardware Client

The Lighthouse is the server component of PocketMind — an ESP32-S3 AI companion device running a branch of Pisces Moon OS.

Device repo: [github.com/FluidFortune/pocketmind](https://github.com/FluidFortune/pocketmind)

Any HTTP-capable device can be a client. The protocol is intentionally simple.

---

## Part of the Fluid Fortune Forge

- **Pisces Moon OS** — General purpose OS for ESP32-S3 hardware
- **The Phantom** — Local AI agent with web intelligence and memory
- **The Lighthouse** — Subscription bridge for any HTTP client ← you are here
- **PocketMind** — ESP32-S3 AI companion device

[fluidfortune.com](https://fluidfortune.com)

---

## Contributing

See `CONTRIBUTING.md` and `CLA.md`. This project is licensed under AGPL 3.0.

Commercial licenses available for organizations requiring different terms.

---

## License

GNU Affero General Public License v3.0 (AGPL-3.0).

Free to use, modify, and distribute under AGPL-3.0 terms. If used as part of a network service, complete source code must be made available to users of that service.

Commercial licenses available. Contact via [fluidfortune.com](https://fluidfortune.com)

---

*The Clark Beddows Protocol. The cloud is a resource, not a dependency.*  
*Fluid Fortune — Local Intelligence*
