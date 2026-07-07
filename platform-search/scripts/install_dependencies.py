#!/usr/bin/env python3
"""安装 platform-search 的运行依赖。

默认只准备最小依赖；Node 依赖和 Playwright 浏览器安装到共享 runtime，
不写入 skill 目录。
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import venv
from pathlib import Path

from shared.runtime_paths import (
    configure_runtime_environment,
    ensure_runtime_dirs,
    resolve_runtime_paths,
)


ROOT = Path(__file__).resolve().parents[1]
CORE_PYTHON_PACKAGES = [
    "httpx",
    "requests",
    "python-dotenv",
    "lxml",
    "beautifulsoup4",
    "PyYAML",
]
BROWSER_PYTHON_PACKAGES = ["playwright", "playwright-stealth"]
DOUYIN_PYTHON_PACKAGES = ["f2", "gmssl", "httpx", "playwright", "playwright-stealth"]
PROFILE_CHOICES = ("minimal", "wechat", "browser", "douyin", "all")


def run(cmd: list[str], cwd: Path = ROOT, env: dict[str, str] | None = None, dry_run: bool = False) -> None:
    print(f"+ {' '.join(cmd)}")
    if not dry_run:
        subprocess.check_call(cmd, cwd=str(cwd), env=env)


def node_env(runtime_dir: str | Path | None = None) -> dict[str, str]:
    env = dict(os.environ)
    configure_runtime_environment(runtime_dir, env)
    options = env.get("NODE_OPTIONS", "")
    if "--use-system-ca" not in options:
        env["NODE_OPTIONS"] = f"{options} --use-system-ca".strip()
    return env


def python_from_scope(paths, scope: str, dry_run: bool) -> str:
    if scope == "current":
        return sys.executable

    executable = paths.python_venv_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not executable.exists():
        run([sys.executable, "-m", "venv", str(paths.python_venv_dir)], dry_run=dry_run)
    return str(executable)


def selected_python_packages(profiles: set[str]) -> list[str]:
    if "all" in profiles:
        return ["-r", "requirements.txt"]
    packages: list[str] = []
    if "minimal" in profiles:
        packages.extend(CORE_PYTHON_PACKAGES)
    if "browser" in profiles:
        packages.extend(BROWSER_PYTHON_PACKAGES)
    if "douyin" in profiles:
        packages.extend(DOUYIN_PYTHON_PACKAGES)
    # 保留顺序去重。
    return list(dict.fromkeys(packages))


def main() -> int:
    parser = argparse.ArgumentParser(description="安装 platform-search skill 的运行依赖。")
    parser.add_argument(
        "--profile",
        action="append",
        choices=PROFILE_CHOICES,
        help="安装能力包，可重复；默认 minimal。可选: minimal, wechat, browser, douyin, all",
    )
    parser.add_argument("--runtime-dir", help="共享 runtime 目录；未设置时读取 COLLECTOR_SKILLS_RUNTIME_DIR 或用户缓存目录。")
    parser.add_argument(
        "--python-scope",
        choices=("current", "runtime-venv"),
        default="current",
        help="Python 依赖安装位置：current=当前解释器，runtime-venv=共享 runtime 内的虚拟环境。",
    )
    parser.add_argument("--skip-python", action="store_true", help="跳过 Python 依赖安装。")
    parser.add_argument("--skip-node", action="store_true", help="跳过 Node 依赖安装。")
    parser.add_argument("--skip-playwright", action="store_true", help="跳过 Playwright Chromium 安装。")
    parser.add_argument("--dry-run", action="store_true", help="只打印命令，不执行。")
    args = parser.parse_args()

    profiles = set(args.profile or ["minimal"])
    paths = resolve_runtime_paths(args.runtime_dir)
    if not args.dry_run:
        ensure_runtime_dirs(paths)
    print(f"runtime 目录: {paths.runtime_dir}")

    python_packages = selected_python_packages(profiles)
    if python_packages and not args.skip_python:
        python = python_from_scope(paths, args.python_scope, args.dry_run)
        run([python, "-m", "pip", "install", *python_packages], dry_run=args.dry_run)

    needs_node = "wechat" in profiles or "all" in profiles
    if needs_node and not args.skip_node:
        run(
            ["npm", "install", "--prefix", str(paths.node_dir), "cheerio@^1.2.0"],
            env=node_env(args.runtime_dir),
            dry_run=args.dry_run,
        )

    needs_playwright = bool({"browser", "douyin", "all"} & profiles)
    if needs_playwright and not args.skip_playwright:
        python = python_from_scope(paths, args.python_scope, args.dry_run)
        env = dict(os.environ)
        configure_runtime_environment(args.runtime_dir, env)
        run([python, "-m", "playwright", "install", "chromium"], env=env, dry_run=args.dry_run)

    print("platform-search 运行依赖准备完成。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
