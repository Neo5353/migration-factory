from __future__ import annotations

import json
import os
from typing import Dict, List

try:
    from .scanner import IGNORE_DIRS
except ImportError:  # pragma: no cover - script execution fallback
    from scanner import IGNORE_DIRS


def load_profile(base_dir: str, profile_name: str) -> Dict:
    path = os.path.join(base_dir, 'profiles', f'{profile_name}.json')
    with open(path, 'r', encoding='utf-8') as fh:
        return json.load(fh)


def apply_rewrites(repo_path: str, profile: Dict, candidate: Dict | None = None) -> Dict:
    candidate = candidate or {}
    target_model = candidate.get('model') or profile['defaults']['candidate_model']
    target_base_url = candidate.get('base_url') or profile['defaults']['candidate_base_url']
    env_map = profile.get('env_map', {})

    changed_files: List[Dict] = []
    blocked_files: List[Dict] = []

    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for file_name in files:
            path = os.path.join(root, file_name)
            rel = os.path.relpath(path, repo_path)
            try:
                with open(path, 'r', encoding='utf-8') as fh:
                    original = fh.read()
            except UnicodeDecodeError:
                continue

            updated = original
            replacements = []

            for model_name in profile.get('model_replacements', []):
                if model_name in updated:
                    updated = updated.replace(model_name, target_model)
                    replacements.append({'type': 'model', 'from': model_name, 'to': target_model})

            for marker in profile.get('base_url_markers', []):
                if marker in updated:
                    updated = updated.replace(marker, target_base_url)
                    replacements.append({'type': 'base_url', 'from': marker, 'to': target_base_url})

            for old_env, new_env in env_map.items():
                if old_env in updated:
                    updated = updated.replace(old_env, new_env)
                    replacements.append({'type': 'env', 'from': old_env, 'to': new_env})

            if updated != original:
                with open(path, 'w', encoding='utf-8') as fh:
                    fh.write(updated)
                changed_files.append({
                    'path': rel,
                    'replacement_count': len(replacements),
                    'replacements': replacements,
                    'preview': build_preview(original, updated),
                })
            elif any(x in rel.lower() for x in ['package-lock', 'pnpm-lock', 'poetry.lock']):
                blocked_files.append({'path': rel, 'reason': 'Lockfile left unchanged intentionally.'})

    return {
        'changed_files': changed_files,
        'blocked_files': blocked_files,
        'total_changed_files': len(changed_files),
    }


def build_preview(before: str, after: str, limit: int = 10) -> List[str]:
    before_lines = before.splitlines()
    after_lines = after.splitlines()
    preview = []
    for idx, (left, right) in enumerate(zip(before_lines, after_lines), start=1):
        if left != right:
            preview.append(f'{idx}: - {left}')
            preview.append(f'{idx}: + {right}')
        if len(preview) >= limit:
            break
    if not preview and len(before_lines) != len(after_lines):
        preview.append('Line count changed.')
    return preview[:limit]
