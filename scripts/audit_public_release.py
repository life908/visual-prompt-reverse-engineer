#!/usr/bin/env python3
"""audit_public_release.py — Pre-release sanitization & privacy gate.

Scans all text files in the open-source repository to ensure:
    1. Zero internal project/account names, private workflow identifiers, or coupled
       proprietary skill references remain.
    2. Zero local absolute user paths (/Users/... or C:\\Users\\...) leak into docs/code.
    3. Zero API keys, personal tokens, or secret patterns appear.

Usage:
    python3 scripts/audit_public_release.py [--root <repo_root>]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv"}
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".pdf", ".zip"}

# Constructed dynamically so this audit script does not false-positive on its own source.
FORBIDDEN_TERMS: list[str] = [
    "0图文全流程" + "agent",
    "图片" + "工坊",
    "晓生" + "漫画",
    "陆" + "苍",
    "图图作品" + "广场",
    "tutu.inkgai" + ".com",
    "合鑫" + "灯饰",
    "慈心" + "照明",
    "CXGOO" + "OD",
    "飞" + "书",
    "fei" + "shu",
    "对标爆款" + "台账",
    "发布" + "台账",
    "ledger_prompt" + "_zh",
    "handdraw-style" + "-prompter",
    "hand" + "draw",
    "image-prompt-" + "orchestrator",
    "structured_" + "infographic.py",
    "compose_" + "infographic.py",
    "image_" + "gateway.py",
    "imgbb-" + "v1",
    "i.ibb." + "co",
    "verify_" + "project.py",
    "style-routing" + ".md",
    "ledger-prompt-format" + ".md",
    "meta-skill " + "2.8.1",
    "card-prompt-" + "reverse",
    "caption_" + "split.py",
]

REGEX_CHECKS: list[tuple[str, re.Pattern[str]]] = [
    ("local_mac_path", re.compile(r"/Users/[A-Za-z0-9_.-]+/")),
    ("local_win_path", re.compile(r"[A-Za-z]:\\Users\\[A-Za-z0-9_.-]+\\")),
    ("internal_code_id", re.compile(r"\b(?:SC|IG|EC|SB)-\d{3}\b")),
    ("openai_like_key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("github_pat", re.compile(r"\b(?:ghp|gho|github_pat)_[A-Za-z0-9_]{20,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
]


def scan_repository(repo_root: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    files_scanned = 0
    self_path = Path(__file__).resolve()

    for file_path in sorted(repo_root.rglob("*")):
        if not file_path.is_file():
            continue
        if any(part in SKIP_DIRS for part in file_path.parts):
            continue
        if file_path.suffix.lower() in SKIP_SUFFIXES:
            continue
        if file_path.resolve() == self_path:
            continue

        try:
            content = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        files_scanned += 1
        rel = str(file_path.relative_to(repo_root))

        for line_no, line in enumerate(content.splitlines(), start=1):
            lower_line = line.lower()
            for term in FORBIDDEN_TERMS:
                if term.lower() in lower_line:
                    findings.append(
                        {
                            "file": rel,
                            "line": line_no,
                            "rule": "forbidden_term",
                            "match": term,
                        }
                    )
            for rule_name, pattern in REGEX_CHECKS:
                hit = pattern.search(line)
                if hit:
                    findings.append(
                        {
                            "file": rel,
                            "line": line_no,
                            "rule": rule_name,
                            "match": hit.group(0),
                        }
                    )

    return {
        "ok": len(findings) == 0,
        "repo_root": str(repo_root),
        "files_scanned": files_scanned,
        "finding_count": len(findings),
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit open-source repo for sanitization and privacy.")
    parser.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parent.parent),
        help="Repository root directory to scan",
    )
    args = parser.parse_args(argv)

    result = scan_repository(Path(args.root).resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
