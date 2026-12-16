const grid = document.querySelector('#planet-grid');
const dialog = document.querySelector('#planet-dialog');
const dialogContent = document.querySelector('#dialog-content');
const search = document.querySelector('#search');
const hero = document.querySelector('#hero');
const filters = [...document.querySelectorAll('[data-filter]')];
const toast = document.querySelector('#toast');

const icons = {
  bookmark: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 4.5h11v15l-5.5-3.7-5.5 3.7z"/></svg>',
  arrow: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>',
  close: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg>'
};

let planets = [];
let category = 'All';
let view = 'system';
let activePlanet = null;
let lastTrigger = null;
let toastTimer;
const pending = new Set();

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (char) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[char]);
}

function notify(message, error = false) {
  clearTimeout(toastTimer);
  toast.textContent = message;
  toast.classList.toggle('error', error);
  toast.classList.add('visible');
  toastTimer = setTimeout(() => toast.classList.remove('visible'), 3200);
}

function saveButton(planet) {
  const label = planet.saved ? `Remove ${planet.name} from saved planets` : `Save ${planet.name}`;
  return `<button type="button" class="save-button" data-save="${escapeHtml(planet.id)}"
    aria-label="${escapeHtml(label)}" aria-pressed="${planet.saved}" title="${escapeHtml(label)}"
    ${pending.has(planet.id) ? 'disabled' : ''}>${icons.bookmark}</button>`;
}

function card(planet) {
  const id = escapeHtml(planet.id);
  const name = escapeHtml(planet.name);
  return `<article class="planet-card planet-${id}">
    <div class="card-visual">
      <span class="card-number">${String(planet.position).padStart(2, '0')} / 08</span>
      <button class="art-button" type="button" data-open="${id}" aria-label="Explore ${name}">
        <img src="/assets/${id}.webp" alt="" width="760" height="760" loading="lazy">
      </button>
      ${saveButton(planet)}
    </div>
    <div class="card-body">
      <span class="card-category">${escapeHtml(planet.category)}</span>
      <h3>${name}</h3>
      <p>${escapeHtml(planet.fact)}</p>
      <button type="button" class="card-action" data-open="${id}"><span>View planet</span>${icons.arrow}</button>
    </div>
  </article>`;
}

function render() {
  const query = search.value.trim().toLowerCase();
  const visible = planets.filter((p) =>
    (view !== 'saved' || p.saved) &&
    (category === 'All' || p.category === category) &&
    (!query || [p.name, p.category, p.fact].some((value) => value.toLowerCase().includes(query)))
  );
  document.querySelector('#saved-count').textContent = planets.filter((p) => p.saved).length;
  document.querySelector('#catalog-total strong').textContent = String(visible.length).padStart(2, '0');
  document.querySelector('#catalog-total span').textContent = view === 'saved' ? ' saved' : ' planets';
  filters.forEach((button) => {
    const selected = button.dataset.filter === category;
    button.classList.toggle('active', selected);
    button.setAttribute('aria-pressed', String(selected));
  });
  if (visible.length) {
    grid.innerHTML = visible.map(card).join('');
  } else {
    const message = view === 'saved' && !planets.some((p) => p.saved)
      ? 'No saved planets yet. Use the bookmark on any planet to add it here.'
      : 'No planets match your search or filter.';
    grid.innerHTML = `<p class="grid-message">${message}</p>`;
  }
}

function setView() {
  const next = location.hash === '#saved' ? 'saved' : 'system';
  if (next !== view) {
    view = next;
    category = 'All';
    search.value = '';
  }
  const isSaved = view === 'saved';
  hero.hidden = isSaved;
  document.querySelector('#nav-system').classList.toggle('active', !isSaved);
  document.querySelector('#nav-saved').classList.toggle('active', isSaved);
  document.querySelector('#nav-system').setAttribute('aria-current', isSaved ? 'false' : 'page');
  document.querySelector('#nav-saved').setAttribute('aria-current', isSaved ? 'page' : 'false');
  document.querySelector('#catalog-title').textContent = isSaved ? 'Saved planets' : 'Explore the planets';
  document.querySelector('.section-kicker').lastChild.textContent = isSaved ? ' Your collection' : ' Planet catalog';
  document.querySelector('#catalog-description').textContent = isSaved
    ? 'Your bookmarked worlds, kept in the database.'
    : 'The eight worlds of our solar system, from the Sun outward.';
  if (planets.length) render();
}

