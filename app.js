const FALLBACK_MOVIES = [
  { id: 1, title: 'The Matrix', genres: 'Action|Sci-Fi', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-matrix.jpg' },
  { id: 2, title: 'John Wick', genres: 'Action|Thriller', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/john-wick.jpg' },
  { id: 3, title: 'Inception', genres: 'Action|Sci-Fi|Thriller', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/inception.jpg' },
  { id: 4, title: 'The Notebook', genres: 'Romance|Drama', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-notebook.jpg' },
  { id: 5, title: 'Pride and Prejudice', genres: 'Romance|Drama', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/pride-and-prejudice.jpg' },
  { id: 6, title: 'Interstellar', genres: 'Sci-Fi|Drama', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/interstellar.jpg' },
  { id: 7, title: 'The Dark Knight', genres: 'Action|Crime|Drama', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-dark-knight.jpg' },
  { id: 8, title: 'Toy Story', genres: 'Animation|Family|Comedy', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/toy-story.jpg' },
  { id: 9, title: 'Finding Nemo', genres: 'Animation|Family|Adventure', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/finding-nemo.jpg' },
  { id: 10, title: 'The Hangover', genres: 'Comedy', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-hangover.jpg' },
  { id: 11, title: 'Avengers', genres: 'Action|Sci-Fi|Adventure', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/avengers.jpg' },
  { id: 12, title: 'Titanic', genres: 'Romance|Drama', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/titanic.jpg' },
  { id: 13, title: 'Shutter Island', genres: 'Thriller|Drama|Mystery', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/shutter-island.jpg' },
  { id: 14, title: 'The Godfather', genres: 'Crime|Drama', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-godfather.jpg' },
  { id: 15, title: 'Inside Out', genres: 'Animation|Family|Comedy', poster_url: 'https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/inside-out.jpg' }
];

const FALLBACK_RATINGS = [
  [1,1,5],[1,2,4],[1,3,5],[1,7,4],[1,11,5],
  [2,4,5],[2,5,4],[2,12,5],[2,6,3],
  [3,8,5],[3,9,4],[3,15,5],[3,10,4],
  [4,1,4],[4,3,5],[4,6,5],[4,13,4],
  [5,2,5],[5,7,5],[5,14,5],[5,3,4],
  [6,4,4],[6,5,5],[6,12,4],[6,13,3],
  [7,8,4],[7,9,5],[7,10,3],[7,15,4],
  [8,1,5],[8,11,4],[8,2,4],[8,6,5]
].map(([user_id, movie_id, rating]) => ({ user_id, movie_id, rating }));

let MOVIES = [];
let RATINGS = [];

const POSTER_BY_TITLE = {
  'The Matrix': 'images/the-matrix.jpg',
  'John Wick': 'images/john-wick.jpg',
  'Inception': 'images/inception.jpg',
  'The Notebook': 'images/the-notebook.jpg',
  'Pride and Prejudice': 'images/pride-and-prejudice.jpg',
  'Interstellar': 'images/interstellar.jpg',
  'The Dark Knight': 'images/the-dark-knight.jpg',
  'Toy Story': 'images/toy-story.jpg',
  'Finding Nemo': 'images/finding-nemo.jpg',
  'The Hangover': 'images/the-hangover.jpg',
  'Avengers': 'images/avengers.jpg',
  'Titanic': 'images/titanic.jpg',
  'Shutter Island': 'images/shutter-island.jpg',
  'The Godfather': 'images/the-godfather.jpg',
  'Inside Out': 'images/inside-out.jpg'
};

function resolvePoster(title, posterUrl) {
  const local = POSTER_BY_TITLE[title];
  if (local) return local;
  // If it's a blocked TMDB URL and we don't have a local match, keep it but it may not load
  return posterUrl || '';
}

function normalizeMovie(m) {
  return {
    id: Number(m.id ?? m.movie_id),
    title: m.title,
    genres: typeof m.genres === 'string' ? m.genres.split('|').filter(Boolean) : (m.genres || []),
    poster_url: resolvePoster(m.title, m.poster_url || '')
  };
}

function cosine(a, b) {
  const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
  let dot = 0, na = 0, nb = 0;
  for (const k of keys) {
    const av = a[k] || 0;
    const bv = b[k] || 0;
    dot += av * bv;
  }
  for (const v of Object.values(a)) na += v * v;
  for (const v of Object.values(b)) nb += v * v;
  if (!na || !nb) return 0;
  return dot / (Math.sqrt(na) * Math.sqrt(nb));
}

function scoreTenFromSimilarity(sim) { if (sim <= 0) return 0; return Math.round(Math.max(1, Math.min(10, sim * 10)) * 10) / 10; }
function scoreTenFromRating(r) { return Math.round(Math.max(1, Math.min(10, (r / 5) * 10)) * 10) / 10; }

function titleSimilarity(a, b) {
  const wordsA = new Set(String(a || '').toLowerCase().split(/\s+/).filter(Boolean));
  const wordsB = new Set(String(b || '').toLowerCase().split(/\s+/).filter(Boolean));
  if (!wordsA.size || !wordsB.size) return 0;
  let inter = 0;
  for (const w of wordsA) if (wordsB.has(w)) inter++;
  const union = new Set([...wordsA, ...wordsB]).size;
  return union ? inter / union : 0;
}

function recommendContentBased(movieId, topN = 10, minScore = 3.0) {
  const target = MOVIES.find(m => m.id === Number(movieId));
  if (!target) return [];
  const targetVec = Object.fromEntries(target.genres.map(g => [g, 1]));
  const seen = new Set([target.title.toLowerCase().trim()]);
  return MOVIES
    .filter(m => m.id !== target.id)
    .map(m => {
      const vec = Object.fromEntries(m.genres.map(g => [g, 1]));
      const genreSim = cosine(targetVec, vec);
      const titleSim = titleSimilarity(target.title, m.title);
      // Improved: combine genres (70%) + title keywords (30%) instead of genres only
      const combined = 0.7 * genreSim + 0.3 * titleSim;
      const score = scoreTenFromSimilarity(combined);
      return { ...m, score, reason: 'Similar genres and title keywords' };
    })
    .filter(m => m.score >= minScore)
    .filter(m => {
      const key = m.title.toLowerCase().trim();
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    })
    .sort((a, b) => b.score - a.score || a.title.localeCompare(b.title))
    .slice(0, topN);
}

function buildUserRatings() {
  const map = new Map();
  for (const r of RATINGS) {
    if (!map.has(r.user_id)) map.set(r.user_id, new Map());
    map.get(r.user_id).set(r.movie_id, Number(r.rating));
  }
  return map;
}

function recommendCollaborative(userId, topN = 10) {
  const userRatings = buildUserRatings();
  const target = userRatings.get(Number(userId));
  const moviesById = new Map(MOVIES.map(m => [m.id, m]));
  const ratedTitles = new Set();
  if (target) {
    for (const [mid] of target.entries()) {
      const mm = moviesById.get(mid);
      if (mm) ratedTitles.add(mm.title.toLowerCase().trim());
    }
  }

  if (!target) {
    const avg = new Map();
    for (const r of RATINGS) {
      if (!avg.has(r.movie_id)) avg.set(r.movie_id, []);
      avg.get(r.movie_id).push(Number(r.rating));
    }
    return [...avg.entries()]
      .map(([movieId, vals]) => ({ movieId, avg: vals.reduce((a,b)=>a+b,0)/vals.length, count: vals.length }))
      .sort((a,b) => b.avg - a.avg || b.count - a.count)
      .slice(0, topN)
      .map(x => ({ ...moviesById.get(x.movieId), score: scoreTenFromRating(x.avg), reason: 'Popular (cold-start fallback)' }))
      .filter(x => x.id);
  }

  const similarities = [];
  for (const [otherUser, otherRatings] of userRatings.entries()) {
    if (otherUser === Number(userId)) continue;
    const a = Object.fromEntries([...target.entries()].map(([k,v]) => [k,v]));
    const b = Object.fromEntries([...otherRatings.entries()].map(([k,v]) => [k,v]));
    const sim = cosine(a,b);
    if (sim > 0) similarities.push({ sim, otherRatings });
  }

  const scores = new Map();
  const weights = new Map();
  for (const { sim, otherRatings } of similarities) {
    for (const [movieId, rating] of otherRatings.entries()) {
      if (target.has(movieId)) continue;
      scores.set(movieId, (scores.get(movieId) || 0) + sim * Number(rating));
      weights.set(movieId, (weights.get(movieId) || 0) + sim);
    }
  }

  const seenTitles = new Set();
  const ranked = [...scores.entries()]
    .filter(([movieId]) => (weights.get(movieId) || 0) > 0)
    .map(([movieId, total]) => ({
      ...moviesById.get(movieId),
      score: scoreTenFromRating(total / weights.get(movieId)),
      reason: 'Similar users liked this'
    }))
    .filter(x => x.id && !ratedTitles.has((x.title||'').toLowerCase().trim()))
    .filter(x => { const k=(x.title||'').toLowerCase().trim(); if(seenTitles.has(k)) return false; seenTitles.add(k); return true; })
    .sort((a,b) => b.score - a.score || a.title.localeCompare(b.title))
    .slice(0, topN);

  return ranked.length ? ranked : recommendCollaborative(-1, topN);
}

async function loadFromSupabase() {
  const res = await fetch('config.json');
  if (!res.ok) throw new Error('No config.json');
  const config = await res.json();
  const url = String(config.supabaseUrl || '').trim().replace(/\/+$/, '').replace(/\/rest\/v1.*$/i, '');
  const key = String(config.supabasePublishableKey || config.supabaseAnonKey || '').trim();
  if (!url || !key || url.includes('YOUR_') || key.includes('YOUR_')) throw new Error('Supabase not configured');

  const headers = { apikey: key, Authorization: `Bearer ${key}` };
  const [moviesRes, ratingsRes] = await Promise.all([
    fetch(`${url}/rest/v1/movies?select=*`, { headers }),
    fetch(`${url}/rest/v1/ratings?select=*`, { headers })
  ]);
  if (!moviesRes.ok || !ratingsRes.ok) throw new Error('Supabase request failed');
  const movies = await moviesRes.json();
  const ratings = await ratingsRes.json();
  if (!Array.isArray(movies) || !Array.isArray(ratings) || !movies.length) throw new Error('No Supabase data');
  return { movies, ratings, source: 'Supabase' };
}

function renderCards(list, elId) {
  const el = document.getElementById(elId);
  const seen = new Set();
  const unique = list.filter(item => {
    const k = (item.title || '').toLowerCase().trim();
    if (!k || seen.has(k)) return false;
    seen.add(k);
    return true;
  });
  el.innerHTML = unique.map(item => {
    const poster = item.poster_url || '';
    const initials = (item.title.match(/\b\w/g) || []).join('').slice(0, 2).toUpperCase();
    const hue = (item.id * 37) % 360;
    return `
      <article class="movie-card">
        <div class="poster-wrap">
          <img class="poster" src="${poster}" alt="${item.title} poster" loading="lazy" onerror="this.style.display='none'; document.getElementById('ph-${item.id}').style.display='flex';">
          <div class="poster-placeholder" id="ph-${item.id}" style="background: linear-gradient(135deg, hsl(${hue}, 60%, 25%), hsl(${hue}, 60%, 40%)); display:none;">
            <span class="placeholder-initials">${initials}</span>
          </div>
        </div>
        <div class="movie-body">
          <h4 class="movie-title">${item.title}</h4>
          <div class="movie-genres">${(item.genres || []).join(', ')}</div>
          <div class="movie-meta">
            <span class="score">Score: ${item.score}/10</span>
            <span class="reason">${item.reason}</span>
          </div>
        </div>
      </article>`;
  }).join('');
}

function updateFeatured() {
  const movieId = Number(document.getElementById('movieSelect').value);
  const movie = MOVIES.find(m => m.id === movieId) || MOVIES[0];
  if (!movie) return;
  const poster = document.getElementById('featuredPoster');
  poster.onerror = () => { poster.style.display = 'none'; };
  poster.style.display = '';
  poster.src = movie.poster_url || '';
  poster.alt = movie.title + ' poster';
  document.getElementById('featuredTitle').textContent = movie.title;
  document.getElementById('featuredGenres').textContent = (movie.genres || []).join(' | ');
  document.getElementById('heroBg').style.backgroundImage = movie.poster_url ? `url('${movie.poster_url}')` : 'none';
}

async function loadContent() {
  const movieId = document.getElementById('movieSelect').value;
  // Try Flask API first (works on Render/local Flask), fall back to local JS
  try {
    const res = await fetch(\/api/recommend/content/\?top_n=10&min_score=3.0\);
    if (res.ok) {
      const data = await res.json();
      if (data.recommendations && data.recommendations.length) {
        renderCards(data.recommendations.map(m => ({
          ...m,
          id: m.movie_id,
          genres: Array.isArray(m.genres) ? m.genres : String(m.genres || '').split('|')
        })), 'contentResults');
        return;
      }
    }
  } catch (e) { /* fallback to local */ }
  renderCards(recommendContentBased(movieId, 10, 3.0), 'contentResults');
}

async function loadCollaborative() {
  const userId = document.getElementById('userSelect').value;
  try {
    const res = await fetch(\/api/recommend/collaborative/\?top_n=10\);
    if (res.ok) {
      const data = await res.json();
      if (data.recommendations && data.recommendations.length) {
        renderCards(data.recommendations.map(m => ({
          ...m,
          id: m.movie_id,
          genres: Array.isArray(m.genres) ? m.genres : String(m.genres || '').split('|')
        })), 'collabResults');
        return;
      }
    }
  } catch (e) { /* fallback to local */ }
  renderCards(recommendCollaborative(userId, 10), 'collabResults');
}

async function init() {
  let source = 'built-in sample data';
  try {
    const data = await loadFromSupabase();
    const seen = new Set();
    MOVIES = data.movies.map(normalizeMovie).filter(m => {
      const key = m.title.toLowerCase().trim();
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
    RATINGS = data.ratings.map(r => ({ user_id: Number(r.user_id), movie_id: Number(r.movie_id), rating: Number(r.rating) }));
    source = 'Supabase';
  } catch (e) {
    MOVIES = FALLBACK_MOVIES.map(normalizeMovie);
    RATINGS = FALLBACK_RATINGS;
  }

  document.getElementById('dataStatus').textContent = `Data source: ${source}.`;

  const movieSelect = document.getElementById('movieSelect');
  MOVIES.forEach(m => {
    const opt = document.createElement('option');
    opt.value = m.id;
    opt.textContent = `${m.title} (${m.genres.join(', ')})`;
    movieSelect.appendChild(opt);
  });
  movieSelect.addEventListener('change', () => { updateFeatured(); loadContent(); });

  const users = [...new Set(RATINGS.map(r => r.user_id))].sort((a,b)=>a-b);
  const userSelect = document.getElementById('userSelect');
  users.forEach(u => {
    const opt = document.createElement('option');
    opt.value = u;
    opt.textContent = `User ${u}`;
    userSelect.appendChild(opt);
  });

  document.getElementById('contentBtn').addEventListener('click', loadContent);
  document.getElementById('collabBtn').addEventListener('click', loadCollaborative);

  updateFeatured();
  loadContent();
  loadCollaborative();
  loadIntegrationProducts();
}

async function loadIntegrationProducts() {
  const localEl = document.getElementById('localProducts');
  const extEl = document.getElementById('externalProducts');
  const extStatus = document.getElementById('externalProductsStatus');
  if (!localEl || !extEl) return;

  // Our products (local API)
  try {
    const res = await fetch('/api/products');
    if (!res.ok) throw new Error('Local products API unavailable');
    const items = await res.json();
    const list = Array.isArray(items) ? items : (items.products || []);
    localEl.innerHTML = list.slice(0, 12).map(p => 
      <article class="movie-card">
        <div class="movie-body" style="padding:14px">
          <div class="reason" style="margin-bottom:8px"><span class="score">Local API / DB</span></div>
          <h4 class="movie-title"></h4>
          <div class="movie-genres"></div>
          <div class="movie-meta">
            <span class="score">{p.price ?? '-'}</span>
            <span class="reason"></span>
          </div>
        </div>
      </article>).join('') || '<div class="reason">No local products found.</div>';
  } catch (e) {
    localEl.innerHTML = <div class="reason">Local products unavailable: </div>;
  }

  // External partner products (fetched by our backend)
  try {
    extStatus.textContent = 'Loading partner products from backend...';
    const res = await fetch('/api/external/products');
    const data = await res.json();
    if (data.error) {
      extStatus.textContent = Partner API issue: . Local functionality still works.;
    } else {
      extStatus.textContent = Source:  ( items);
    }
    const list = data.products || [];
    extEl.innerHTML = list.map(p => 
      <article class="movie-card">
        <div class="movie-body" style="padding:14px">
          <div class="reason" style="margin-bottom:8px"><span class="score" style="background:rgba(45,212,191,.14);color:#bff7ee">External Partner API</span></div>
          <h4 class="movie-title"></h4>
          <div class="movie-genres"></div>
          <div class="movie-meta">
            <span class="score">{p.price ?? '-'}</span>
            <span class="reason"></span>
          </div>
        </div>
      </article>).join('') || '<div class="reason">No external products returned (partner may have none yet). Integration endpoint works.</div>';
  } catch (e) {
    extStatus.textContent = Partner API unavailable: . Local functionality still works.;
    extEl.innerHTML = '<div class="reason">External products could not be loaded. Local features remain available.</div>';
  }
}

init();
