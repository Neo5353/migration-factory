const state = { runs: [], selected: null };

async function fetchJSON(url, options) {
  const res = await fetch(url, options);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed: ${res.status}`);
  }
  return res.json();
}

function el(id) { return document.getElementById(id); }

function candidateBlock(form) {
  const base = form.candidate_base_url.value.trim();
  const model = form.candidate_model.value.trim();
  return base || model ? { base_url: base, model } : undefined;
}

function baselineBlock(form) {
  const base = form.baseline_base_url.value.trim();
  const model = form.baseline_model.value.trim();
  return base || model ? { base_url: base, model } : undefined;
}

function renderStats() {
  el('stat-runs').textContent = state.runs.length;
  el('stat-ready').textContent = state.runs.filter(r => r.status === 'ready').length;
  el('stat-review').textContent = state.runs.filter(r => r.status === 'needs_review').length;
}

function renderRunList() {
  const list = el('run-list');
  list.innerHTML = '';
  if (!state.runs.length) {
    list.innerHTML = '<div class="run-card"><strong>No runs yet.</strong><div class="meta">Submit the fixture repo or one of your own repos.</div></div>';
    return;
  }
  for (const run of state.runs) {
    const card = document.createElement('button');
    card.className = 'run-card' + (state.selected && state.selected.run_id === run.run_id ? ' active' : '');
    card.innerHTML = `
      <strong>${escapeHtml(run.source_repo)}</strong>
      <div class="meta">${escapeHtml(run.created_at)} · ${escapeHtml(run.migration_branch)}</div>
      <div class="meta">rewritten ${run.summary.rewritten_files} files · truth set ${run.summary.truthset_cases}</div>
      <span class="badge ${run.status}">${escapeHtml(run.status)}</span>
    `;
    card.addEventListener('click', () => loadRun(run.run_id));
    list.appendChild(card);
  }
}

function renderRunDetails(run) {
  el('detail-title').textContent = `${run.run_id} · ${run.status}`;
  const rewriteCards = run.rewrite_result.changed_files.map(file => `
    <div class="card">
      <h3>${escapeHtml(file.path)}</h3>
      <pre>${escapeHtml((file.preview || []).join('\n'))}</pre>
    </div>
  `).join('') || '<div class="card"><h3>No rewritten files</h3></div>';

  const truthCards = (run.truthset.cases || []).slice(0, 8).map(item => `
    <div class="card">
      <h3>${escapeHtml(item.source)}</h3>
      <pre>${escapeHtml(JSON.stringify(item, null, 2))}</pre>
    </div>
  `).join('') || '<div class="card"><h3>No truth-set cases</h3></div>';

  const evalCards = (run.evals.case_results || []).slice(0, 8).map(item => `
    <div class="card">
      <h3>${escapeHtml(item.case_id)}</h3>
      <pre>${escapeHtml(JSON.stringify(item, null, 2))}</pre>
    </div>
  `).join('') || `<div class="card"><h3>Eval status</h3><pre>${escapeHtml(JSON.stringify(run.evals.summary || run.evals, null, 2))}</pre></div>`;

  el('run-details').classList.remove('empty');
  el('run-details').innerHTML = `
    <div class="kv">
      <div class="card"><h3>Status</h3><pre>${escapeHtml(run.status)}</pre></div>
      <div class="card"><h3>Repo</h3><pre>${escapeHtml(run.source_repo)}</pre></div>
      <div class="card"><h3>Work repo</h3><pre>${escapeHtml(run.work_repo_path)}</pre></div>
      <div class="card"><h3>Branch</h3><pre>${escapeHtml(run.migration_branch)}</pre></div>
    </div>
    <div class="cols">
      <div>
        <h3>Summary</h3>
        <div class="card"><pre>${escapeHtml(JSON.stringify(run.summary, null, 2))}</pre></div>
      </div>
      <div>
        <h3>Manifest before</h3>
        <div class="card"><pre>${escapeHtml(JSON.stringify(run.manifest_before, null, 2))}</pre></div>
      </div>
    </div>
    <h3>Rewrite previews</h3>
    <div class="cols">${rewriteCards}</div>
    <h3>Truth-set samples</h3>
    <div class="cols">${truthCards}</div>
    <h3>Eval samples</h3>
    <div class="cols">${evalCards}</div>
  `;
}

async function loadRuns() {
  state.runs = await fetchJSON('/api/runs');
  renderStats();
  renderRunList();
}

async function loadRun(runId) {
  state.selected = await fetchJSON(`/api/runs/${runId}`);
  renderRunList();
  renderRunDetails(state.selected);
}

function escapeHtml(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;');
}

async function onSubmit(event) {
  event.preventDefault();
  const form = event.target;
  const payload = {
    repo: form.repo.value.trim(),
    source_branch: form.source_branch.value.trim() || 'main',
    migration_branch: form.migration_branch.value.trim() || 'migration/gemma4-auto',
    profile: 'openai_to_gemma',
  };
  const candidate = candidateBlock(form);
  const baseline = baselineBlock(form);
  if (candidate) payload.candidate = candidate;
  if (baseline) payload.baseline = baseline;
  el('form-status').textContent = 'Running migration…';
  try {
    const run = await fetchJSON('/api/runs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    el('form-status').textContent = `Created ${run.run_id} (${run.status}).`;
    await loadRuns();
    await loadRun(run.run_id);
  } catch (err) {
    el('form-status').textContent = `Error: ${err.message}`;
  }
}

document.getElementById('run-form').addEventListener('submit', onSubmit);
loadRuns().catch(err => { el('form-status').textContent = `Startup error: ${err.message}`; });