function openPlanet(id, trigger) {
  const planet = planets.find((p) => p.id === id);
  if (!planet) return;
  activePlanet = id;
  lastTrigger = trigger;
  const stats = [
    ['Diameter', `${Number(planet.diameter_km).toLocaleString('en-US')} km`],
    ['Distance from Sun', `${Number(planet.distance_mkm).toLocaleString('en-US')} million km`],
    ['Orbital period', planet.orbital_period],
    ['Rotation period', planet.rotation_period]
  ];
  dialogContent.className = `planet-${escapeHtml(id)}`;
  dialogContent.innerHTML = `<div class="dialog-art">
    <button class="save-button dialog-close" type="button" aria-label="Close planet details">${icons.close}</button>
    <img src="/assets/${escapeHtml(id)}.webp" alt="Illustration of ${escapeHtml(planet.name)}" width="760" height="760">
  </div>
  <div class="dialog-body">
    <div class="card-category">${escapeHtml(planet.category)} · Planet ${planet.position}</div>
    <h2 id="dialog-title">${escapeHtml(planet.name)}</h2>
    <div class="dialog-tagline">${escapeHtml(planet.tagline)}</div>
    <p class="dialog-summary">${escapeHtml(planet.summary)}</p>
    <div class="stats">${stats.map(([label, value]) => `<div class="stat"><small>${escapeHtml(label)}</small><strong>${escapeHtml(value)}</strong></div>`).join('')}</div>
    <div class="fact-box"><strong>Did you know?</strong>${escapeHtml(planet.fact)}</div>
    <div class="dialog-actions">
      <button type="button" class="button button-primary" data-save="${escapeHtml(id)}">
        ${planet.saved ? 'Remove from saved' : 'Save planet'}
      </button>
      <a class="source-link" href="${escapeHtml(planet.source_url)}" target="_blank" rel="noopener noreferrer">Read NASA's facts ↗</a>
    </div>
  </div>`;
  dialog.showModal();
}

async function toggleSaved(id, trigger) {
  const planet = planets.find((p) => p.id === id);
  if (!planet || pending.has(id)) return;
  pending.add(id);
  trigger.disabled = true;
  try {
    const response = await fetch(`/api/saved/${encodeURIComponent(id)}`, { method: planet.saved ? 'DELETE' : 'PUT' });
    if (!response.ok) throw new Error('Save failed');
    const result = await response.json();
    planet.saved = result.saved;
    render();
    if (dialog.open && activePlanet === id) {
      trigger.textContent = planet.saved ? 'Remove from saved' : 'Save planet';
    } else {
      grid.querySelector(`[data-save="${id}"]`)?.focus();
    }
    notify(planet.saved ? `${planet.name} saved.` : `${planet.name} removed from saved planets.`);
  } catch {
    notify('Could not update saved planets. Please try again.', true);
  } finally {
    pending.delete(id);
    trigger.disabled = false;
    grid.querySelector(`[data-save="${id}"]`)?.removeAttribute('disabled');
  }
}

document.addEventListener('click', (event) => {
  const close = event.target.closest('.dialog-close');
  if (close) { dialog.close(); return; }
  const save = event.target.closest('[data-save]');
  if (save) { void toggleSaved(save.dataset.save, save); return; }
  const open = event.target.closest('[data-open]');
  if (open && planets.length) openPlanet(open.dataset.open, open);
});

dialog.addEventListener('click', (event) => {
  if (event.target === dialog) {
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  }
});
dialog.addEventListener('close', () => {
  if (lastTrigger?.isConnected) lastTrigger.focus();
  else grid.querySelector(`[data-open="${activePlanet}"]`)?.focus();
  activePlanet = null;
  lastTrigger = null;
});

filters.forEach((button) => button.addEventListener('click', () => {
  category = button.dataset.filter;
  render();
}));
search.addEventListener('input', () => { if (planets.length) render(); });
window.addEventListener('hashchange', setView);
document.querySelector('#surprise-button').addEventListener('click', (event) => {
  if (planets.length) openPlanet(planets[Math.floor(Math.random() * planets.length)].id, event.currentTarget);
});

async function loadPlanets() {
  grid.innerHTML = '<p class="grid-message">Loading planets…</p>';
  try {
    const response = await fetch('/api/planets');
    if (!response.ok) throw new Error('Unable to load planets');
    planets = await response.json();
    if (!Array.isArray(planets) || !planets.length) throw new Error('No planets returned');
    document.querySelector('#surprise-button').disabled = false;
    render();
  } catch {
    planets = [];
    grid.innerHTML = '<div class="grid-message">The planet catalog is unavailable. <button class="button button-secondary" type="button" id="retry">Try again</button></div>';
    document.querySelector('#retry').addEventListener('click', loadPlanets);
  }
}

setView();
void loadPlanets();
