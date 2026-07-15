# Migration Factory Full Plan

## Objective

Automate repo-by-repo migrations so the system can take a repo and source branch, create a migration branch, rewrite old GPT-3.5/GPT-style model wiring to Gemma 4, build or refresh a truth set from existing evidence, run baseline-vs-Gemma regression, and output a ready or needs-review PR.

## Assumption

Hosted Gemma 4 already exists and is reachable.

## Core principle

Codemod first, eval second, agent repair last.

## North-star outcome

Given `repo + source branch + migration profile`, the factory should automatically produce a new branch that is either:

- **Ready**: rewrites applied, tests pass, baseline-vs-Gemma evals pass, PR can be merged.
- **Needs review**: rewrite completed but one or more eval or behavioral checks failed, with exact failure evidence attached.

## What this is not

- Not one giant autonomous agent guessing its way through every repo.
- Not literal output matching across all projects.
- Not a one-time migration script with no audit trail.
- Not a serving project; Gemma hosting is already assumed solved.

## System architecture

### 1. Repo intake + manifest builder

- Fetch repo, create migration branch, fingerprint stack, discover model usage, prompts, tests, parsers, config files, and evidence sources.

### 2. Deterministic rewrite engine

- Apply language-aware or structural rewrites to swap model configuration and endpoint wiring while preserving app behavior.

### 3. Truth-set + eval orchestration

- Assemble baseline cases from tests, fixtures, traces, logs, and existing outputs, then run baseline-vs-Gemma regression and score downstream success.

### 4. Agent repair lane

- Only for yellow or red repos: fix prompt brittleness, parser assumptions, schema constraints, or adapter logic, then rerun evals.

### 5. Promotion + PR generation

- Commit results, classify status, open PR, and publish fleet-level metrics and audit records.

## Control rule

One repo, one isolated branch or worktree.

## End-to-end pipeline

1. Intake repo URL, source branch, migration profile, risk class
2. Create migration branch
3. Scan for model calls, prompts, tests, parsers, configs
4. Apply codemods and config swaps
5. Run baseline vs Gemma on truth set
6. Promote to ready PR or needs-review PR

## Component plan

### Repo intake service

- **Responsibility:** fetch repo, create branch/worktree, discover migration surfaces
- **Suggested implementation:** Python service or CLI with git and repo manifest generation
- **Output:** `migration-manifest.json`

### Rewrite engine

- **Responsibility:** swap model config, endpoint wiring, env variables, adapters, default params
- **Suggested implementation:** Comby or AST codemods; OpenRewrite if JVM-heavy
- **Output:** changed files and rewrite log

### Truth-set builder

- **Responsibility:** harvest baseline examples from tests, fixtures, traces, logs, stored outputs
- **Suggested implementation:** Langfuse datasets plus repo-local extractors
- **Output:** normalized eval dataset

### Regression runner

- **Responsibility:** run old baseline and new Gemma candidate against same cases and score results
- **Suggested implementation:** Promptfoo core, DeepEval where custom evaluators are needed
- **Output:** scorecards and failure diffs

### Repair lane

- **Responsibility:** handle prompt brittleness, parser drift, special adapters, schema fixes
- **Suggested implementation:** OpenHands or another coding agent with bounded context
- **Output:** follow-up commits and rerun report

### Promotion service

- **Responsibility:** commit, classify, open PR, attach summaries and artifacts
- **Suggested implementation:** GitHub Actions or self-hosted runner
- **Output:** PR URL and status metadata

## Truth-set strategy

### Preferred evidence order

1. Existing golden tests
2. Existing fixtures and snapshots
3. Production traces
4. Logs with saved input/output pairs
5. Synthetic cases only when nothing better exists

### Per-case fields

- system prompt
- input payload
- retrieved context if any
- tool results if any
- baseline output
- parsed downstream result
- expected assertions

### Guardrail

Do not rely on literal text equality unless the task is rigid extraction, classification, or schema-constrained output. Most migrations should score behavior, parse success, and downstream correctness.

## Evaluation policy by project type

### Classification / routing

- **Checks:** exact label match, confusion drift, latency
- **Rule:** equal or better label accuracy and no SLA regression

### Structured JSON / extraction

- **Checks:** schema validity, required fields, parse success, field-level match
- **Rule:** schema-valid rate and parse success at or above baseline

### Summaries / rewriting

- **Checks:** semantic rubric, content coverage, banned-format violations
- **Rule:** judge score within threshold and no critical assertion failures

### RAG / Q&A

- **Checks:** answer relevance, groundedness, citation or evidence behavior
- **Rule:** no factual regressions on priority cases and acceptable relevance score

### Agent / tool workflows

- **Checks:** tool-call success, argument correctness, final task completion
- **Rule:** task success rate within agreed tolerance and no severe tool misuse

## Repo status model

### Green / Ready

Rewrites applied, project tests pass, eval gates pass, PR opens as merge-ready.

### Yellow / Needs review

Mechanical migration succeeded but quality or behavioral drift remains. PR opens with explicit failure report and suggested fixes.

### Red / Blocked

Rewrite or runtime assumptions failed hard. Factory records blocker class and defers to repair lane or human intervention.

## Implementation phases

### Phase 1 — MVP

- 10 repos, one language family, one rewrite profile, Promptfoo-only gates, manual PR review.

### Phase 2 — Evidence expansion

- Add truth-set extraction from traces, fixtures, and logs; normalize case schema.

### Phase 3 — Repair lane

- Add agent lane for yellow repos and automatic reruns after fixes.

### Phase 4 — Fleet orchestration

- Queue-driven repo processing, dashboard, status tracking, retry and pause controls.

### Phase 5 — Hardening

- Role-based approvals, artifact retention, branch cleanup, weekly summary metrics, rollback support.

## Suggested repo layout

```text
migration-factory/
  services/
    intake/
    rewrites/
    truthset/
    evals/
    repair/
    promotion/
  profiles/
    python-openai-chat/
    node-openai-chat/
    rag-app/
    structured-json/
  schemas/
    migration-manifest.json
    truth-case.json
    eval-report.json
  templates/
    pr-body.md
    failure-summary.md
  runners/
    github-actions/
    local-worker/
  docs/
    rollout-policy.md
    promotion-rules.md
```

## Likely files and artifacts per repo

- `migration-manifest.json` — discovered model usage, tests, prompts, parsers, risk class
- `truthset/*.jsonl` — normalized evaluation cases
- `eval-report.json` — metric summary and failures
- `rewrite-log.md` — deterministic mutations applied
- `pr-summary.md` — human-readable change and risk summary

## Verification approach

- Project tests still pass after rewrite.
- Baseline and Gemma run on the same normalized cases.
- Eval report shows per-project promotion status.
- PR body includes changed files, failure summary, and residual risks.
- Fleet dashboard can answer: how many green, yellow, red, and why.

## Main risks

- Old repos may encode OpenAI assumptions outside explicit model config.
- Some projects may have no usable historical evidence for truth-set seeding.
- Free-text tasks can look different while still being acceptable; scoring design matters.
- Agent lane can introduce noise if used too early instead of after deterministic failure classification.
- Cross-language rewrite quality depends on keeping profile libraries small and well-tested.

## Immediate next steps

1. Choose the first 10 repos in one language/runtime family.
2. Define the normalized truth-case schema and eval report schema.
3. Build one deterministic rewrite profile end to end.
4. Wire baseline-vs-Gemma Promptfoo runs into CI.
5. Add repair lane only after deterministic failure classes are visible.
