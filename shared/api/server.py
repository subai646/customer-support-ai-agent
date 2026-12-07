"""
server.py — Wayhop AI Agent  FastAPI backend

Endpoints:
  POST /chat  { session_id, message } -> { reply, debug_info, session_id }
  GET  /      Serve the landing page (shared/ui/static/index.html)
  GET  /static/... Serve static assets

Run from the repository root:
  uvicorn shared.api.server:app --reload --port 8000
"""

import asyncio

from dotenv import load_dotenv
from shared.config import ROOT_DIR, SHARED_DIR
load_dotenv(ROOT_DIR / ".env")

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from shared.graph.graph import build_graph

# ---------------------------------------------------------------------------
# Graph — loaded once at startup (expensive: loads ChromaDB + embeddings)
# ---------------------------------------------------------------------------

_graph = build_graph()
_static = SHARED_DIR / "ui" / "static"

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(title="Wayhop AI Agent", docs_url="/api/docs")


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    reply: str
    debug_info: dict
    session_id: str


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """Send a user message; returns the AI reply and debug metadata."""
    config = {"configurable": {"thread_id": req.session_id}}
    # Run the synchronous LangGraph invoke in a thread pool
    result = await asyncio.to_thread(
        _graph.invoke,
        {"messages": [HumanMessage(content=req.message)]},
        config,
    )
    return ChatResponse(
        reply=result["messages"][-1].content,
        debug_info=result.get("debug_info") or {},
        session_id=req.session_id,
    )


# Static files served at /static/*
app.mount("/static", StaticFiles(directory=str(_static)), name="static")


@app.get("/")
async def index():
    return FileResponse(str(_static / "index.html"))
