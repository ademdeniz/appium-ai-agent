"""
FastAPI backend for the Appium AI Agent.

Endpoints:
  POST /run-agent          — start an agent session for a failed test
  GET  /stream/{session_id} — SSE stream of agent reasoning events
  GET  /sessions           — list all sessions
  GET  /sessions/{id}      — get a single session with full event log
  POST /sessions/{id}/reset — clear a session
"""

import asyncio
import json
import os
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agent import run_agent
from session_store import store

app = FastAPI(
    title="Appium AI Agent",
    description="Claude-powered mobile test failure analysis via MCP",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # restrict in production
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class RunAgentRequest(BaseModel):
    test_name:     str
    error_message: str
    stack_trace:   Optional[str] = None
    platform:      str = "ios"          # ios | android
    device_config: Optional[str] = None


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.post("/run-agent")
async def run_agent_endpoint(req: RunAgentRequest):
    """
    Start a new agent session.
    Returns the session ID immediately — client should then
    open /stream/{session_id} to receive live events.
    """
    session = store.create(req.test_name, req.platform)

    # Run agent in background — events stream via SSE
    asyncio.create_task(
        _run_agent_background(
            session.id,
            req.test_name,
            req.error_message,
            req.stack_trace,
        )
    )

    return {"session_id": session.id, "status": "started"}


async def _run_agent_background(
    session_id: str,
    test_name: str,
    error_message: str,
    stack_trace: Optional[str],
) -> None:
    async for _ in run_agent(session_id, test_name, error_message, stack_trace):
        pass  # events are stored in the session store; SSE endpoint reads from there


@app.get("/stream/{session_id}")
async def stream_session(session_id: str):
    """
    SSE endpoint — streams agent events to the React dashboard.
    Sends each AgentEvent as a JSON-encoded data line.
    """
    session = store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    async def event_generator():
        sent = 0
        while True:
            events = store.get(session_id).events
            while sent < len(events):
                event = events[sent]
                data = json.dumps({
                    "type":      event.type,
                    "content":   event.content,
                    "tool":      event.tool,
                    "timestamp": event.timestamp,
                })
                yield f"data: {data}\n\n"
                sent += 1

            session = store.get(session_id)
            if session.status in ("completed", "failed"):
                yield f"data: {json.dumps({'type': 'done', 'status': session.status})}\n\n"
                break

            await asyncio.sleep(0.2)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":               "no-cache",
            "X-Accel-Buffering":           "no",
            "Access-Control-Allow-Origin": "*",
        },
    )


@app.get("/sessions")
async def list_sessions():
    """Return all sessions, newest first."""
    sessions = store.all()
    return [
        {
            "id":           s.id,
            "test_name":    s.test_name,
            "platform":     s.platform,
            "status":       s.status,
            "created_at":   s.created_at,
            "completed_at": s.completed_at,
            "event_count":  len(s.events),
        }
        for s in sessions
    ]


@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """Return full session detail including all events."""
    session = store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "id":           session.id,
        "test_name":    session.test_name,
        "platform":     session.platform,
        "status":       session.status,
        "result":       session.result,
        "created_at":   session.created_at,
        "completed_at": session.completed_at,
        "events": [
            {
                "type":      e.type,
                "content":   e.content,
                "tool":      e.tool,
                "timestamp": e.timestamp,
            }
            for e in session.events
        ],
    }


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}
