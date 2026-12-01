---
name: new-agent
description: Add a new AI agent (employee) to DN AI Office — give it a desk in the 3D office, a role prompt, and a step in the video pipeline. Use when the owner asks to hire/add an agent, bot or role.
---

# Add an agent to DN AI Office

1. Ask (in Kazakh) only what is missing: the agent's name, what it does, and where in the pipeline it works (before/after which agent, or as a background job).
2. `office/state.py` → add an entry to `AGENTS`: `id: {"name", "role", "emoji", "color"}`.
3. `web/office.js` → add a free desk position to `LAYOUT` (`[x, z, scale]`; floor spans x −20..20, z −13..13; keep ≥6 units from other desks).
4. `office/agents.py` → add a role prompt to `ROLE` and its step:
   - In the pipeline: call `await work("<id>", "<task in Kazakh>")`, do the work (`llm.chat` / `llm.chat_json`), `office.say(...)` the result, `office.handoff(prev, "<id>", label)` in and out, then `idle("<id>")`.
   - As a background job: add it to `background_loop`.
5. If it needs a key, add it to `office/config.py`, `.env.example` and the README key table. It must be free.
6. Restart the server, run one demo video and check that the agent's desk lights up and the log shows its messages.
