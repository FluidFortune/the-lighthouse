# Additional Bridges

This directory will contain bridge files for additional AI targets as they are developed and verified.

## Planned Targets

- chatgpt_bridge.py — ChatGPT (chatgpt.com)
- deepseek_bridge.py — DeepSeek (chat.deepseek.com)
- perplexity_bridge.py — Perplexity (perplexity.ai)
- copilot_bridge.py — Microsoft Copilot (copilot.microsoft.com)
- grok_bridge.py — Grok (x.ai/grok)
- lechat_bridge.py — Le Chat (chat.mistral.ai)
- huggingchat_bridge.py — HuggingChat (huggingface.co/chat)
- ollama_bridge.py — Local Ollama instance (no browser required)

## How To Add A Bridge

See CONTRIBUTING.md for the full guide. The short version:

1. Copy gemini_bridge.py
2. Change URL, selectors, log name
3. Add entry to selectors.json
4. Register in bridge.py
5. Test with a free account
6. Submit a PR

Each bridge is one file. The pattern is intentionally simple.
