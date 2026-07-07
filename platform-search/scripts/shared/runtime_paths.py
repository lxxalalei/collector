"""共享 runtime 路径解析。

skill 目录只保存可分发文件；Node 依赖、Playwright 浏览器等较大的运行时
文件放到用户 runtime 目录。调用方可用参数或环境变量覆盖默认位置。
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import MutableMapping


RUNTIME_ENV = "COLLECTOR_SKILLS_RUNTIME_DIR"
PLAYWRIGHT_ENV = "PLAYWRIGHT_BROWSERS_PATH"


@dataclass(frozen=True)
class RuntimePaths:
    runtime_dir: Path
    python_venv_dir: Path
    node_dir: Path
    node_modules_dir: Path
    playwright_browsers_dir: Path

    def as_dict(self) -> dict[str, str]:
        return {
            "runtime_dir": str(self.runtime_dir),
            "python_venv_dir": str(self.python_venv_dir),
            "node_dir": str(self.node_dir),
            "node_modules_dir": str(self.node_modules_dir),
            "playwright_browsers_dir": str(self.playwright_browsers_dir),
        }


def default_runtime_dir(env: MutableMapping[str, str] | None = None) -> Path:
    values = os.environ if env is None else env
    if os.name == "nt":
        base = values.get("LOCALAPPDATA")
        if base:
            return Path(base) / "collector-skills"
        return Path.home() / "AppData" / "Local" / "collector-skills"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Caches" / "collector-skills"
    base = values.get("XDG_CACHE_HOME")
    if base:
        return Path(base) / "collector-skills"
    return Path.home() / ".cache" / "collector-skills"


def resolve_runtime_paths(
    runtime_dir: str | Path | None = None,
    env: MutableMapping[str, str] | None = None,
) -> RuntimePaths:
    values = os.environ if env is None else env
    raw = str(runtime_dir).strip() if runtime_dir is not None else values.get(RUNTIME_ENV, "").strip()
    root = Path(raw).expanduser() if raw else default_runtime_dir(values)
    root = root.resolve()
    return RuntimePaths(
        runtime_dir=root,
        python_venv_dir=root / "python" / ".venv",
        node_dir=root / "node",
        node_modules_dir=root / "node" / "node_modules",
        playwright_browsers_dir=root / "playwright-browsers",
    )


def ensure_runtime_dirs(paths: RuntimePaths) -> None:
    paths.runtime_dir.mkdir(parents=True, exist_ok=True)
    paths.node_dir.mkdir(parents=True, exist_ok=True)
    paths.playwright_browsers_dir.mkdir(parents=True, exist_ok=True)
    paths.python_venv_dir.parent.mkdir(parents=True, exist_ok=True)


def prepend_path_value(existing: str, value: str) -> str:
    if not existing:
        return value
    parts = [part for part in existing.split(os.pathsep) if part]
    if value in parts:
        parts.remove(value)
    return os.pathsep.join([value, *parts])


def configure_runtime_environment(
    runtime_dir: str | Path | None = None,
    env: MutableMapping[str, str] | None = None,
) -> MutableMapping[str, str]:
    target = os.environ if env is None else env
    paths = resolve_runtime_paths(runtime_dir, target)
    target[RUNTIME_ENV] = str(paths.runtime_dir)
    target["NODE_PATH"] = prepend_path_value(target.get("NODE_PATH", ""), str(paths.node_modules_dir))
    if not target.get(PLAYWRIGHT_ENV):
        target[PLAYWRIGHT_ENV] = str(paths.playwright_browsers_dir)
    return target
