(function () {
  const form = document.getElementById('design-form');
  const sizeEl = document.getElementById('size');
  const rarityEl = document.getElementById('rarity');
  const releaseYearMinEl = document.getElementById('release_year_min');
  const releaseYearMaxEl = document.getElementById('release_year_max');
  const formatLegalEl = document.getElementById('format_legal');
  const generateBtn = document.getElementById('generate-btn');
  const loadingEl = document.getElementById('loading');
  const errorEl = document.getElementById('error');
  const resultsEl = document.getElementById('results');
  const cardCountEl = document.getElementById('card-count');
  const cardListEl = document.getElementById('card-list');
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

  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    hideError();
    loadingEl.style.display = 'block';
    resultsEl.style.display = 'none';
    generateBtn.disabled = true;
    var body = {
      size: parseInt(sizeEl.value, 10) || 360,
      rarity: rarityEl.value || 'any',
      seed: Math.floor(Math.random() * 1e6)
    };
    var min = releaseYearMinEl.value ? parseInt(releaseYearMinEl.value, 10) : null;
    var max = releaseYearMaxEl.value ? parseInt(releaseYearMaxEl.value, 10) : null;
    if (min != null) body.release_year_min = min;
    if (max != null) body.release_year_max = max;
    if (formatLegalEl.value) body.format_legal = formatLegalEl.value;
    try {
      const res = await fetch('/api/design', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      });
      if (!res.ok) {
        const err = await res.text();
        throw new Error(err || res.statusText);
      }
      const data = await res.json();
      lastCards = data.cards || [];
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
      resultsEl.style.display = 'block';
    } catch (e) {
      showError(e.message || 'Request failed.');
    } finally {
      loadingEl.style.display = 'none';
      generateBtn.disabled = false;
    }
  });

  exportBtn.addEventListener('click', async function () {
    if (lastCards.length === 0) {
      alert('Generate a cube first.');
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
