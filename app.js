let movies = [];
let moviesById = {};
let selectedMovieId = null;
let selectedTmdbId = null;
let contentPreset = 'balanced';
let watchlistIds = new Set();
let authToken = localStorage.getItem('authToken') || '';
let currentUser = null;
let tmdbMode = false;
let tmdbGenreMap = {};

const WATCHLIST_KEY = 'moviemind_watchlist';
function loadLocalWatchlist() {
  try { return new Set(JSON.parse(localStorage.getItem(WATCHLIST_KEY) || '[]').map(Number)); }
  catch { return new Set(); }
}
function saveLocalWatchlist() {
  localStorage.setItem(WATCHLIST_KEY, JSON.stringify([...watchlistIds]));
}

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
function authHeaders() { return authToken ? { 'Authorization': `Bearer ${authToken}`, 'Content-Type': 'application/json' } : { 'Content-Type': 'application/json' }; }

async function fetchJson(url, options={}) {
  const res = await fetch(url, options);
  const data = await res.json().catch(()=> ({}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function setAuth(token, user) {
  authToken = token || '';
  currentUser = user || null;
  if (authToken) localStorage.setItem('authToken', authToken); else localStorage.removeItem('authToken');
  renderAuthState();
}
function openAuthModal(mode='login') {
  const m = document.getElementById('authModal');
  m.style.display = 'flex';
  document.getElementById('authModalTitle').textContent = mode === 'login' ? 'Log in' : 'Create account';
  document.getElementById('authModalSub').textContent = mode === 'login' ? 'Log in to save movies to your watchlist.' : 'Create an account to save movies to your watchlist.';
  document.getElementById('authNameWrap').style.display = mode === 'login' ? 'none' : 'block';
  document.getElementById('loginBtn').style.display = mode === 'login' ? 'inline-block' : 'none';
  document.getElementById('registerBtn').style.display = mode === 'login' ? 'none' : 'inline-block';
  const emailInput = document.getElementById('authEmail');
  if (emailInput && !emailInput.value) emailInput.value = localStorage.getItem('savedEmail') || '';
  document.getElementById('authModalStatus').textContent = '';
}
function closeAuthModal(){ document.getElementById('authModal').style.display='none'; }
function renderAuthState() {
  document.getElementById('accountLoggedOut').style.display = currentUser ? 'none' : 'block';
  document.getElementById('accountLoggedIn').style.display = currentUser ? 'block' : 'none';
  if (currentUser) {
    document.getElementById('accountName').textContent = currentUser.name || 'User';
    document.getElementById('accountEmail').textContent = currentUser.email || '';
  }
}

function cardHtml(movie) {
  const genres = Array.isArray(movie.genres) ? movie.genres.join(', ') : (movie.genres || '');
  const reason = movie.reason || 'Recommended';
  const score = movie.score ?? '-';
  const desc = movie.description || '';
  const inW = watchlistIds.has(Number(movie.movie_id));
  return `
    <article class="movie-card">
      <div class="poster-wrap"><img class="poster" src="${esc(posterUrl(movie))}" alt="${esc(movie.title)} poster" loading="lazy" onerror="this.onerror=null;this.src='https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=500&auto=format&fit=crop';"></div>
      <div class="movie-body">
        <h4 class="movie-title">${esc(movie.title)}</h4>
        <p class="movie-desc">${esc(desc)}</p>
        <div class="movie-genres">${esc(genres)}</div>
        <div class="movie-meta">
          <span class="score">Match ${esc(score)}/10</span>
          <button class="watch-btn ${inW ? 'active' : ''}" data-watch-id="${movie.movie_id}">${inW ? '♥ Saved' : '♡ Watchlist'}</button>
        </div>
        <div class="reason" style="margin-top:8px">${esc(reason)}</div>
      </div>
    </article>`;
}
function renderCards(target, items) {
  target.innerHTML = items.map(cardHtml).join('') || '<div class="muted">No recommendations found.</div>';
  bindWatchButtons(target);
  target.querySelectorAll('.movie-card').forEach((card, idx) => {
    const m = items[idx];
    card.style.cursor = 'pointer';
    card.addEventListener('click', (e) => {
      if (e.target.closest('[data-watch-id]')) return;
      if (m) openMoviePage(m.movie_id || m.tmdb_id);
    });
  });
}
function bindWatchButtons(scope=document) {
  scope.querySelectorAll('[data-watch-id]').forEach(btn => {
    btn.onclick = async (e) => {
      e.preventDefault();
      e.stopPropagation();
      const id = Number(btn.getAttribute('data-watch-id'));
      const adding = !watchlistIds.has(id);
      if (!authToken) { status.textContent = 'Log in to save movies to your watchlist.'; openAuthModal('login'); return; }
      try {
        const storeId = id; // use TMDB/local id directly (works in CSV fallback mode)
        const res = await fetchJson(adding ? '/api/watchlist' : `/api/watchlist/${storeId}`, {
          method: adding ? 'POST' : 'DELETE',
          headers: authHeaders(),
          body: adding ? JSON.stringify({ movie_id: storeId }) : undefined
        });
        const ids = new Set((res.watchlist || []).map(Number));
        watchlistIds = ids;
        saveLocalWatchlist();
        // keep movie in cache for watchlist display
        if (tmdbMode && adding && !moviesById[id]) {
          try { const d = await fetchJson(`/api/tmdb/movie/${id}`); if (d.movie) { moviesById[id]=d.movie; moviesById[d.movie.tmdb_id||id]=d.movie; } } catch {}
        }
        status.textContent = adding ? 'Added to watchlist.' : 'Removed from watchlist.';
      } catch (e) {
        if (adding) watchlistIds.add(id); else watchlistIds.delete(id);
        saveLocalWatchlist();
        refreshWatchButtons();
        renderWatchlist();
        if (location.hash === '#watchlist') renderWatchlistPage();
        status.textContent = adding ? 'Saved locally (server watchlist unavailable).' : 'Removed locally.';
        return;
        console.warn(e);
        status.textContent = 'Could not update watchlist. Please log in again and try once more.';
      }
      refreshWatchButtons();
      renderWatchlist();
      if (location.hash === '#watchlist') renderWatchlistPage();
      if (location.hash === '#movie') renderMoviePage();
    };
  });
}
function refreshWatchButtons() {
  document.querySelectorAll('[data-watch-id]').forEach(btn => {
    const id = Number(btn.getAttribute('data-watch-id'));
    const inW = watchlistIds.has(id);
    btn.classList.toggle('active', inW);
    btn.textContent = inW ? '♥ Saved' : '♡ Watchlist';
  });
}

async function loadWatchlist() {
  const target = document.getElementById('watchlistList');
  const local = loadLocalWatchlist();

  if (!authToken) {
    watchlistIds = local; // show local backup even if logged out
    renderWatchlist();
    renderAuthState();
    return;
  }

  try {
    const data = await fetchJson('/api/watchlist', { headers: authHeaders() });
    const serverIds = new Set((data.watchlist || []).map(Number));
    // merge server + local backup
    watchlistIds = new Set([...serverIds, ...local]);
    saveLocalWatchlist();
  } catch {
    watchlistIds = local;
    target.innerHTML = 'Could not load watchlist from server. Showing local saved movies.';
  }

  if (tmdbMode) {
    for (const id of [...watchlistIds]) {
      if (!moviesById[id]) {
        try {
          const d = await fetchJson(`/api/tmdb/movie/${id}`);
          if (d.movie) { moviesById[id] = d.movie; moviesById[d.movie.tmdb_id || id] = d.movie; }
        } catch {}
      }
    }
  }

  renderWatchlist();
  renderAuthState();
}
function renderWatchlist(items=null) {
  const target = document.getElementById('watchlistList');
  if (!authToken) { target.innerHTML = 'Log in to see your watchlist.'; return; }
  const list = items || [...watchlistIds].map(id => moviesById[id]).filter(Boolean);
  if (!list.length) { target.innerHTML = '<span class="muted">No saved movies yet.</span>'; return; }
  target.innerHTML = list.map(m => `
    <div class="wl-item" data-movie-id="${m.movie_id}">
      <img src="${esc(posterUrl(m))}" alt="${esc(m.title)}" onerror="this.style.display='none'">
      <span>${esc(m.title)}</span>
    </div>`).join('');
  target.querySelectorAll('[data-movie-id]').forEach(el => el.addEventListener('click', () => selectMovie(Number(el.getAttribute('data-movie-id')))));
}

async function register() {
  const name = document.getElementById('authName').value.trim();
  const email = document.getElementById('authEmail').value.trim();
  const password = document.getElementById('authPassword').value;
  const status = document.getElementById('authModalStatus');
  try {
    const data = await fetchJson('/api/auth/register', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({name,email,password}) });
    localStorage.setItem('savedEmail', data.user.email || email);
    setAuth(data.token, data.user);
    status.textContent = `Welcome, ${data.user.name}!`;
    closeAuthModal();
    await loadWatchlist();
  } catch (e) { status.textContent = e.message || 'Register failed.'; }
}
async function login() {
  const email = document.getElementById('authEmail').value.trim();
  const password = document.getElementById('authPassword').value;
  const status = document.getElementById('authModalStatus');
  try {
    const data = await fetchJson('/api/auth/login', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({email,password}) });
    localStorage.setItem('savedEmail', data.user.email || email);
    setAuth(data.token, data.user);
    status.textContent = 'Logged in.';
    closeAuthModal();
    await loadWatchlist();
  } catch (e) { status.textContent = e.message || 'Login failed.'; }
}
async function logout() {
  setAuth('', null);
  watchlistIds = new Set();
  renderWatchlist([]);
  document.getElementById('watchlistList').innerHTML = 'Log in to see your watchlist.';
  refreshWatchButtons();
}
async function restoreSession() {
  if (!authToken) { renderAuthState(); return; }
  try {
    const data = await fetchJson('/api/auth/me', { headers: authHeaders() });
    currentUser = data.user;
    setAuth(authToken, currentUser);
  } catch {
    setAuth('', null);
  }
}

function enrichGenres(movie) {
  if (!movie) return movie;
  if ((!movie.genres || !movie.genres.length) && movie.genre_ids && movie.genre_ids.length) {
    movie.genres = movie.genre_ids.map(id => tmdbGenreMap[id]).filter(Boolean);
  }
  return movie;
}

async function loadTmdbGenres() {
  const sel = document.getElementById('filterGenre');
  if (!sel) return;
  if (!tmdbMode) { sel.innerHTML = '<option value="">All genres (TMDB off)</option>'; return; }
  try {
    const data = await fetchJson('/api/tmdb/genres');
    const genres = data.genres || [];
    tmdbGenreMap = {};
    genres.forEach(g => { tmdbGenreMap[g.id] = g.name; });
    sel.innerHTML = '<option value="">All genres</option>' + genres.map(g => `<option value="${g.id}">${esc(g.name)}</option>`).join('');
  } catch {
    sel.innerHTML = '<option value="">All genres</option>';
  }
}

async function applyCatalogFilters() {
  const statusEl = document.getElementById('catalogFilterStatus');
  if (!tmdbMode) { if (statusEl) statusEl.textContent = 'Filters require TMDB mode on the server.'; return; }
  const genre = document.getElementById('filterGenre').value;
  const year = document.getElementById('filterYear').value.trim();
  const sort_by = document.getElementById('filterSort').value;
  const params = new URLSearchParams();
  if (genre) params.set('genre', genre);
  if (year) params.set('year', year);
  if (sort_by) params.set('sort_by', sort_by);
  if (statusEl) statusEl.textContent = 'Loading filtered movies...';
  try {
    const data = await fetchJson(`/api/tmdb/discover?${params.toString()}`);
    const results = (data.results || []).map(enrichGenres);
    // merge into known movies
    results.forEach(m => { moviesById[m.movie_id || m.tmdb_id] = m; if (m.tmdb_id) moviesById[m.tmdb_id]=m; });
    movies = results.length ? results : movies;
    catalogEl.className = 'hscroll';
    if (!results.length) {
      catalogEl.innerHTML = '<div class="muted">No movies found for these filters.</div>';
    } else {
      catalogEl.innerHTML = results.map(m => `
        <div class="mini" data-movie-id="${m.movie_id || m.tmdb_id}">
          <div class="poster-wrap"><img class="poster" src="${esc(posterUrl(m))}" alt="${esc(m.title)}" loading="lazy" onerror="this.onerror=null;this.src='https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=500&auto=format&fit=crop';"></div>
          <div class="mini-body"><h4>${esc(m.title)}</h4><p>${esc((m.genres||[]).slice(0,2).join(', '))}${m.year ? ' • ' + esc(m.year) : ''}</p></div>
        </div>`).join('');
      catalogEl.querySelectorAll('[data-movie-id]').forEach(el => el.addEventListener('click', () => selectMovie(Number(el.getAttribute('data-movie-id')))));
    }
    if (statusEl) statusEl.textContent = `Showing ${results.length} movies${genre ? '' : ''}${year ? ' from ' + year : ''}.`;
    populateBlendSelects();
  } catch (e) {
    if (statusEl) statusEl.textContent = 'Could not load filtered movies.';
  }
}

async function loadMovies() {
  try {
    const health = await fetchJson('/api/health').catch(()=>null);
    tmdbMode = !!(health && health.tmdb_configured);
  } catch { tmdbMode = false; }
  await loadTmdbGenres();
  if (tmdbMode) {
    try {
      const data = await fetchJson('/api/tmdb/catalog');
      const sections = (data.sections || []).map(s => ({...s, results: (s.results||[]).map(enrichGenres)}));
      movies = sections.flatMap(s => s.results || []);
      renderCatalogSections(sections);
    } catch {
      try { const data = await fetchJson('/api/tmdb/popular'); movies = (data.results || []).map(enrichGenres); renderCatalog(); } catch { movies = []; renderCatalog(); }
    }
  } else {
    try { const data = await fetchJson('/api/movies'); movies = data.movies || []; } catch { movies = []; }
    renderCatalog();
  }
  moviesById = {}; movies.forEach(m => { moviesById[m.movie_id] = m; if(m.tmdb_id) moviesById[m.tmdb_id]=m; });
  populateBlendSelects();
}
function renderCatalog() {
  catalogEl.className = 'hscroll';
  if (!movies.length) { catalogEl.innerHTML = '<div class="muted">No movies loaded.</div>'; return; }
  catalogEl.innerHTML = movies.map(m => `
    <div class="mini" data-movie-id="${m.movie_id || m.tmdb_id}">
      <div class="poster-wrap"><img class="poster" src="${esc(posterUrl(m))}" alt="${esc(m.title)}" loading="lazy" onerror="this.onerror=null;this.src='https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=500&auto=format&fit=crop';"></div>
      <div class="mini-body"><h4>${esc(m.title)}</h4><p>${esc((m.genres||[]).slice(0,2).join(', '))}</p></div>
    </div>`).join('');
  catalogEl.querySelectorAll('[data-movie-id]').forEach(el => el.addEventListener('click', () => selectMovie(Number(el.getAttribute('data-movie-id')))));
}

function renderCatalogSections(sections) {
  if (!sections || !sections.length) { renderCatalog(); return; }
  catalogEl.className = '';
  catalogEl.innerHTML = sections.map(sec => `
    <div style="min-width:100%;margin-bottom:18px">
      <h3 style="margin:0 0 10px;font-size:20px">${esc(sec.name)}</h3>
      <div class="hscroll">
        ${(sec.results||[]).map(m => `
          <div class="mini" data-movie-id="${m.movie_id || m.tmdb_id}">
            <div class="poster-wrap"><img class="poster" src="${esc(posterUrl(m))}" alt="${esc(m.title)}" loading="lazy" onerror="this.onerror=null;this.src='https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=500&auto=format&fit=crop';"></div>
            <div class="mini-body"><h4>${esc(m.title)}</h4><p>${esc((m.genres||[]).slice(0,2).join(', '))}</p></div>
          </div>`).join('')}
      </div>
    </div>`).join('');
  catalogEl.querySelectorAll('[data-movie-id]').forEach(el => el.addEventListener('click', () => selectMovie(Number(el.getAttribute('data-movie-id')))));
}
function populateBlendSelects() {
  const opts = movies.map(m => `<option value="${m.movie_id}">${esc(m.title)}</option>`).join('');
  blendA.innerHTML = opts; blendB.innerHTML = opts;
  if (movies[1]) blendB.value = String(movies[1].movie_id);
}
let lastSuggestions = [];
function showSuggestions(list) {
  lastSuggestions = list.slice(0,8);
  if (!lastSuggestions.length) { suggestions.style.display='none'; suggestions.innerHTML=''; return; }
  suggestions.innerHTML = lastSuggestions.map(m => `
    <div class="suggestion" data-id="${m.tmdb_id || m.movie_id}">
      <div><strong>${esc(m.title)}</strong></div><small>${esc((m.genres||[]).join(', '))}${m.year ? ` • ${esc(m.year)}` : ''}</small>
    </div>`).join('');
  suggestions.style.display='block';
}
async function filterMovies(query) {
  const q = query.trim().toLowerCase(); if (!q) return [];
  if (tmdbMode) {
    try {
      const data = await fetchJson(`/api/tmdb/search?q=${encodeURIComponent(query)}`);
      return data.results || [];
    } catch { return []; }
  }
  return movies.filter(m => `${m.title} ${(m.genres||[]).join(' ')} ${m.description||''}`.toLowerCase().includes(q))
    .sort((a,b)=>{ const at=a.title.toLowerCase().startsWith(q)?0:1; const bt=b.title.toLowerCase().startsWith(q)?0:1; return at-bt || a.title.localeCompare(b.title); });
}
function renderSelectedMovie(movie) {
  const inW = watchlistIds.has(Number(movie.movie_id));
  selectedMovieEl.innerHTML = `
    <div class="selected">
      <div class="poster-wrap"><img class="poster" src="${esc(posterUrl(movie))}" alt="${esc(movie.title)}" onerror="this.onerror=null;this.src='https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=500&auto=format&fit=crop';"></div>
      <div>
        <h3 style="margin:0 0 8px;font-size:30px">${esc(movie.title)}</h3>
        <p class="muted" style="margin:0 0 10px;line-height:1.7;white-space:normal;overflow:visible;">
          ${esc(movie.description || 'No description available.')}
        </p>
        <div class="chips">${(movie.genres||[]).map(g=>`<span class="chip">${esc(g)}</span>`).join('')}</div>
        <div style="margin-top:14px"><button class="watch-btn ${inW?'active':''}" data-watch-id="${movie.movie_id}">${inW?'♥ Saved to watchlist':'♡ Add to watchlist'}</button></div>
      </div>
    </div>`;
  bindWatchButtons(selectedMovieEl);
  selectedMovieEl.style.cursor = 'pointer';
  selectedMovieEl.onclick = (e) => { if (e.target.closest('[data-watch-id]')) return; openMoviePage(movie.movie_id || movie.tmdb_id); };
  document.getElementById('followupQuestions').style.display = 'flex';
}
async function loadRecommendations() {
  if (!selectedMovieId) return;
  try {
    const url = tmdbMode
      ? `/api/tmdb/recommend/${selectedMovieId}?top_n=10&preset=${encodeURIComponent(contentPreset)}`
      : `/api/recommend/content/${selectedMovieId}?top_n=10&preset=${encodeURIComponent(contentPreset)}`;
    const data = await fetchJson(url);
    renderCards(recsEl, data.recommendations || []);
  } catch (e) { recsEl.innerHTML = '<div class="muted">Could not load recommendations.</div>'; }
}
async function selectMovie(movieId, movieObj=null) {
  let movie = movieObj || moviesById[movieId];
  if (tmdbMode) {
    selectedTmdbId = movieId;
    selectedMovieId = movieId;
    try { const data = await fetchJson(`/api/tmdb/movie/${movieId}`); movie = data.movie || movie; } catch {}
  } else {
    selectedMovieId = movieId;
  }
  if (!movie) return;
  moviesById[movieId] = movie;
  searchInput.value = movie.title;
  suggestions.style.display = 'none';
  renderSelectedMovie(movie);
  if (!tmdbMode && blendA.querySelector(`option[value="${movieId}"]`)) blendA.value = String(movieId);
  loadRecommendations();
}
async function handleSearch() {
  const q = searchInput.value.trim(); if (!q) return;
  const matches = await filterMovies(q);
  if (matches.length) selectMovie(matches[0].tmdb_id || matches[0].movie_id, matches[0]);
  else recsEl.innerHTML = '<div class="muted">No movie found. Try another title.</div>';
}
async function blendMovies() {
  const a = Number(blendA.value), b = Number(blendB.value);
  if (!a || !b) return;
  if (a === b) { blendResults.innerHTML = '<div class="muted">Pick two different movies.</div>'; return; }
  blendResults.innerHTML = '<div class="muted">Blending...</div>';
  try {
    const url = tmdbMode
      ? `/api/tmdb/blend?movie_a=${a}&movie_b=${b}&top_n=10&preset=${encodeURIComponent(contentPreset)}`
      : `/api/recommend/blend?movie_a=${a}&movie_b=${b}&top_n=10&preset=${encodeURIComponent(contentPreset)}`;
    const data = await fetchJson(url);
    renderCards(blendResults, data.recommendations || []);
  } catch (e) { blendResults.innerHTML = '<div class="muted">Could not load blend recommendations.</div>'; }
}

function wire() {
  searchInput.addEventListener('input', async () => showSuggestions(await filterMovies(searchInput.value)));
  searchInput.addEventListener('focus', async () => showSuggestions(await filterMovies(searchInput.value)));
  document.addEventListener('click', (e) => { if (!e.target.closest('.search-wrap')) suggestions.style.display='none'; });
  suggestions.addEventListener('mousedown', (e) => {
    const item = e.target.closest('.suggestion');
    if (!item) return;
    e.preventDefault();
    const id = Number(item.getAttribute('data-id'));
    const m = lastSuggestions.find(x => Number(x.tmdb_id||x.movie_id) === id);
    selectMovie(id, m);
  });
  searchInput.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); handleSearch(); } });
  document.getElementById('searchBtn').addEventListener('click', handleSearch);
  document.querySelectorAll('[data-preset]').forEach(btn => {
    btn.addEventListener('click', async () => {
      contentPreset = btn.getAttribute('data-preset') || 'balanced';
      document.querySelectorAll('[data-preset]').forEach(b => b.classList.toggle('active', b.getAttribute('data-preset') === contentPreset));
      if (selectedMovieId) await loadRecommendations();
      if (blendResults.innerHTML.trim()) { try { await blendMovies(); } catch {} }
      if (location.hash === '#movie') { try { await renderMoviePage(); } catch {} }
    });
  });
  document.getElementById('blendBtn').addEventListener('click', blendMovies);
  document.getElementById('openLoginBtn').addEventListener('click', () => openAuthModal('login'));
  document.getElementById('openRegisterBtn').addEventListener('click', () => openAuthModal('register'));
  document.getElementById('closeAuthModal').addEventListener('click', closeAuthModal);
  document.getElementById('authModal').addEventListener('click', (e)=>{ if(e.target.id==='authModal') closeAuthModal(); });
  document.getElementById('loginBtn').addEventListener('click', login);
  document.getElementById('registerBtn').addEventListener('click', register);
  document.getElementById('logoutBtn').addEventListener('click', logout);
  document.querySelectorAll('[data-route]').forEach(btn => btn.addEventListener('click', () => { location.hash = '#' + btn.getAttribute('data-route'); }));
  const saveSettingsBtn = document.getElementById('saveSettingsBtn');
  if (saveSettingsBtn) saveSettingsBtn.addEventListener('click', saveSettings);
  const applyFiltersBtn = document.getElementById('applyFiltersBtn');
  if (applyFiltersBtn) applyFiltersBtn.addEventListener('click', applyCatalogFilters);
  const resetFiltersBtn = document.getElementById('resetFiltersBtn');
  if (resetFiltersBtn) resetFiltersBtn.addEventListener('click', async () => {
    document.getElementById('filterGenre').value = '';
    document.getElementById('filterYear').value = '';
    document.getElementById('filterSort').value = 'popularity.desc';
    const statusEl = document.getElementById('catalogFilterStatus'); if (statusEl) statusEl.textContent = '';
    await loadMovies();
  });
  const filterYear = document.getElementById('filterYear');
  if (filterYear) filterYear.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); applyCatalogFilters(); } });
}


