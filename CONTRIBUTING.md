# Contributing to The Lighthouse

First — thank you. The Lighthouse exists to give people programmable access to the AI subscriptions they already pay for. Every contribution that extends that capability, improves reliability, or adds a new AI target serves that goal directly.

---

## Before You Start

Read the CLA. By submitting a pull request you agree to its terms. No separate signature required — the PR itself is your agreement.

Read the README. Understand what the project does and why before changing how it works.

---

## What We Need Most

### New AI Bridge Targets

Every major AI with a web interface is a potential target. The pattern is documented and straightforward:

1. Copy `gemini_bridge.py`
2. Rename it to `yourainame_bridge.py`
3. Change the URL constant, default selectors, and log name
4. Add a new entry to `selectors.json`
5. Register it in `bridge.py`
6. Test it with a free account
7. Submit a PR

Priority targets currently wanted by the community:
- ChatGPT (chatgpt.com)
- Perplexity (perplexity.ai)
- DeepSeek (chat.deepseek.com)
- Copilot (copilot.microsoft.com)
- Grok (x.ai/grok)
- Le Chat (chat.mistral.ai)
- HuggingChat (huggingface.co/chat)

### Selector Maintenance

Claude.ai and Gemini update their UI periodically. When they do, selectors break. If you notice a broken selector and find the fix, a PR updating `selectors.json` is one of the most valuable contributions you can make.

### Documentation

Clear documentation lowers the barrier for everyone. Improvements to setup guides, troubleshooting sections, and architecture explanations are always welcome.

### Bug Reports

A good bug report includes:
- What you were trying to do
- What happened instead
- The exact error message or behavior
- Your OS, Python version, and Playwright version
- Which AI target was involved

---

## Code Standards

**Keep it simple.** The architecture is intentionally minimal. A new bridge file should be readable by someone who has never seen the codebase before.

**Follow the pattern.** New bridges should match the structure of existing ones. Same method names, same error handling patterns, same logging conventions.

**One bridge per file.** Don't combine multiple AI targets in a single file.

**Selectors in selectors.json.** Hard-coded selectors in bridge files are not acceptable. All selectors belong in `selectors.json` so they can be updated without code changes.

**No credentials in code.** Browser profiles handle authentication. No API keys, no hardcoded passwords, no environment variable workarounds that store credentials in plain text.

---

## Pull Request Process

1. Fork the repository
2. Create a branch named for your change: `add-chatgpt-bridge`, `fix-gemini-selectors`, `improve-readme`
3. Make your changes
4. Test against a real account (free tier is fine)
5. Submit the PR with a clear description of what you changed and why
6. Confirm your agreement to the CLA in the PR description

PRs that add new bridge targets should include:
- The bridge Python file
- Updated `selectors.json`
- Updated `bridge.py` registration
- A note on which account tier was used for testing
- The date selectors were verified (they drift over time)

---

## What We Won't Accept

- API-based bridges. The point of this project is that no API key is required. A bridge that calls an API instead of controlling a browser session is architecturally contrary to the project's purpose.
- Bridges that require paid accounts to test. If a bridge can only be verified against a paid tier, note this clearly in the PR.
- Changes that add external dependencies without strong justification. The dependency list should stay minimal.
- Anything that stores credentials outside of Playwright's persistent browser profiles.

---

## A Note on the Philosophy

The Lighthouse is a Fluid Fortune project built under the Clark Beddows Protocol. The protocol holds that software should serve the person running it, not the platform providing it. Contributions that add lock-in, external dependencies, or cloud requirements run counter to the project's purpose regardless of how useful they might otherwise be.

If you're unsure whether a contribution fits, open an issue and ask before investing time in a PR.

---

*Fluid Fortune — Local Intelligence*  
*The Clark Beddows Protocol. The cloud is a resource, not a dependency.*
