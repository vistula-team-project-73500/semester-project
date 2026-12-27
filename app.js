let movies = [];
let moviesById = {};
let selectedMovieId = null;
let contentPreset = 'balanced';

const searchInput = document.getElementById('movieSearch');
const suggestions = document.getElementById('suggestions');
const selectedMovieEl = document.getElementById('selectedMovie');
const recsEl = document.getElementById('recommendations');
const catalogEl = document.getElementById('catalogScroll');
const blendA = document.getElementById('blendA');
const blendB = document.getElementById('blendB');
const blendResults = document.getElementById('blendResults');

function posterUrl(movie){ return movie.poster_url || movie.poster || ''; }
function esc(s){ return String(s||'').replace(/[&<>"]/g, c=>({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;' }[c])); }

function cardHtml(movie) {
  const genres = Array.isArray(movie.genres) ? movie.genres.join(', ') : (movie.genres || '');
  const reason = movie.reason || 'Recommended';
  const score = movie.score ?? '-';
  const desc = movie.description || '';
  return `
    <article class="movie-card">
      <div class="poster-wrap"><img class="poster" src="${esc(posterUrl(movie))}" alt="${esc(movie.title)} poster" loading="lazy" onerror="this.onerror=null;this.src='https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=500&auto=format&fit=crop';"></div>
      <div class="movie-body">
        <h4 class="movie-title">${esc(movie.title)}</h4>
        <p class="movie-desc">${esc(desc)}</p>
        <div class="movie-genres">${esc(genres)}</div>
        <div class="movie-meta">
          <span class="score">Match ${esc(score)}/10</span>
        </div>
        <div class="reason" style="margin-top:8px">${esc(reason)}</div>
      </div>
    </article>`;
}

function renderCards(target, items) {
  target.innerHTML = items.map(cardHtml).join('') || '<div class="muted">No recommendations found.</div>';
}

async function fetchJson(url, options={}) {
  const res = await fetch(url, options);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

async function loadMovies() {
  try {
    const data = await fetchJson('/api/movies');
    movies = data.movies || [];
  } catch {
    // fallback minimal list if API unavailable
    movies = [];
  }
  moviesById = {};
  movies.forEach(m => moviesById[m.movie_id] = m);
  renderCatalog();
  populateBlendSelects();
}

function renderCatalog() {
  catalogEl.innerHTML = movies.map(m => `
    <div class="mini" data-movie-id="${m.movie_id}">
      <div class="poster-wrap"><img class="poster" src="${esc(posterUrl(m))}" alt="${esc(m.title)}" loading="lazy" onerror="this.onerror=null;this.src='https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=500&auto=format&fit=crop';"></div>
      <div class="mini-body">
        <h4>${esc(m.title)}</h4>
        <p>${esc((m.genres||[]).slice(0,2).join(', '))}</p>
      </div>
    </div>`).join('');
  catalogEl.querySelectorAll('[data-movie-id]').forEach(el => {
    el.addEventListener('click', () => selectMovie(Number(el.getAttribute('data-movie-id'))));
  });
}

function populateBlendSelects() {
  const opts = movies.map(m => `<option value="${m.movie_id}">${esc(m.title)}</option>`).join('');
  blendA.innerHTML = opts;
  blendB.innerHTML = opts;
  if (movies[1]) blendB.value = String(movies[1].movie_id);
}

function showSuggestions(list) {
  if (!list.length) { suggestions.style.display='none'; suggestions.innerHTML=''; return; }
  suggestions.innerHTML = list.slice(0,8).map(m => `
    <div class="suggestion" data-id="${m.movie_id}">
      <div><strong>${esc(m.title)}</strong></div>
      <small>${esc((m.genres||[]).join(', '))}</small>
    </div>`).join('');
  suggestions.style.display='block';
  suggestions.querySelectorAll('.suggestion').forEach(el => {
    el.addEventListener('click', () => selectMovie(Number(el.getAttribute('data-id'))));
  });
}

function filterMovies(query) {
  const q = query.trim().toLowerCase();
  if (!q) return [];
  return movies.filter(m => {
    const hay = `${m.title} ${(m.genres||[]).join(' ')} ${m.description||''}`.toLowerCase();
    return hay.includes(q);
  }).sort((a,b) => {
    const at = a.title.toLowerCase().startsWith(q) ? 0 : 1;
    const bt = b.title.toLowerCase().startsWith(q) ? 0 : 1;
    return at-bt || a.title.localeCompare(b.title);
  });
}

function renderSelectedMovie(movie) {
  selectedMovieEl.innerHTML = `
    <div class="selected">
      <div class="poster-wrap"><img class="poster" src="${esc(posterUrl(movie))}" alt="${esc(movie.title)}" onerror="this.onerror=null;this.src='https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=500&auto=format&fit=crop';"></div>
      <div>
        <h3 style="margin:0 0 8px;font-size:30px">${esc(movie.title)}</h3>
        <p class="muted" style="margin:0 0 10px;line-height:1.7">${esc(movie.description || '')}</p>
        <div class="chips">${(movie.genres||[]).map(g=>`<span class="chip">${esc(g)}</span>`).join('')}</div>
      </div>
    </div>`;
  document.getElementById('followupQuestions').style.display = 'flex';
}

async function loadRecommendations() {
  if (!selectedMovieId) return;
  try {
    const data = await fetchJson(`/api/recommend/content/${selectedMovieId}?top_n=10&preset=${encodeURIComponent(contentPreset)}`);
    renderCards(recsEl, data.recommendations || []);
  } catch (e) {
    recsEl.innerHTML = '<div class="muted">Could not load recommendations.</div>';
  }
}

function selectMovie(movieId) {
  const movie = moviesById[movieId];
  if (!movie) return;
  selectedMovieId = movieId;
  searchInput.value = movie.title;
  suggestions.style.display = 'none';
  renderSelectedMovie(movie);
  // sync blend selects
  blendA.value = String(movieId);
  loadRecommendations();
}

async function handleSearch() {
  const q = searchInput.value.trim();
  if (!q) return;
  const matches = filterMovies(q);
  if (matches.length) {
    selectMovie(matches[0].movie_id);
  } else {
    recsEl.innerHTML = '<div class="muted">No movie found. Try another title.</div>';
  }
}

async function blendMovies() {
  const a = Number(blendA.value);
  const b = Number(blendB.value);
  if (!a || !b) return;
  if (a === b) { blendResults.innerHTML = '<div class="muted">Pick two different movies.</div>'; return; }
  blendResults.innerHTML = '<div class="muted">Blending...</div>';
  try {
    const data = await fetchJson(`/api/recommend/blend?movie_a=${a}&movie_b=${b}&top_n=10&preset=${encodeURIComponent(contentPreset)}`);
    renderCards(blendResults, data.recommendations || []);
  } catch (e) {
    blendResults.innerHTML = '<div class="muted">Could not load blend recommendations.</div>';
  }
}

function wire() {
  searchInput.addEventListener('input', () => {
    const list = filterMovies(searchInput.value);
    showSuggestions(list);
  });
  searchInput.addEventListener('focus', () => showSuggestions(filterMovies(searchInput.value)));
  document.addEventListener('click', (e) => {
    if (!e.target.closest('.search-wrap')) suggestions.style.display='none';
  });
  searchInput.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); handleSearch(); } });
  document.getElementById('searchBtn').addEventListener('click', handleSearch);

  document.querySelectorAll('[data-preset]').forEach(btn => {
    btn.addEventListener('click', async () => {
      contentPreset = btn.getAttribute('data-preset') || 'balanced';
      document.querySelectorAll('[data-preset]').forEach(b => b.classList.toggle('active', b.getAttribute('data-preset') === (btn.getAttribute('data-preset'))));
      if (selectedMovieId) await loadRecommendations();
      if (blendResults.innerHTML.trim()) await blendMovies().catch(()=>{});
    });
  });

  document.getElementById('blendBtn').addEventListener('click', blendMovies);
}

async function init() {
  await loadMovies();
  wire();
  // default selection for convenience
  if (movies.length) selectMovie(movies[0].movie_id);
}

init();
