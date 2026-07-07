#!/usr/bin/env python3
"""执行 platform-search 任务文件的兼容入口。

新用法优先使用 `search_cli.py run-tasks`。这个入口保留旧任务文件的可用性，
实际执行委托给独立搜索核心。
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from search_core import DEFAULT_REGISTRY, load_env_file, load_json, run_tasks  # noqa: E402


def extract_tasks(document: dict[str, Any]) -> list[dict[str, Any]]:
    if isinstance(document.get("tasks"), list):
        tasks = document["tasks"]
    elif isinstance(document.get("data"), dict) and isinstance(document["data"].get("search_tasks"), list):
        tasks = document["data"]["search_tasks"]
    else:
        raise ValueError("input must contain tasks[] or data.search_tasks[]")
    return [task for task in tasks if isinstance(task, dict)]


def compatibility_output(plan: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    data = result.get("data", {})
    summary = data.get("summary", {}) if isinstance(data, dict) else {}
    meta = plan.get("_meta", {}) if isinstance(plan.get("_meta"), dict) else {}
    return {
        "success": result.get("success", False),
        "_meta": {
            "schema_version": "platform-results/v1",
            "session_id": meta.get("session_id", ""),
            "created_at": datetime.now(timezone.utc).astimezone().isoformat(),
        },
        "_summary": {
            "resource_count": int(summary.get("resource_count", 0)),
            "failed_platforms": list(summary.get("failed_platforms", [])),
        },
        "data": {
            "resources": data.get("resources", []) if isinstance(data, dict) else [],
            "errors": data.get("errors", []) if isinstance(data, dict) else [],
            "summary": summary,
        },
        "duration_ms": result.get("duration_ms", 0),
    }


def atomic_write(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(document, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute platform-search tasks from a JSON file")
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--max-concurrency", type=int, default=None)
    args = parser.parse_args()

    env_file = args.env_file if args.env_file.is_absolute() else Path.cwd() / args.env_file
    load_env_file(env_file)
    plan = load_json(args.plan)
    result = asyncio.run(run_tasks(extract_tasks(plan), load_json(args.registry), args.max_concurrency))
    document = compatibility_output(plan, result)
    atomic_write(args.output, document)
    print(json.dumps(document["_summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
