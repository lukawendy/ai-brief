from __future__ import annotations

import base64
import os
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import httpx
from fastapi import FastAPI, Header, HTTPException
from langgraph_sdk import get_client
from pydantic import BaseModel, Field


app = FastAPI(title="AI Brief Webhook", version="0.1.0")


class BriefRequest(BaseModel):
    date: str | None = Field(default=None, description="Override date in YYYY-MM-DD")
    timezone: str = Field(default="Asia/Shanghai")
    mode: str = Field(default="ultra", description="flash / pro / ultra")
    site_url: str | None = Field(default=None)


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required env: {name}")
    return value


def build_prompt(target_date: str, site_url: str | None) -> str:
    site_text = site_url or "https://lukawendy.github.io/ai-brief"
    return f"""
Use the custom skill `ai_news_brief` for this task.

Generate the daily AI brief for date {target_date}.

Requirements:
- Use only the `ai_news_brief` skill workflow.
- Write the main page to `outputs/index.html`.
- Write the archive page to `outputs/archive/{target_date}.html`.
- Write the execution log to `outputs/run_log.txt`.
- The page should be suitable for publication at {site_text}.
- Return a short final summary after all output files are written.
""".strip()


def build_context(mode: str) -> dict[str, Any]:
    normalized = mode if mode in {"flash", "pro", "ultra"} else "ultra"
    return {
        "model_name": os.getenv("DEERFLOW_MODEL_NAME", "MiniMax-M2.7-highspeed"),
        "thinking_enabled": normalized != "flash",
        "is_plan_mode": normalized in {"pro", "ultra"},
        "subagent_enabled": normalized == "ultra",
        "available_skills": ["ai_news_brief"],
    }


async def fetch_artifact(base_url: str, thread_id: str, virtual_path: str) -> bytes:
    url = f"{base_url.rstrip('/')}/api/threads/{thread_id}/artifacts/{virtual_path.lstrip('/')}"
    async with httpx.AsyncClient(timeout=120) as client:
      response = await client.get(url)
      response.raise_for_status()
      return response.content


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/run-daily-brief")
async def run_daily_brief(
    request: BriefRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    expected = require_env("BRIEF_WEBHOOK_TOKEN")
    if authorization != f"Bearer {expected}":
        raise HTTPException(status_code=401, detail="unauthorized")

    base_url = require_env("DEERFLOW_BASE_URL")
    client = get_client(url=f"{base_url.rstrip('/')}/api/langgraph")

    target_date = request.date or datetime.now(ZoneInfo(request.timezone)).strftime("%Y-%m-%d")
    prompt = build_prompt(target_date, request.site_url)
    context = build_context(request.mode)

    thread = await client.threads.create()
    thread_id = thread["thread_id"]

    last_values: dict[str, Any] | None = None
    async for event in client.runs.stream(
        thread_id,
        "lead_agent",
        input={"messages": [{"role": "user", "content": prompt}]},
        config={"configurable": context},
        stream_mode=["values"],
    ):
        if event.event == "values":
            last_values = event.data

    files_to_fetch = [
        ("index.html", "/mnt/user-data/outputs/index.html"),
        (f"archive/{target_date}.html", f"/mnt/user-data/outputs/archive/{target_date}.html"),
        ("run_log.txt", "/mnt/user-data/outputs/run_log.txt"),
    ]

    output_files: list[dict[str, str]] = []
    for repo_path, virtual_path in files_to_fetch:
        try:
            content = await fetch_artifact(base_url, thread_id, virtual_path)
        except httpx.HTTPError as exc:
            if repo_path.startswith("archive/"):
                continue
            raise HTTPException(status_code=502, detail=f"missing artifact {repo_path}: {exc}") from exc
        output_files.append(
            {
                "path": repo_path,
                "content_base64": base64.b64encode(content).decode("ascii"),
            }
        )

    return {
        "ok": True,
        "thread_id": thread_id,
        "date": target_date,
        "files": output_files,
        "last_values": last_values,
    }
