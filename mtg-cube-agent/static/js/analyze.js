(function () {
  const listEl = document.getElementById('list');
  const suggestionsEl = document.getElementById('suggestions');
  const analyzeBtn = document.getElementById('analyze-btn');
  const loadingEl = document.getElementById('loading');
  const errorEl = document.getElementById('error');
  const resultsEl = document.getElementById('results');
  const summaryEl = document.getElementById('summary');
  const suggestionsTextEl = document.getElementById('suggestions-text');
  const cardCountEl = document.getElementById('card-count');
  const cardListEl = document.getElementById('card-list');
  const notFoundEl = document.getElementById('not-found');
  const exportBtn = document.getElementById('export-btn');

  let lastCards = [];

  function showError(msg) {
    errorEl.textContent = msg;
    errorEl.style.display = 'block';
    loadingEl.style.display = 'none';
  }
  function hideError() {
    errorEl.style.display = 'none';
  }

  analyzeBtn.addEventListener('click', async function () {
    const listText = listEl.value.trim();
    if (!listText) {
      showError('Paste a cube list first.');
      return;
    }
    hideError();
    loadingEl.style.display = 'block';
    resultsEl.style.display = 'none';
    analyzeBtn.disabled = true;
    try {
      const res = await fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          list_text: listText,
          format: 'auto',
          include_suggestions: suggestionsEl.checked
        })
      });
      if (!res.ok) {
        const err = await res.text();
        throw new Error(err || res.statusText);
      }
      const data = await res.json();
      lastCards = data.cards || [];
      const report = data.report || {};
      summaryEl.textContent = 'Total cards: ' + (report.total_cards || 0) +
        (report.not_found_count ? ' (could not resolve: ' + report.not_found_count + ')' : '') +
        '. Curve avg CMC: ' + (report.curve && report.curve.avg_cmc != null ? report.curve.avg_cmc : '-') +
        '. Colors: ' + (report.colors ? JSON.stringify(report.colors) : '-');
      if (data.suggestions && data.suggestions.text) {
        suggestionsTextEl.textContent = data.suggestions.text;
      } else if (data.suggestions && data.suggestions.error) {
        suggestionsTextEl.textContent = 'Suggestions unavailable: ' + data.suggestions.error;
      } else {
        suggestionsTextEl.textContent = 'No suggestions (disable "Include AI suggestions" or set OPENAI_API_KEY).';
      }
      cardCountEl.textContent = lastCards.length;
      cardListEl.innerHTML = '';
      lastCards.forEach(function (c) {
        const li = document.createElement('li');
        if (c.image_url) {
          const img = document.createElement('img');
          img.src = c.image_url;
          img.alt = c.name;
          li.appendChild(img);
        }
        const span = document.createElement('span');
        span.textContent = c.name + (c.cmc != null ? ' (CMC ' + c.cmc + ')' : '');
        li.appendChild(span);
        cardListEl.appendChild(li);
      });
      if (data.not_found && data.not_found.length) {
        notFoundEl.textContent = 'Not found: ' + data.not_found.join(', ');
        notFoundEl.style.display = 'block';
      } else {
        notFoundEl.style.display = 'none';
      }
      resultsEl.style.display = 'block';
    } catch (e) {
      showError(e.message || 'Request failed.');
    } finally {
      loadingEl.style.display = 'none';
      analyzeBtn.disabled = false;
    }
  });

  exportBtn.addEventListener('click', async function () {
    if (lastCards.length === 0) {
      alert('Analyze a list first.');
      return;
    }
    try {
      const res = await fetch('/api/export-csv', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cards: lastCards })
      });
      if (!res.ok) throw new Error(res.statusText);
      const blob = await res.blob();
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'cube.csv';
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) {
      alert('Export failed: ' + e.message);
    }
  });
})();
