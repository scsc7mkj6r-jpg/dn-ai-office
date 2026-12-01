# DN AI Office

3D office (Three.js) where 9 AI agents make and publish short vertical videos. Owner writes in Kazakh: reply in Kazakh.

- Run: `.venv\Scripts\python server.py` (or `start.bat`) → http://localhost:8765. `--no-browser` skips opening a tab.
- Python stdlib + `aiohttp` + `edge-tts` only; frontend has no build step (Three.js from unpkg via importmap).
- Pipeline lives in `office/agents.py` (`_pipeline`): ceo → manager → scout → analyst → writer → producer → editor → review → publisher. Each step calls `work()` / `office.handoff()` so the 3D office animates it.
- Adding an agent: add it to `AGENTS` in `office/state.py` and a desk position in `LAYOUT` in `web/office.js`.
- LLM: any OpenAI-compatible endpoint from `.env`; with no key, `llm._demo` answers so the pipeline still runs.
- Everything must stay free. Publishing and comment replies need the owner's approval unless `.env` flags say otherwise; keep that default.
- Never commit `.env`, `client_secret.json` or `data/`.
