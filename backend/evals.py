from __future__ import annotations

import json
import urllib.request
from typing import Dict, List, Optional


def run_evals(truthset: Dict, baseline: Optional[Dict], candidate: Optional[Dict]) -> Dict:
    cases = truthset.get('cases', [])
    if not cases:
        return {
            'status': 'skipped',
            'reason': 'No truth-set cases available.',
            'case_results': [],
            'summary': {'total': 0, 'passed': 0, 'failed': 0, 'skipped': 0},
        }

    if not candidate:
        return {
            'status': 'skipped',
            'reason': 'No candidate endpoint configured.',
            'case_results': [],
            'summary': {'total': len(cases), 'passed': 0, 'failed': 0, 'skipped': len(cases)},
        }

    case_results: List[Dict] = []
    passed = failed = skipped = 0
    for case in cases:
        result = evaluate_case(case, baseline, candidate)
        case_results.append(result)
        if result['status'] == 'passed':
            passed += 1
        elif result['status'] == 'failed':
            failed += 1
        else:
            skipped += 1

    if failed > 0:
        status = 'failed'
    elif passed > 0:
        status = 'passed'
    else:
        status = 'skipped'
    return {
        'status': status,
        'reason': None,
        'case_results': case_results,
        'summary': {'total': len(cases), 'passed': passed, 'failed': failed, 'skipped': skipped},
    }


def evaluate_case(case: Dict, baseline: Optional[Dict], candidate: Dict) -> Dict:
    expected = case.get('expected')
    prompt = case.get('prompt') or ''

    candidate_text = call_model(candidate, prompt)
    baseline_text = call_model(baseline, prompt) if baseline else None

    if candidate_text is None:
        return {
            'case_id': case['id'],
            'status': 'skipped',
            'reason': 'Candidate call failed or endpoint unavailable.',
            'expected': expected,
            'candidate_text': None,
            'baseline_text': baseline_text,
        }

    if expected:
        candidate_hit = normalized_contains(candidate_text, expected)
        baseline_hit = normalized_contains(baseline_text, expected) if baseline_text else None
        status = 'passed' if candidate_hit else 'failed'
        reason = 'Candidate satisfied expected assertion.' if candidate_hit else 'Expected assertion not found in candidate output.'
        return {
            'case_id': case['id'],
            'status': status,
            'reason': reason,
            'expected': expected,
            'candidate_text': truncate(candidate_text),
            'baseline_text': truncate(baseline_text) if baseline_text else None,
            'baseline_match': baseline_hit,
        }

    return {
        'case_id': case['id'],
        'status': 'skipped',
        'reason': 'No explicit expected assertion for case.',
        'expected': None,
        'candidate_text': truncate(candidate_text),
        'baseline_text': truncate(baseline_text) if baseline_text else None,
    }


def call_model(config: Optional[Dict], prompt: str) -> Optional[str]:
    if not config:
        return None
    base_url = (config.get('base_url') or '').rstrip('/')
    model = config.get('model')
    if not base_url or not model:
        return None
    api_key = config.get('api_key')
    payload = {
        'model': model,
        'messages': [
            {'role': 'system', 'content': 'You are running inside a migration regression harness. Keep replies short and deterministic.'},
            {'role': 'user', 'content': prompt},
        ],
        'temperature': 0,
    }
    req = urllib.request.Request(
        f'{base_url}/chat/completions',
        data=json.dumps(payload).encode('utf-8'),
        headers={
            'Content-Type': 'application/json',
            **({'Authorization': f'Bearer {api_key}'} if api_key else {}),
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            data = json.loads(response.read().decode('utf-8'))
    except Exception:
        return None
    try:
        return data['choices'][0]['message']['content']
    except Exception:
        return None


def normalized_contains(text: Optional[str], expected: str) -> bool:
    if not text:
        return False
    return expected.strip().lower() in text.strip().lower()


def truncate(text: Optional[str], limit: int = 500) -> Optional[str]:
    if text is None:
        return None
    return text if len(text) <= limit else text[:limit] + '…'
