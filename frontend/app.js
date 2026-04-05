const el = (id) => document.getElementById(id);

const state = {
  voices: {},
  preset: 'news',
  lastGeneratedId: null,
};

function setMsg(text, kind = 'info') {
  const msg = el('msg');
  msg.textContent = text || '';
  msg.style.color = kind === 'error' ? 'rgba(255,77,109,0.95)' : 'rgba(255,255,255,0.65)';
}

function setHealth(ok) {
  const health = el('health');
  health.textContent = ok ? 'Online' : 'Offline';
  health.classList.remove('ok', 'bad');
  health.classList.add(ok ? 'ok' : 'bad');
}

function formatPresetText(text, preset) {
  const t = (text || '').trim();
  if (!t) return t;

  switch (preset) {
    case 'podcast':
      return t
        .replace(/\s+/g, ' ')
        .replace(/([.!?])\s*/g, '$1 ')
        .trim();
    case 'story':
      // Slightly more expressive pacing by encouraging punctuation.
      return t
        .replace(/\s+/g, ' ')
        .replace(/\n{3,}/g, '\n\n')
        .trim();
    case 'reel':
      // Short-form: tighten whitespace.
      return t.replace(/\s+/g, ' ').trim();
    case 'news':
    default:
      return t
        .replace(/\s+/g, ' ')
        .trim();
  }
}

async function fetchJSON(url, opts) {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  });

  if (!res.ok) {
    const t = await res.text();
    throw new Error(t || `Request failed: ${res.status}`);
  }

  return res.json();
}

function fillSelect(selectEl, options, selectedValue) {
  selectEl.innerHTML = '';
  for (const opt of options) {
    const o = document.createElement('option');
    o.value = opt;
    o.textContent = opt;
    selectEl.appendChild(o);
  }
  if (selectedValue && options.includes(selectedValue)) {
    selectEl.value = selectedValue;
  }
}

function getSelectedCategory() {
  return el('category').value;
}

function getSelectedVoice() {
  return el('voice').value;
}

async function loadVoices() {
  setMsg('Loading voices…');
  const data = await fetchJSON('/api/voices');
  state.voices = data || {};

  const categories = Object.keys(state.voices);
  if (categories.length === 0) {
    fillSelect(el('category'), ['(no categories found)']);
    fillSelect(el('voice'), ['(add voices/*.wav)']);
    setMsg('No voices found. Add samples under voices/<category>/*.wav');
    return;
  }

  const prevCategory = el('category').value;
  fillSelect(el('category'), categories, categories.includes(prevCategory) ? prevCategory : categories[0]);

  await onCategoryChanged();
  setMsg('Ready');
}

async function onCategoryChanged() {
  const category = getSelectedCategory();
  const voices = Array.isArray(state.voices[category]) ? state.voices[category] : [];
  fillSelect(el('voice'), voices, voices[0]);
}

function renderHistory(items) {
  const root = el('history');
  root.innerHTML = '';

  if (!items || items.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'hint';
    empty.textContent = 'No generations yet.';
    root.appendChild(empty);
    return;
  }

  for (const item of items) {
    const div = document.createElement('div');
    div.className = 'hist-item';
    div.dataset.id = item.id;

    const top = document.createElement('div');
    top.className = 'hist-top';

    const voice = document.createElement('div');
    voice.className = 'hist-voice';
    voice.textContent = `${item.category}/${item.voice}`;

    const time = document.createElement('div');
    time.className = 'hist-time';
    const d = new Date(item.created_at);
    time.textContent = isNaN(d.getTime()) ? '' : d.toLocaleString();

    const text = document.createElement('div');
    text.className = 'hist-text';
    text.textContent = item.text;

    top.appendChild(voice);
    top.appendChild(time);
    div.appendChild(top);
    div.appendChild(text);

    div.addEventListener('click', () => loadHistoryItem(item));

    root.appendChild(div);
  }
}

function loadHistoryItem(item) {
  const player = el('player');
  player.src = `/api/audio/${item.id}?t=${Date.now()}`;
  player.play().catch(() => {});

  el('text').value = item.text || '';
  updateCharCount();

  el('category').value = item.category;
  onCategoryChanged().then(() => {
    el('voice').value = item.voice;
  });

  const dl = el('download');
  dl.hidden = false;
  dl.href = `/api/download/${item.id}`;

  state.lastGeneratedId = item.id;
  setMsg('Loaded from history');
}

async function loadHistory() {
  try {
    const data = await fetchJSON('/api/history?limit=50');
    renderHistory(data.items || []);
  } catch {
    // Sidebar can be hidden on mobile; ignore.
  }
}

function updateCharCount() {
  const txt = el('text').value || '';
  el('charCount').textContent = `${txt.length} / 2000`;
}

async function checkHealth() {
  try {
    await fetchJSON('/api/health');
    setHealth(true);
  } catch {
    setHealth(false);
  }
}

async function generate() {
  const btn = el('generate');
  const dl = el('download');

  const category = getSelectedCategory();
  const voice = getSelectedVoice();
  const language = el('language').value;

  const rawText = el('text').value;
  const text = formatPresetText(rawText, state.preset);

  if (!text) {
    setMsg('Type some text first.', 'error');
    return;
  }

  btn.disabled = true;
  dl.hidden = true;
  setMsg('Generating… (first run may take a while)');

  try {
    const res = await fetchJSON('/api/generate', {
      method: 'POST',
      body: JSON.stringify({ text, category, voice, language }),
    });

    state.lastGeneratedId = res.id;

    const player = el('player');
    player.src = `${res.stream_url}?t=${Date.now()}`;
    await player.play().catch(() => {});

    dl.hidden = false;
    dl.href = res.download_url;

    await loadHistory();
    setMsg('Done');
  } catch (e) {
    setMsg(`Error: ${e.message || e}`, 'error');
  } finally {
    btn.disabled = false;
  }
}

function initPresetButtons() {
  const buttons = Array.from(document.querySelectorAll('.seg-btn'));
  buttons.forEach((b) => {
    b.addEventListener('click', () => {
      buttons.forEach((x) => x.classList.remove('active'));
      b.classList.add('active');
      state.preset = b.dataset.preset;
      setMsg(`Preset: ${state.preset}`);
    });
  });
}

async function init() {
  initPresetButtons();

  el('text').addEventListener('input', updateCharCount);
  updateCharCount();

  el('category').addEventListener('change', onCategoryChanged);
  el('refresh').addEventListener('click', async () => {
    await loadVoices();
    await loadHistory();
  });

  el('generate').addEventListener('click', generate);
  el('clear').addEventListener('click', () => {
    el('text').value = '';
    updateCharCount();
    setMsg('Cleared');
  });

  await checkHealth();
  await loadVoices();
  await loadHistory();

  setInterval(checkHealth, 5000);
}

init();