function showPage(name) {
  document.querySelectorAll('.page-view').forEach(p => p.style.display = 'none');
  const el = document.getElementById(`page-${name}`);
  if (el) el.style.display = 'block';
  document.querySelectorAll('[data-route]').forEach(btn => { const on = btn.getAttribute('data-route') === name; btn.classList.toggle('active', on); btn.classList.toggle('active-route', on); });
  if (name === 'watchlist') renderWatchlistPage();
  if (name === 'movie') renderMoviePage();
}
function routeFromHash() {
  const h = (location.hash || '#home').replace('#','');
  const name = ['home','movie','watchlist','settings'].includes(h) ? h : 'home';
  showPage(name);
}
function openMoviePage(movieId) {
  selectedMovieId = movieId;
  if (location.hash === '#movie') {
    showPage('movie');
  } else {
    location.hash = '#movie';
  }
}

function renderWatchlistPage() {
  const target = document.getElementById('watchlistPageList');
  if (!target) return;
  if (!authToken) { target.innerHTML = '<div class="muted">Log in to see your watchlist.</div>'; return; }
  const list = [...watchlistIds].map(id => moviesById[id]).filter(Boolean);
  if (!list.length) { target.innerHTML = '<div class="muted">No saved movies yet.</div>'; return; }
  target.innerHTML = list.map(cardHtml).join('');
  bindWatchButtons(target);
  target.querySelectorAll('.movie-card').forEach((card, idx) => {
    const m = list[idx];
    if (m) card.style.cursor='pointer';
    card.addEventListener('click', (e) => { if (e.target.closest('[data-watch-id]')) return; if (m) openMoviePage(m.movie_id || m.tmdb_id); });
  });
}

