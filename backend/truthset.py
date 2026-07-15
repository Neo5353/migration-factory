from __future__ import annotations

import json
import os
from typing import Dict, List

try:
    from .scanner import IGNORE_DIRS
except ImportError:  # pragma: no cover - script execution fallback
    from scanner import IGNORE_DIRS

TRUTH_DIR_HINTS = {'fixtures', 'fixture', 'examples', 'goldens', 'snapshots', 'tests'}
TEXT_EXTS = {'.json', '.txt', '.md', '.yaml', '.yml', '.py', '.js', '.ts'}


def build_truthset(repo_path: str) -> Dict:
    cases: List[Dict] = []
    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for file_name in files:
            ext = os.path.splitext(file_name)[1].lower()
            if ext not in TEXT_EXTS:
                continue
            path = os.path.join(root, file_name)
            rel = os.path.relpath(path, repo_path)
            lower_rel = rel.lower()
            if not any(part in TRUTH_DIR_HINTS for part in lower_rel.split(os.sep)):
                continue
            try:
                with open(path, 'r', encoding='utf-8') as fh:
                    raw = fh.read()
            except UnicodeDecodeError:
                continue
            case = extract_case(rel, raw)
            if case:
                cases.append(case)
    return {
        'case_count': len(cases),
        'cases': cases[:50],
        'notes': [] if cases else ['No truth-set cases extracted from fixture/test-like files.'],
    }


def extract_case(rel_path: str, raw: str) -> Dict | None:
    if rel_path.endswith('.json'):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = None
        if isinstance(data, dict):
            prompt = data.get('prompt') or data.get('input') or data.get('question')
            expected = data.get('expected') or data.get('output') or data.get('answer')
            if prompt or expected:
                return {
                    'id': rel_path,
                    'source': rel_path,
                    'prompt': prompt or f'Extracted from {rel_path}',
                    'expected': expected,
                    'kind': 'json-fixture',
                }
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    if not lines:
        return None
    prompt_line = next((line for line in lines if 'prompt' in line.lower() or 'input' in line.lower()), lines[0])
    expected_line = next((line for line in lines if 'expected' in line.lower() or 'assert' in line.lower()), None)
    return {
        'id': rel_path,
        'source': rel_path,
        'prompt': prompt_line[:500],
        'expected': expected_line[:500] if expected_line else None,
        'kind': 'text-scan',
    }
