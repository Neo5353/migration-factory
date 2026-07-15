from __future__ import annotations

import os
import shutil
import subprocess
import time
import uuid
from typing import Dict, Optional

try:
    from .evals import run_evals
    from .rewrites import apply_rewrites, load_profile
    from .scanner import scan_repo
    from .storage import BASE_DIR, REPOS_DIR, save_run, ensure_runtime
    from .truthset import build_truthset
except ImportError:  # pragma: no cover - script execution fallback
    from evals import run_evals
    from rewrites import apply_rewrites, load_profile
    from scanner import scan_repo
    from storage import BASE_DIR, REPOS_DIR, save_run, ensure_runtime
    from truthset import build_truthset


class FactoryError(RuntimeError):
    pass


def create_run(payload: Dict) -> Dict:
    ensure_runtime()
    run_id = time.strftime('%Y%m%d-%H%M%S-') + uuid.uuid4().hex[:8]
    repo = payload.get('repo')
    if not repo:
        raise FactoryError('repo is required')

    source_branch = payload.get('source_branch') or 'main'
    migration_branch = payload.get('migration_branch') or f'migration/gemma4-{run_id[-8:]}'
    profile_name = payload.get('profile') or 'openai_to_gemma'
    candidate = payload.get('candidate')
    baseline = payload.get('baseline')
    work_repo_path = materialize_repo(repo, run_id)
    branch_info = prepare_branch(work_repo_path, source_branch, migration_branch)
    profile = load_profile(BASE_DIR, profile_name)

    manifest_before = scan_repo(work_repo_path, profile)
    rewrite_result = apply_rewrites(work_repo_path, profile, candidate)
    manifest_after = scan_repo(work_repo_path, profile)
    truthset = build_truthset(work_repo_path)
    evals = run_evals(truthset, baseline, candidate)
    status = classify(branch_info, rewrite_result, truthset, evals)

    record = {
        'run_id': run_id,
        'created_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'request': payload,
        'source_repo': repo,
        'source_branch': source_branch,
        'migration_branch': migration_branch,
        'status': status,
        'work_repo_path': work_repo_path,
        'branch_info': branch_info,
        'manifest_before': manifest_before,
        'manifest_after': manifest_after,
        'rewrite_result': rewrite_result,
        'truthset': truthset,
        'evals': evals,
        'summary': summarize(manifest_before, rewrite_result, truthset, evals, status),
    }
    save_run(run_id, record)
    return record


def materialize_repo(repo: str, run_id: str) -> str:
    target = os.path.join(REPOS_DIR, run_id)
    if os.path.exists(target):
        shutil.rmtree(target)
    if os.path.isdir(repo):
        shutil.copytree(repo, target)
        return target
    result = subprocess.run(['git', 'clone', repo, target], capture_output=True, text=True)
    if result.returncode != 0:
        raise FactoryError(f'git clone failed: {result.stderr.strip() or result.stdout.strip()}')
    return target


def prepare_branch(repo_path: str, source_branch: str, migration_branch: str) -> Dict:
    if not os.path.isdir(os.path.join(repo_path, '.git')):
        return {'git': False, 'created_branch': False, 'notes': ['Repo copy is not a git checkout.']}

    commands = [
        ['git', '-C', repo_path, 'checkout', source_branch],
        ['git', '-C', repo_path, 'checkout', '-B', migration_branch],
    ]
    notes = []
    for cmd in commands:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            notes.append((result.stderr or result.stdout).strip())
    return {
        'git': True,
        'created_branch': len(notes) == 0,
        'branch': migration_branch,
        'notes': notes,
    }


def classify(branch_info: Dict, rewrite_result: Dict, truthset: Dict, evals: Dict) -> str:
    if branch_info.get('git') and not branch_info.get('created_branch'):
        return 'blocked'
    if rewrite_result.get('total_changed_files', 0) == 0:
        return 'needs_review'
    if truthset.get('case_count', 0) == 0:
        return 'needs_review'
    if evals.get('status') == 'failed':
        return 'needs_review'
    if evals.get('status') == 'skipped' and evals.get('summary', {}).get('total', 0) > 0 and evals.get('reason') != 'No candidate endpoint configured.':
        return 'needs_review'
    return 'ready'


def summarize(manifest_before: Dict, rewrite_result: Dict, truthset: Dict, evals: Dict, status: str) -> Dict:
    return {
        'status': status,
        'model_references_before': len(manifest_before.get('model_references', [])),
        'rewritten_files': rewrite_result.get('total_changed_files', 0),
        'truthset_cases': truthset.get('case_count', 0),
        'eval_status': evals.get('status'),
        'eval_total': evals.get('summary', {}).get('total', 0),
        'eval_failed': evals.get('summary', {}).get('failed', 0),
    }
