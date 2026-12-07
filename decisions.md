# Wayhop Chat Widget — Decisions Log

## D1 — Backend: FastAPI instead of Streamlit
Streamlit's "rerun entire script on every interaction" model creates awkward
state management for a production-like chat widget and doesn't allow serving a
custom landing page. FastAPI gives a clean REST endpoint, easy per-session
memory via LangGraph's thread_id, and serves the static landing page from the
same process — one command to start.

## D2 — Frontend: single static HTML file, no build tooling
A self-contained `static/index.html` avoids npm/webpack/Vite and keeps the
prototype simple. The chat widget is ~350 lines of vanilla JS/CSS — no
framework needed for this surface area.

## D3 — Session management: session_id used directly as LangGraph thread_id
No server-side mapping dict is needed. The browser generates a UUID on first
load and stores it in sessionStorage; every `/chat` request includes it, and
LangGraph's MemorySaver keys conversation state by that same UUID. For
production, replace with Redis or a database to survive restarts and multiple
workers.

## D4 — Bug fix: next_agent "human_handoff" → "handoff_agent"
The graph node is registered as `"handoff_agent"`, but refund, troubleshoot,
and plan_rec agents were setting `next_agent` to `"human_handoff"`. The router
`_route_or_end()` checked only for `"handoff_agent"`, so all mid-flow
escalation paths silently routed to END, leaving the customer without a handoff
message. Fixed by aligning all three agents to use `"handoff_agent"`.

## D5 — One command to run
The entire app — landing page, chat API, Swagger docs at `/api/docs` — is
served from one FastAPI process:
    uvicorn shared.api.server:app --reload --port 8000   (from the repo root)
Then open http://localhost:8000
