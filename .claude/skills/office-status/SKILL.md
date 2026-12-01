---
name: office-status
description: Report on DN AI Office — which videos were made, published, failed, their stats, pending approvals and comment replies. Use when the owner asks how the office/agents/channel is doing.
---

# Office status report

1. Read `data/state.json` (if the server runs, `GET http://localhost:8765/api/state` is fresher).
2. Summarise in Kazakh, briefly:
   - videos by status (review / published / failed), with titles;
   - views and likes from `stats` of published videos, best and worst;
   - videos waiting for approval and comment replies not yet sent;
   - the last errors in `log` (level `error`) and a likely cause (missing key in `.env`, quota, network).
3. End with one concrete suggestion (e.g. a topic that worked, a key to add).
