from __future__ import annotations

import fnmatch
import os
from typing import Dict, List

IGNORE_DIRS = {
    '.git',
    'node_modules',
    '.venv',
    'venv',
    '__pycache__',
    'dist',
    'build',
    '.next',
    '.mypy_cache',
}

PROMPT_MARKERS = ['prompt', 'system', 'assistant', 'messages', 'chat.completions', 'client.chat.completions']
MODEL_MARKERS = ['gpt-3.5-turbo', 'openai', 'OPENAI_API_KEY', 'api.openai.com', 'base_url']
TEST_HINTS = ['assert', 'expected', 'snapshot', 'golden']
FIXTURE_DIR_HINTS = {'fixtures', 'fixture', 'examples', 'snapshots', 'goldens', 'tests'}


def _should_include(name: str, patterns: List[str]) -> bool:
    return any(fnmatch.fnmatch(name, pattern) for pattern in patterns)


def scan_repo(repo_path: str, profile: Dict) -> Dict:
    patterns = profile.get('file_globs', ['*'])
    manifest = {
        'repo_path': repo_path,
        'languages': {},
        'files_scanned': 0,
        'model_references': [],
        'prompt_files': [],
        'test_files': [],
        'fixture_files': [],
        'config_files': [],
        'env_files': [],
        'notes': [],
    }

    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for file_name in files:
            if not _should_include(file_name, patterns):
                continue
            path = os.path.join(root, file_name)
            rel = os.path.relpath(path, repo_path)
            manifest['files_scanned'] += 1
            ext = os.path.splitext(file_name)[1].lower() or '<none>'
            manifest['languages'][ext] = manifest['languages'].get(ext, 0) + 1
            lower_rel = rel.lower()
            if file_name.startswith('.env'):
                manifest['env_files'].append(rel)
            if ext in {'.json', '.yaml', '.yml', '.toml'} or 'config' in lower_rel:
                manifest['config_files'].append(rel)
            try:
                with open(path, 'r', encoding='utf-8') as fh:
                    content = fh.read()
            except UnicodeDecodeError:
                continue
            lower = content.lower()
            if any(marker in lower for marker in MODEL_MARKERS):
                manifest['model_references'].append(rel)
            if any(marker in lower for marker in PROMPT_MARKERS) or 'prompt' in lower_rel:
                manifest['prompt_files'].append(rel)
            if 'test' in lower_rel or any(marker in lower for marker in TEST_HINTS):
                manifest['test_files'].append(rel)
            if any(part in FIXTURE_DIR_HINTS for part in lower_rel.split(os.sep)):
                manifest['fixture_files'].append(rel)

    if not manifest['model_references']:
        manifest['notes'].append('No obvious OpenAI/model references detected with current profile.')
    if not manifest['fixture_files']:
        manifest['notes'].append('No fixture-like files detected; truth-set extraction may be sparse.')
    return manifest