async function renderMoviePage() {
  const content = document.getElementById('moviePageContent');
  const recs = document.getElementById('moviePageRecs');
  const q = document.getElementById('moviePageQuestions');
  if (!selectedMovieId) { content.innerHTML = '<div class="muted">Select a movie from Home.</div>'; recs.innerHTML=''; q.style.display='none'; return; }
  let movie = moviesById[selectedMovieId];
  if (tmdbMode) {
    try { const data = await fetchJson(`/api/tmdb/movie/${selectedMovieId}`); movie = data.movie || movie; moviesById[selectedMovieId]=movie; } catch {}
  }
  if (!movie) { content.innerHTML = '<div class="muted">Movie not found.</div>'; return; }
  const inW = watchlistIds.has(Number(movie.movie_id || movie.tmdb_id));
  content.innerHTML = `
    <div class="selected">
      <div class="poster-wrap"><img class="poster" src="${esc(posterUrl(movie))}" alt="${esc(movie.title)}" onerror="this.onerror=null;this.src='https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=500&auto=format&fit=crop';"></div>
      <div>
        <h3 style="margin:0 0 8px;font-size:30px">${esc(movie.title)}</h3>
        <p class="muted" style="margin:0 0 10px;line-height:1.7;white-space:normal;overflow:visible;">
          ${esc(movie.description || 'No description available.')}
        </p>
        <div class="chips">${(movie.genres||[]).map(g=>`<span class="chip">${esc(g)}</span>`).join('')}</div>
        <div style="margin-top:14px;display:flex;gap:8px;flex-wrap:wrap">
          <button class="watch-btn ${inW?'active':''}" data-watch-id="${movie.movie_id || movie.tmdb_id}">${inW?'♥ Saved to watchlist':'♡ Add to watchlist'}</button>
          <button class="watch-btn" id="openOnHomeBtn">Back to Home</button>
        </div>
      </div>
    </div>`;
  bindWatchButtons(content);
  const back = document.getElementById('openOnHomeBtn'); if (back) back.addEventListener('click', ()=>location.hash='#home');
  q.style.display='flex';
  try {
    const url = tmdbMode
      ? `/api/tmdb/recommend/${selectedMovieId}?top_n=10&preset=${encodeURIComponent(contentPreset)}`
      : `/api/recommend/content/${selectedMovieId}?top_n=10&preset=${encodeURIComponent(contentPreset)}`;
    const data = await fetchJson(url);
    renderCards(recs, data.recommendations || []);
  } catch { recs.innerHTML = '<div class="muted">Could not load recommendations.</div>'; }
}

function loadSettings() {
  const preset = localStorage.getItem('settingDefaultPreset') || 'balanced';
  const compact = localStorage.getItem('settingCompact') || 'off';
  const p = document.getElementById('settingDefaultPreset'); if (p) p.value = preset;
  const c = document.getElementById('settingCompact'); if (c) c.value = compact;
  contentPreset = preset;
  applySettings();
}
function applySettings() {
  const compact = localStorage.getItem('settingCompact') || 'off';
  document.body.classList.toggle('compact', compact === 'on');
}
function saveSettings() {
  const preset = document.getElementById('settingDefaultPreset').value;
  const compact = document.getElementById('settingCompact').value;
  localStorage.setItem('settingDefaultPreset', preset);
  localStorage.setItem('settingCompact', compact);
  contentPreset = preset;
  applySettings();
  const s = document.getElementById('settingsStatus'); if (s) s.textContent = 'Settings saved.';
}
async function init() {
  loadSettings();
  await loadMovies();
  wire();
  await restoreSession();
  await loadWatchlist();
  if (movies.length) await selectMovie(movies[0].movie_id || movies[0].tmdb_id);
  window.addEventListener('hashchange', routeFromHash);
  routeFromHash();
}
init();
