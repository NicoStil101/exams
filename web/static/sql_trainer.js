(function () {
  const topicSel = document.getElementById('sql-topic');
  const newBtn = document.getElementById('sql-new-btn');
  const seedEl = document.getElementById('sql-seed');
  const taskTopicEl = document.getElementById('sql-task-topic');
  const promptEl = document.getElementById('sql-prompt');
  const hintEl = document.getElementById('sql-hint');
  const hintBox = hintEl.closest('details');
  const input = document.getElementById('sql-input');
  const runBtn = document.getElementById('sql-run-btn');
  const checkBtn = document.getElementById('sql-check-btn');
  const solutionBtn = document.getElementById('sql-solution-btn');
  const feedbackEl = document.getElementById('sql-feedback');
  const errorEl = document.getElementById('sql-error');
  const resultEl = document.getElementById('sql-result');
  const solutionBox = document.getElementById('sql-solution');
  const solutionCode = document.getElementById('sql-solution-code');
  const solutionResult = document.getElementById('sql-solution-result');
  const schemaTitle = document.getElementById('sql-schema-title');
  const schemaEl = document.getElementById('sql-schema');

  let current = null;

  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  function inlineMd(text) {
    return escapeHtml(text)
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/`([^`]+?)`/g, '<code>$1</code>');
  }

  function cell(v) {
    if (v === null || v === undefined) return '<td class="sql-null">NULL</td>';
    return '<td>' + escapeHtml(String(v)) + '</td>';
  }

  function tableHtml(columns, rows, opts) {
    opts = opts || {};
    const pk = opts.pk || [];
    const head = columns
      .map((c) => '<th' + (pk.includes(c) ? ' class="sql-pk"' : '') + '>' + escapeHtml(c) + '</th>')
      .join('');
    const body = rows.length
      ? rows.map((r) => '<tr>' + r.map(cell).join('') + '</tr>').join('')
      : '<tr><td class="sql-empty" colspan="' + Math.max(columns.length, 1) + '">(keine Zeilen)</td></tr>';
    return '<div class="sql-table-wrap"><table class="sql-table"><thead><tr>' + head +
      '</tr></thead><tbody>' + body + '</tbody></table></div>';
  }

  function resultHtml(result) {
    const more = result.total_rows > result.rows.length
      ? ' (angezeigt: ' + result.rows.length + ')' : '';
    return '<p class="sql-rowcount">' + result.total_rows + ' Zeile(n)' + more + '</p>' +
      tableHtml(result.columns, result.rows);
  }

  function renderSchema(ex) {
    schemaTitle.textContent = ex.schema_title;
    schemaEl.innerHTML = ex.tables
      .map((t) => {
        const sig = t.columns
          .map((c) => (t.pk.includes(c) ? '<u>' + escapeHtml(c) + '</u>' : escapeHtml(c)))
          .join(', ');
        return '<details class="sql-schema-table"><summary><strong>' + escapeHtml(t.name) +
          '</strong>(' + sig + ') <span class="sql-rowcount">' + t.rows.length + '</span></summary>' +
          tableHtml(t.columns, t.rows, { pk: t.pk }) + '</details>';
      })
      .join('');
  }

  function resetOutput() {
    feedbackEl.classList.add('hidden');
    feedbackEl.innerHTML = '';
    errorEl.textContent = '';
    resultEl.innerHTML = '';
    solutionBox.classList.add('hidden');
  }

  function render(ex) {
    current = ex;
    seedEl.textContent = 'seed ' + ex.seed;
    taskTopicEl.textContent = 'Aufgabe · ' + ex.task_topic_label;
    promptEl.innerHTML = '<p>' + inlineMd(ex.prompt) + '</p>';
    hintEl.textContent = ex.hint;
    hintBox.open = false;
    renderSchema(ex);
    resetOutput();
    const params = new URLSearchParams({ seed: ex.seed });
    if (ex.topic) params.set('topic', ex.topic);
    history.replaceState(null, '', '?' + params.toString());
  }

  function load(seed) {
    const topic = topicSel.value;
    const qs = topic ? '?topic=' + encodeURIComponent(topic) : '';
    const url = seed === null ? '/api/sql/new' + qs : '/api/sql/seed/' + seed + qs;
    fetch(url)
      .then((r) => r.json())
      .then(render)
      .catch(() => { errorEl.textContent = 'Aufgabe konnte nicht geladen werden.'; });
  }

  function post(path, extra) {
    return fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(Object.assign({
        seed: current.seed, schema: current.schema_id, topic: current.topic,
      }, extra)),
    }).then((r) => r.json());
  }

  function submit(check) {
    if (!current) return;
    feedbackEl.classList.add('hidden');
    errorEl.textContent = '';
    post(check ? '/api/sql/check' : '/api/sql/run', { sql: input.value })
      .then((data) => {
        if (data.error) {
          resultEl.innerHTML = '';
          errorEl.textContent = data.error;
          return;
        }
        resultEl.innerHTML = resultHtml(data.result);
        if (check) showVerdict(data.verdict);
      })
      .catch(() => { errorEl.textContent = 'Server nicht erreichbar.'; });
  }

  function showVerdict(v) {
    let html = '<p><strong>' + (v.correct ? '✓ ' : '✗ ') + escapeHtml(v.message) + '</strong></p>';
    if (v.missing.length) {
      html += '<p class="sql-diff-label">Fehlende Zeilen:</p>' +
        tableHtml(v.missing[0].map((_, i) => '#' + (i + 1)), v.missing);
    }
    if (v.extra.length) {
      html += '<p class="sql-diff-label">Überzählige Zeilen:</p>' +
        tableHtml(v.extra[0].map((_, i) => '#' + (i + 1)), v.extra);
    }
    feedbackEl.innerHTML = html;
    feedbackEl.classList.toggle('sql-good', v.correct);
    feedbackEl.classList.toggle('sql-bad', !v.correct);
    feedbackEl.classList.remove('hidden');
  }

  function showSolution() {
    if (!current) return;
    post('/api/sql/solution', {}).then((data) => {
      solutionCode.textContent = data.sql;
      solutionResult.innerHTML = resultHtml(data.result);
      solutionBox.classList.remove('hidden');
    });
  }

  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
      e.preventDefault();
      submit(e.shiftKey);
    } else if (e.key === 'Tab' && !e.shiftKey) {
      e.preventDefault();
      const { selectionStart: s, selectionEnd: end } = input;
      input.setRangeText('    ', s, end, 'end');
    }
  });
  runBtn.addEventListener('click', () => submit(false));
  checkBtn.addEventListener('click', () => submit(true));
  solutionBtn.addEventListener('click', showSolution);
  newBtn.addEventListener('click', () => { input.value = ''; load(null); });
  topicSel.addEventListener('change', () => { input.value = ''; load(null); });

  const params = new URLSearchParams(location.search);
  if (params.get('topic')) topicSel.value = params.get('topic');
  const seed = parseInt(params.get('seed'), 10);
  load(Number.isFinite(seed) ? seed : null);
})();
