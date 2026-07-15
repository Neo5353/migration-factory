# Migration Factory

Migration Factory automates bulk repo migrations from legacy `gpt-3.5-turbo` style integrations to a hosted Gemma endpoint.

Given a repo and source branch, it can:

- create an isolated migration branch
- scan the codebase for model/config usage, prompts, tests, parsers, fixtures, and logs
- apply deterministic rewrite rules
- build a normalized truth set from existing repo evidence
- run an evaluation plan against harvested cases and optional model endpoints
- classify the result as `ready`, `needs_review`, or `blocked`
- expose the run through a local web UI and JSON API

## Current scope

This repository is a working MVP of the migration-factory architecture.

It includes:

- a dependency-light Python backend using only the standard library
- a browser UI for submitting and inspecting migration runs
- deterministic rewrite profiles for common OpenAI-style patterns
- truth-set extraction from tests, fixtures, logs, and prompt-like files
- an eval runner that compares structured expectations and optional OpenAI-compatible model responses
- a fixture legacy repo and tests that prove the end-to-end flow locally

It does **not** pretend to solve every repo pattern automatically. The backend records unsupported cases and promotes them to `needs_review` or `blocked` instead of faking success.

## Documentation

- Repo overview and operator notes: this README
- Full architecture and rollout plan: [`docs/FULL-PLAN.md`](docs/FULL-PLAN.md)

## Project layout

```text
backend/
  app.py                HTTP server + API routes
  factory.py            orchestration logic
  scanner.py            repo discovery and manifest generation
  rewrites.py           deterministic rewrite profiles
  truthset.py           evidence harvesting and truth-set generation
  evals.py              scoring + optional model execution
  storage.py            run persistence
frontend/
  index.html            UI shell
  app.js                interactive dashboard
  styles.css            blueprint-style UI
runtime/
  runs/                 persisted run artifacts
  repos/                cloned or copied working repos
profiles/
  openai_to_gemma.json  default rewrite profile
fixtures/
  legacy-chat-service/  sample repo used for verification
tests/
  test_factory.py       backend verification
```

## API

### `GET /api/health`
Returns a health payload.

### `GET /api/profile`
Returns the active default rewrite profile.

### `GET /api/runs`
Lists all migration runs.

### `POST /api/runs`
Creates a new migration run.

Request body:

```json
{
  "repo": "/absolute/path/or/git/url",
  "source_branch": "main",
  "migration_branch": "migration/gemma4-test",
  "profile": "openai_to_gemma",
  "candidate": {
    "base_url": "http://localhost:11434/v1",
    "model": "gemma-4",
    "api_key": "optional"
  },
  "baseline": {
    "base_url": "https://api.openai.com/v1",
    "model": "gpt-3.5-turbo",
    "api_key": "optional"
  }
}
```

`candidate` and `baseline` are optional. If omitted, the factory still scans, rewrites, and builds the truth set, but model evals are marked as skipped.

### `GET /api/runs/<run_id>`
Returns the full run record, manifest, rewrite log, truth-set summary, eval summary, and file-level diff snippets.

## Local run

```bash
cd /Users/neo/hermes-projects/migration-factory
python3 backend/app.py
```

Then open:

- UI: `http://127.0.0.1:8765`
- Health: `http://127.0.0.1:8765/api/health`

## Tests

```bash
cd /Users/neo/hermes-projects/migration-factory
python3 -m unittest discover -s tests -v
```

## Verification flow used in this repo

The bundled fixture repo simulates an old OpenAI-style integration. The test suite verifies that the factory can:

1. copy the fixture repo into a working area
2. create a migration branch
3. detect model references and prompt/test artifacts
4. rewrite the config to Gemma-targeted values
5. build a truth set from fixtures and tests
6. classify the run and persist artifacts

## Next steps

Natural follow-ons:

- richer language-specific AST codemods
- queue workers and GitHub Actions orchestration
- PR creation and status reporting through `gh`
- Langfuse / Promptfoo / DeepEval adapters
- OpenHands repair lane for `needs_review` repos
