#!/usr/bin/env python3
"""Sync NVIDIA Agent Skills into .agents/skills (CPU-only; no NVIDIA runtime required)."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.request import Request, urlopen
import json, sys, time

API = "https://api.github.com/repos/NVIDIA/skills/git/trees/main?recursive=1"
RAW = "https://raw.githubusercontent.com/NVIDIA/skills/main/"
ROOT = Path(".agents/skills")
HEADERS = {"User-Agent": "nvidia-agent-skills-sync", "Accept": "application/vnd.github+json"}

def get(url):
    req = Request(url, headers=HEADERS)
    with urlopen(req, timeout=45) as response:
        return response.read()

def main():
    tree = json.loads(get(API))
    files = [x["path"] for x in tree["tree"]
             if x["type"] == "blob" and x["path"].startswith("skills/")
             and x["path"].endswith("/SKILL.md")]
    if not files:
        raise SystemExit("No NVIDIA skills found; refusing to replace local skills.")
    failures = []
    ROOT.mkdir(parents=True, exist_ok=True)
    def fetch(path):
        return path, get(RAW + path)
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(fetch, p) for p in files]
        for future in as_completed(futures):
            try:
                path, content = future.result()
                skill_id = path.split("/")[1]
                dest = ROOT / skill_id / "SKILL.md"
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(content)
            except Exception as exc:
                failures.append(str(exc))
    if failures:
        raise SystemExit(f"Sync incomplete: {len(failures)} errors; first: {failures[0]}")
    license_text = get(RAW + "README.md").decode("utf-8")
    (ROOT / "UPSTREAM.md").write_text(
        "# NVIDIA Agent Skills mirror\n\n"
        "Source: https://github.com/NVIDIA/skills\n"
        f"Skills synced: {len(files)}\n"
        "Upstream license notice from NVIDIA README: SPDX-License-Identifier: Apache-2.0 AND CC-BY-4.0. "
        "See upstream repository for full license terms and notices.\n",
        encoding="utf-8")
    print(f"Synced {len(files)} NVIDIA skills to {ROOT}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
