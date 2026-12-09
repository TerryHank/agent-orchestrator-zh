#!/usr/bin/env python3
"""Install Chinese assets and source without restarting any running job."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "agent-orchestrator"
SOURCES = {
    "github": "https://github.com/TerryHank/agent-orchestrator-zh.git",
    "gitee": "https://gitee.com/TerryHank/agent-orchestrator-zh.git",
}
SECTION = "marketplaces.agent-orchestrator"
FILES = ["web/index.html", "web/app.js", "web/styles.css",
         "skills/orchestrate-cli-agents/SKILL.md"]


def configure(text: str, source: str) -> str:
    newline = "\r\n" if "\r\n" in text else "\n"
    block = f'[{SECTION}]\nsource_type = "git"\nsource = {json.dumps(source)}\n\n'
    block = block.replace("\n", newline)
    pattern = rf"(?ms)^\[{re.escape(SECTION)}\][^\r\n]*\r?\n.*?(?=^\[|\Z)"
    updated, count = re.subn(pattern, lambda _: block, text)
    if not count:
        updated = text.rstrip() + newline * 2 + block
    tomllib.loads(updated)
    return updated


def installed_plugins(home: Path) -> list[Path]:
    result = list((home / "plugins/cache/agent-orchestrator/agent-orchestrator").glob("*"))
    result.append(home / ".tmp/marketplaces/agent-orchestrator/plugins/agent-orchestrator")
    return [path for path in result if (path / "web/index.html").is_file()]


def replace_file(path: Path, data: bytes) -> None:
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        stream.write(data)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def apply(home: Path, source: str, check: bool = False, update_runtime: bool = False) -> dict:
    if 'lang="zh-CN"' not in (PLUGIN / "web/index.html").read_text(encoding="utf-8"):
        raise ValueError("当前源码不是中文版")
    config = home / "config.toml"
    original = config.read_bytes() if config.exists() else b""
    text = original.decode("utf-8-sig")
    current = tomllib.loads(text).get("marketplaces", {}).get("agent-orchestrator", {})
    source_ok = current.get("source") == source and current.get("source_type") == "git"
    targets = installed_plugins(home)
    files = FILES + (["scripts/cli_agent_job.py"] if update_runtime else [])
    changes = [] if source_ok else [(config, configure(text, source).encode("utf-8"))]
    for target in targets:
        for name in files:
            dest = target / name
            data = (PLUGIN / name).read_bytes()
            before = dest.read_bytes() if dest.exists() else None
            if before is None or before.replace(b"\r\n", b"\n") != data.replace(b"\r\n", b"\n"):
                changes.append((dest, data))
    if check:
        return {"ok": not changes, "source": source, "installed_copies": len(targets),
                "pending_files": len(changes)}
    backup = home / "localization-backups" / dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    for path, data in changes:
        if path.exists():
            saved = backup / path.relative_to(home)
            saved.parent.mkdir(parents=True, exist_ok=True)
            saved.write_bytes(path.read_bytes())
        path.parent.mkdir(parents=True, exist_ok=True)
        replace_file(path, data)
    return {"ok": True, "source": source, "installed_copies": len(targets),
            "changed_files": len(changes), "backup": str(backup) if changes else None,
            "web_sha256": hashlib.sha256((PLUGIN / "web/index.html").read_bytes()).hexdigest(),
            "restarted_processes": 0}


def main() -> int:
    parser = argparse.ArgumentParser(description="固化中文安装来源；只刷新界面和 Skill，不重启任务")
    parser.add_argument("--codex-home", type=Path,
                        default=Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")))
    parser.add_argument("--source", choices=SOURCES, default="github")
    parser.add_argument("--check", action="store_true", help="只核对安装来源和界面文件")
    parser.add_argument("--update-runtime", action="store_true", help="同时更新运行器文件供新命令使用，已加载的服务和任务继续运行")
    args = parser.parse_args()
    result = apply(args.codex_home.expanduser().resolve(), SOURCES[args.source], args.check, args.update_runtime)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
