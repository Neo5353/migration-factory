from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
RUNTIME_DIR = os.path.join(BASE_DIR, "runtime")
RUNS_DIR = os.path.join(RUNTIME_DIR, "runs")
REPOS_DIR = os.path.join(RUNTIME_DIR, "repos")


def ensure_runtime() -> None:
    os.makedirs(RUNS_DIR, exist_ok=True)
    os.makedirs(REPOS_DIR, exist_ok=True)


def run_path(run_id: str) -> str:
    ensure_runtime()
    return os.path.join(RUNS_DIR, f"{run_id}.json")


def save_run(run_id: str, payload: Dict) -> str:
    path = run_path(run_id)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, sort_keys=True)
    return path


def load_run(run_id: str) -> Optional[Dict]:
    path = run_path(run_id)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def list_runs() -> List[Dict]:
    ensure_runtime()
    runs = []
    for name in sorted(os.listdir(RUNS_DIR), reverse=True):
        if not name.endswith('.json'):
            continue
        with open(os.path.join(RUNS_DIR, name), 'r', encoding='utf-8') as fh:
            runs.append(json.load(fh))
    return runs
