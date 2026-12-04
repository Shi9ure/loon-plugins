#!/usr/bin/env python3
"""Sync upstream fmz200/wool_scripts blockAds.plugin and strip all Bilibili / Bilibili Manga rules."""

from __future__ import annotations

import re
import sys
import urllib.request
from pathlib import Path

UPSTREAM_URL = (
    "https://raw.githubusercontent.com/fmz200/wool_scripts/main/Loon/plugin/blockAds.plugin"
)
REPO_URL = "https://github.com/Shi9ure/loon-plugins"
RAW_URL = "https://raw.githubusercontent.com/Shi9ure/loon-plugins/main/blockAds_no_bilibili.plugin"

BILI_HEADING_RE = re.compile(r"^\s*#\s*>\s*.*(哔哩哔哩|bilibili|b站)", re.IGNORECASE)
ANY_HEADING_RE = re.compile(r"^\s*#\s*>\s*\S")
BILI_DOMAIN_RE = re.compile(
    r"(?:^|[^a-z0-9])("
    r"bilibili\.com|biliapi\.com|biliapi\.net|biligame\.com|"
    r"hdslb\.com|bilivideo\.com|bilivideo\.cn|b23\.tv|"
    r"bilibiliManga\.js|webpage\.bilibili\.js|bilimanhua"
    r")(?:[^a-z0-9]|$)",
    re.IGNORECASE,
)
BILI_HOST_RE = re.compile(
    r"(bilibili\.com|biliapi\.com|biliapi\.net|biligame\.com|hdslb\.com|bilivideo\.|b23\.tv)",
    re.IGNORECASE,
)


def fetch_upstream() -> str:
    req = urllib.request.Request(UPSTREAM_URL, headers={"User-Agent": "Shi9ure-loon-plugins-sync"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def filter_plugin(raw: str) -> tuple[str, dict[str, int]]:
    lines = raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    section = "HEADER"
    skip_block = False
    stats = {
        "blocks_removed": 0,
        "lines_removed_in_blocks": 0,
        "stray_lines_removed": 0,
        "args_removed": 0,
        "mitm_hosts_removed": 0,
    }

    for line in lines:
        stripped = line.strip()

        # Section transition always terminates an active skipped app block
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped
            skip_block = False
            out.append(line)
            continue

        if section == "HEADER":
            if stripped.startswith("#!name="):
                out.append("#!name=广告拦截&净化合集（排除B站）")
            elif stripped.startswith("#!desc="):
                out.append(
                    stripped
                    + "（自动同步上游 fmz200/wool_scripts，已自动剔除哔哩哔哩及哔哩哔哩漫画规则）"
                )
            elif stripped.startswith("#!homepage="):
                out.append(f"#!homepage={REPO_URL}")
            elif stripped.startswith("#!raw-url="):
                out.append(f"#!raw-url={RAW_URL}")
            else:
                out.append(line)
            continue

        if section == "[Argument]":
            if re.search(r"bilimanhua|bilibili|哔哩哔哩", line, re.IGNORECASE):
                stats["args_removed"] += 1
                continue
            out.append(line)
            continue

        if section in ("[Rule]", "[Rewrite]", "[Script]"):
            if BILI_HEADING_RE.match(line):
                skip_block = True
                stats["blocks_removed"] += 1
                stats["lines_removed_in_blocks"] += 1
                continue
            if skip_block:
                if ANY_HEADING_RE.match(line):
                    skip_block = False
                    # Fall through to process this new non-Bilibili heading
                else:
                    stats["lines_removed_in_blocks"] += 1
                    continue

            # Defense-in-depth: drop any stray Bilibili domain/script line outside a heading
            if stripped and not stripped.startswith("#") and BILI_DOMAIN_RE.search(line):
                stats["stray_lines_removed"] += 1
                continue

            out.append(line)
            continue

        if section == "[MITM]":
            if stripped.lower().startswith("hostname"):
                key, _, rhs = line.partition("=")
                hosts = [h.strip() for h in rhs.split(",") if h.strip()]
                kept = []
                for h in hosts:
                    if BILI_HOST_RE.search(h):
                        stats["mitm_hosts_removed"] += 1
                    else:
                        kept.append(h)
                out.append(f"{key.strip()} = {', '.join(kept)}")
                continue
            out.append(line)
            continue

        out.append(line)

    result = "\n".join(out)
    if not result.endswith("\n"):
        result += "\n"
    return result, stats


def validate(result: str) -> None:
    lines = result.splitlines()
    assert len(lines) > 5000, f"Output suspiciously short: {len(lines)} lines"
    for sec in ("[Rule]", "[Rewrite]", "[Script]", "[MITM]"):
        assert sec in lines, f"Missing required section {sec}"

    # Ensure zero Bilibili domains survive anywhere outside header comments
    in_header = True
    for idx, l in enumerate(lines, 1):
        s = l.strip()
        if s.startswith("[") and s.endswith("]"):
            in_header = False
            continue
        if in_header:
            continue
        if s.startswith("#"):
            assert not BILI_HEADING_RE.match(l), f"Remaining Bilibili heading at L{idx}: {l}"
            continue
        assert not BILI_DOMAIN_RE.search(l), f"Remaining Bilibili reference at L{idx}: {l[:120]}"
        if s.lower().startswith("hostname"):
            assert not BILI_HOST_RE.search(l), f"Remaining Bilibili MITM host at L{idx}"

    # Regression check: non-Bilibili words containing 'bili' (e.g. liability) must survive
    assert "liabilitygateway" in result, "False-positive stripping detected on liabilitygateway!"


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    out_file = root / "blockAds_no_bilibili.plugin"

    raw = fetch_upstream()
    filtered, stats = filter_plugin(raw)
    validate(filtered)

    old = out_file.read_text(encoding="utf-8") if out_file.exists() else None
    changed = old != filtered
    if changed:
        out_file.write_text(filtered, encoding="utf-8", newline="\n")

    print(
        f"Sync OK | changed={changed} | lines={len(filtered.splitlines())} | "
        f"blocks_removed={stats['blocks_removed']} | "
        f"lines_in_blocks={stats['lines_removed_in_blocks']} | "
        f"stray={stats['stray_lines_removed']} | "
        f"args={stats['args_removed']} | "
        f"mitm_hosts={stats['mitm_hosts_removed']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
