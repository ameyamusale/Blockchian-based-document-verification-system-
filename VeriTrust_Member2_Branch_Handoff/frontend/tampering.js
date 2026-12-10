/* AI result panel; never interprets document-provided strings as HTML. */
(function () {
  function render(root, data) {
    const old = root.querySelector('#ai-tampering-panel');
    if (old) old.remove();
    const panel = document.createElement('section');
    panel.id = 'ai-tampering-panel'; panel.className = 'status-box';
    function add(tag, value, parent = panel) {
      const el = document.createElement(tag); el.textContent = String(value); parent.appendChild(el); return el;
    }
    add('h3', 'AI Tampering Analysis');
    const t = data && data.tampering;
    if (!t) { add('p', 'No AI analysis available for this result.'); root.appendChild(panel); return; }
    const completed = t.status === 'prediction_completed';
    const heading = add('h4', completed ? (t.prediction === 'tampered' ? 'Potentially tampered' : t.prediction === 'original_like' ? 'Original-like' : 'Unknown classification') : t.status === 'unsupported' ? 'Unsupported document' : 'Analysis unavailable');
    heading.className = completed && t.prediction === 'tampered' ? 'danger' : 'muted';
    add('p', t.description || 'No analysis description provided.');
    if (completed && typeof t.tampering_score === 'number' && Number.isFinite(t.tampering_score) && t.tampering_score >= 0 && t.tampering_score <= 1) {
      add('p', `Tampering model score: ${(100*t.tampering_score).toFixed(2)}%`);
      const meter = add('meter', ''); meter.min = 0; meter.max = 1; meter.value = t.tampering_score; meter.style.width = '100%'; meter.setAttribute('aria-label', 'Tampering model score');
      add('p', 'Uncalibrated model score; not proof of authenticity or tampering.').className = 'muted';
    }
    if (Array.isArray(t.evidence) && t.evidence.length) {
      add('h4', 'Suspicious regions'); const list = add('ul', '');
      for (const e of t.evidence) add('li', `Page ${e.page}: ${e.description || e.type}${Array.isArray(e.bounding_box) ? ' — box: '+e.bounding_box.map(x=>Number(x).toFixed(1)).join(', ') : ''}`, list);
    }
    const rows = t.explanation && t.explanation.contributions;
    if (Array.isArray(rows) && rows.length) {
      const details = add('details', ''); add('summary', 'Feature-level explanations', details);
      const list = add('ul', '', details);
      for (const r of rows) add('li', `${r.feature}: ${r.value} | log-odds contribution: ${Number(r.log_odds_contribution).toFixed(3)} (${r.direction})`, list);
    }
    if (Array.isArray(t.limitations)) { const d = add('details', ''); add('summary', 'Model limitations', d); const list = add('ul', '', d); for (const l of t.limitations) add('li', l, list); }
    root.appendChild(panel);
  }
  window.renderTamperingPanel = render;
  window.addEventListener('DOMContentLoaded', () => { const root = document.getElementById('result-body'); if (root && typeof readStoredResult === 'function') { const result = readStoredResult(); if (result) render(root, result); } });
})();
