#!/usr/bin/env python3
"""调用 NAS webhook 拉取每日简报，并写回当前仓库。"""

from __future__ import annotations

import base64
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"Missing required env: {name}")
    return value


def optional_env(name: str, default: str) -> str:
    value = os.getenv(name)
    return value or default


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    webhook_url = require_env("BRIEF_WEBHOOK_URL")
    webhook_token = require_env("BRIEF_WEBHOOK_TOKEN")
    timezone = optional_env("BRIEF_TIMEZONE", "Asia/Shanghai")
    mode = optional_env("BRIEF_MODE", "ultra")
    site_url = optional_env("BRIEF_SITE_URL", "https://lukawendy.github.io/ai-brief")
    override_date = os.getenv("BRIEF_DATE")

    if override_date:
        brief_date = override_date
    else:
        brief_date = datetime.now(ZoneInfo(timezone)).strftime("%Y-%m-%d")

    payload = {
        "date": brief_date,
        "timezone": timezone,
        "mode": mode,
        "site_url": site_url,
    }

    request = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {webhook_token}",
            "User-Agent": "ai-brief-github-action",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"Webhook HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(f"Webhook connection failed: {exc}") from exc

    if not data.get("ok"):
        raise SystemExit(f"Webhook returned failure: {json.dumps(data, ensure_ascii=False)}")

    files = data.get("files") or []
    if not files:
        raise SystemExit("Webhook returned no files")

    for file_info in files:
        rel_path = file_info["path"]
        content = base64.b64decode(file_info["content_base64"])
        destination = repo_root / rel_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
        print(f"wrote {destination}")

    print(f"thread_id={data.get('thread_id')}")
    print(f"date={data.get('date')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
