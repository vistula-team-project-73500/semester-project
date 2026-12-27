const localMovies = {
  1:{movie_id:1,title:"The Matrix",genres:["Action","Sci-Fi"],poster_url:"images/the-matrix.jpg",description:"A hacker discovers reality is a simulation and joins a rebellion against its machine overlords."},
  2:{movie_id:2,title:"John Wick",genres:["Action","Thriller"],poster_url:"images/john-wick.jpg",description:"A retired hitman returns to the underworld to avenge the killing of his dog, a final gift from his wife."},
  3:{movie_id:3,title:"Inception",genres:["Action","Sci-Fi","Thriller"],poster_url:"images/inception.jpg",description:"A skilled thief enters people's dreams to plant an idea, risking everything in layered subconscious heists."},
  4:{movie_id:4,title:"The Notebook",genres:["Romance","Drama"],poster_url:"images/the-notebook.jpg",description:"A young couple from different backgrounds fall deeply in love, but war and class divide them."},
  5:{movie_id:5,title:"Pride and Prejudice",genres:["Romance","Drama"],poster_url:"images/pride-and-prejudice.jpg",description:"A witty romance shaped by class, pride, and first impressions."},
  6:{movie_id:6,title:"Ratatouille",genres:["Animation","Comedy","Family"],poster_url:"images/ratatouille.jpg",description:"A rat with a passion for cooking secretly helps a young kitchen worker become a top Paris chef."},
  7:{movie_id:7,title:"Finding Nemo",genres:["Animation","Adventure","Family"],poster_url:"images/finding-nemo.jpg",description:"A timid clownfish crosses the ocean with a forgetful friend to bring his son home."},
  8:{movie_id:8,title:"Toy Story",genres:["Animation","Adventure","Family"],poster_url:"images/toy-story.jpg",description:"A cowboy toy and a space ranger must work together to get back home."},
  9:{movie_id:9,title:"The Avengers",genres:["Action","Sci-Fi"],poster_url:"images/avengers.jpg",description:"A team of superheroes reunites to stop a powerful villain threatening humanity."},
  10:{movie_id:10,title:"The Dark Knight",genres:["Action","Crime","Drama"],poster_url:"images/the-dark-knight.jpg",description:"Batman faces the Joker as Gotham is pushed into chaos."},
  11:{movie_id:11,title:"Avengers: Endgame",genres:["Action","Sci-Fi","Adventure"],poster_url:"images/avengers-endgame.jpg",description:"The surviving Avengers reunite for one final mission to reverse Thanos' snap and restore the universe."},
  12:{movie_id:12,title:"The Lion King",genres:["Animation","Drama","Family"],poster_url:"images/lion-king.jpg",description:"A lion cub prince returns as an adult to reclaim his place."},
  13:{movie_id:13,title:"Inside Out",genres:["Animation","Comedy","Family"],poster_url:"images/inside-out.jpg",description:"A girl’s emotions come to life as she navigates a difficult move."},
  14:{movie_id:14,title:"The Hangover",genres:["Comedy"],poster_url:"images/the-hangover.jpg",description:"Three friends retrace a wild bachelor party to find the missing groom."},
  15:{movie_id:15,title:"Superbad",genres:["Comedy"],poster_url:"images/superbad.jpg",description:"Two awkward high school friends try to make the most of a wild night before graduation."},
  18:{movie_id:18,title:"Pulp Fiction",genres:["Crime","Drama","Thriller"],poster_url:"images/pulp-fiction.jpg",description:"Interwoven crime stories unfold with dark humor and unforgettable dialogue."},
  19:{movie_id:19,title:"Forrest Gump",genres:["Drama","Romance"],poster_url:"images/forrest-gump.jpg",description:"A kind-hearted man witnesses historic moments while pursuing his lifelong love."},
  20:{movie_id:20,title:"The Shawshank Redemption",genres:["Drama"],poster_url:"images/shawshank-redemption.jpg",description:"A banker sentenced for a crime he didn't commit forms a deep friendship and plans hope."},
  21:{movie_id:21,title:"Gladiator",genres:["Action","Drama","Adventure"],poster_url:"images/gladiator.jpg",description:"A betrayed Roman general becomes a gladiator and fights his way toward justice."},
  22:{movie_id:22,title:"Parasite",genres:["Drama","Thriller"],poster_url:"images/parasite.jpg",description:"A poor family schemes to infiltrate a wealthy household with shocking turns."},
  23:{movie_id:23,title:"Spider-Man: Into the Spider-Verse",genres:["Animation","Action","Adventure"],poster_url:"images/spider-verse.jpg",description:"Miles Morales teams up with Spider-heroes from other dimensions."},
  24:{movie_id:24,title:"Coco",genres:["Animation","Family","Adventure"],poster_url:"images/coco.jpg",description:"A young musician journeys to the Land of the Dead to uncover family history."},
  25:{movie_id:25,title:"Mad Max: Fury Road",genres:["Action","Sci-Fi","Thriller"],poster_url:"images/mad-max-fury-road.jpg",description:"Rebels flee a tyrant in a high-octane chase across a desert wasteland."},
  26:{movie_id:26,title:"La La Land",genres:["Romance","Drama","Comedy"],poster_url:"images/la-la-land.jpg",description:"An aspiring actress and jazz musician fall in love while chasing dreams in LA."},
  27:{movie_id:27,title:"The Grand Budapest Hotel",genres:["Comedy","Drama"],poster_url:"images/grand-budapest-hotel.jpg",description:"A concierge and his protege get caught up in a murder mystery."},
  28:{movie_id:28,title:"Se7en",genres:["Crime","Thriller","Drama"],poster_url:"images/se7en.jpg",description:"Two detectives hunt a serial killer using the seven deadly sins as motive."},
  29:{movie_id:29,title:"The Social Network",genres:["Drama"],poster_url:"images/social-network.jpg",description:"The turbulent founding of Facebook sparks ambition, betrayal, and legal battles."},
  30:{movie_id:30,title:"Dune",genres:["Sci-Fi","Adventure","Drama"],poster_url:"images/dune.jpg",description:"A gifted young noble travels to a dangerous desert planet where destiny collides with power."}
};
const localRatings = [
  {user_id:1,movie_id:1,rating:5},{user_id:1,movie_id:2,rating:4},{user_id:1,movie_id:3,rating:5},{user_id:1,movie_id:7,rating:4},{user_id:1,movie_id:11,rating:5},
  {user_id:2,movie_id:4,rating:5},{user_id:2,movie_id:5,rating:4},{user_id:2,movie_id:12,rating:5},{user_id:2,movie_id:6,rating:3},
  {user_id:3,movie_id:8,rating:5},{user_id:3,movie_id:9,rating:4},{user_id:3,movie_id:15,rating:5},{user_id:3,movie_id:10,rating:4},
  {user_id:4,movie_id:1,rating:4},{user_id:4,movie_id:3,rating:5},{user_id:4,movie_id:6,rating:5},{user_id:4,movie_id:13,rating:4},
  {user_id:5,movie_id:2,rating:5},{user_id:5,movie_id:7,rating:5},{user_id:5,movie_id:14,rating:5},{user_id:5,movie_id:3,rating:4},
  {user_id:6,movie_id:4,rating:4},{user_id:6,movie_id:5,rating:5},{user_id:6,movie_id:12,rating:4},{user_id:6,movie_id:13,rating:3},
  {user_id:7,movie_id:8,rating:4},{user_id:7,movie_id:9,rating:5},{user_id:7,movie_id:10,rating:3},{user_id:7,movie_id:15,rating:4},
  {user_id:8,movie_id:1,rating:5},{user_id:8,movie_id:11,rating:4},{user_id:8,movie_id:2,rating:4},{user_id:8,movie_id:6,rating:5}
];

let moviesById = { ...localMovies };
let ratings = [...localRatings];
let watchlistIds = new Set();
let authToken = localStorage.getItem('authToken') || '';
let currentUser = null;
const savedEmail = localStorage.getItem('savedEmail') || '';
let contentPreset = 'balanced';

const movieSelect = document.getElementById('contentMovie');
const userSelect = document.getElementById('userSelect');
const contentResults = document.getElementById('contentResults');
const collabResults = document.getElementById('collabResults');
const featuredGrid = document.getElementById('featuredGrid');
const statMovies = document.getElementById('statMovies');
const statRatings = document.getElementById('statRatings');
const statUsers = document.getElementById('statUsers');

function authHeaders() {
  return authToken ? { 'Authorization': `Bearer ${authToken}`, 'Content-Type': 'application/json' } : { 'Content-Type': 'application/json' };
}
function saveWatchlistLocal() {
  // only persist guest watchlist when not logged in
  if (!authToken) localStorage.setItem('watchlist', JSON.stringify([...watchlistIds]));
  else localStorage.removeItem('watchlist');
}
function openAuthModal(mode='register') {
  const m = document.getElementById('authModal');
  if (!m) return;
  m.style.display = 'flex';
  document.getElementById('authModalTitle').textContent = mode === 'login' ? 'Log in' : 'Create account';
  document.getElementById('authModalSub').textContent = mode === 'login' ? 'Log in to see your watchlist and personal recommendations.' : 'Create an account to save movies to your watchlist.';
  document.getElementById('authNameWrap').style.display = mode === 'login' ? 'none' : 'block';
  document.getElementById('registerBtn').style.display = mode === 'login' ? 'none' : 'inline-block';
  document.getElementById('loginBtn').style.display = mode === 'login' ? 'inline-block' : 'none';
  const emailInput = document.getElementById('authEmail'); if (emailInput && !emailInput.value) emailInput.value = localStorage.getItem('savedEmail') || '';
  const ms = document.getElementById('authModalStatus'); if (ms) ms.textContent = '';
}
function closeAuthModal() { const m = document.getElementById('authModal'); if (m) m.style.display='none'; }
function renderAuthState() {
  const out = document.getElementById('accountLoggedOut');
  const inn = document.getElementById('accountLoggedIn');
  if (out) out.style.display = currentUser ? 'none' : 'block';
  if (inn) inn.style.display = currentUser ? 'block' : 'none';
  if (currentUser) {
    const n = document.getElementById('accountName'); if (n) n.textContent = currentUser.name || 'User';
    const e = document.getElementById('accountEmail'); if (e) e.textContent = currentUser.email || '';
    const c = document.getElementById('accountWatchlistCount'); if (c) c.textContent = `Watchlist items: ${watchlistIds.size}`;
  }
  const s = document.getElementById('authStatus'); if (s) s.textContent = currentUser ? '' : '';
}
function setAuth(token, user) {
  authToken = token || ''; currentUser = user || null;
  if (authToken) localStorage.setItem('authToken', authToken); else localStorage.removeItem('authToken');
  renderAuthState();
}

function posterUrl(movie) { return movie.poster_url || movie.poster || ''; }
function cardHtml(movie, reason, score) {
  const genres = Array.isArray(movie.genres) ? movie.genres.join(', ') : (movie.genres || '');
  const reasonText = reason || 'Recommended';
  const scoreText = score ?? movie.score ?? '-';
  const desc = movie.description || '';
  const inW = watchlistIds.has(Number(movie.movie_id));
  return `
    <article class="movie-card">
      <div class="poster-wrap"><img class="poster" src="${posterUrl(movie)}" alt="${movie.title} poster" loading="lazy" onerror="this.onerror=null;this.src='https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=500&auto=format&fit=crop';"></div>
      <div class="movie-body">
        <h4 class="movie-title">${movie.title}</h4>
        <p class="movie-desc">${desc}</p>
        <div class="movie-genres">${genres}</div>
        <div class="movie-meta">
          <span class="score">Match ${scoreText}/10</span>
          <button class="watch-btn ${inW ? 'active' : ''}" data-watch-id="${movie.movie_id}">${inW ? '♥ Saved' : '♡ Watchlist'}</button>
        </div>
        <div class="reason" style="margin-top:8px">${reasonText}</div>
      </div>
    </article>`;
}
function renderMovies(target, movies, reasonPrefix='Recommended') {
  if (!target) return;
  target.innerHTML = movies.map(m => cardHtml(m, m.reason || reasonPrefix, m.score)).join('') || '<div class="reason">No recommendations yet.</div>';
  bindWatchButtons(target);
}

function bindWatchButtons(scope=document) {
  scope.querySelectorAll('[data-watch-id]').forEach(btn => {
    btn.onclick = async () => {
      const id = Number(btn.getAttribute('data-watch-id'));
      if (!authToken) {
        openAuthModal('login');
        const ms = document.getElementById('authModalStatus');
        if (ms) ms.textContent = 'Please log in to save movies to your watchlist.';
        return;
      }
      const adding = !watchlistIds.has(id);
      try {
        const res = await fetch(adding ? '/api/watchlist' : `/api/watchlist/${id}`, {
          method: adding ? 'POST' : 'DELETE',
          headers: authHeaders(),
          body: adding ? JSON.stringify({ movie_id: id }) : undefined
        });
        if (res.ok) {
          const data = await res.json();
          watchlistIds = new Set((data.watchlist || []).map(Number));
        } else if (res.status === 401) {
          setAuth('', null);
          watchlistIds = new Set();
          openAuthModal('login');
          return;
        }
      } catch (e) {
        console.error(e);
      }
      refreshAllCards();
      await loadWatchlist();
      await loadPersonal();
    };
  });
}

function refreshAllCards() {
  // re-render current card buttons by toggling classes/text
  document.querySelectorAll('[data-watch-id]').forEach(btn => {
    const id = Number(btn.getAttribute('data-watch-id'));
    const inW = watchlistIds.has(id);
    btn.classList.toggle('active', inW);
    btn.textContent = inW ? '♥ Saved' : '♡ Watchlist';
  });
}

function setStats(moviesCount, ratingsCount, usersCount) {
  statMovies.textContent = moviesCount;
  statRatings.textContent = ratingsCount;
  statUsers.textContent = usersCount;
}

function populateControls(movieList, users) {
  movieSelect.innerHTML = movieList.map(m => `<option value="${m.movie_id}">${m.title}</option>`).join('');
  userSelect.innerHTML = users.map(u => `<option value="${u}">User ${u}</option>`).join('');
}

async function fetchJson(url, options={}) {
  const res = await fetch(url, options);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

async function loadCatalog() {
  try {
    const [moviesRes, statsRes, ratingsRes] = await Promise.all([
      fetchJson('/api/movies'),
      fetchJson('/api/stats').catch(() => null),
      fetchJson('/api/ratings').catch(() => null)
    ]);
    const movieList = moviesRes.movies || [];
    moviesById = {};
    movieList.forEach(m => { moviesById[m.movie_id] = m; });
    if (ratingsRes && ratingsRes.ratings) ratings = ratingsRes.ratings;
    const users = statsRes?.users?.length ? statsRes.users : [...new Set(ratings.map(r => r.user_id))].sort((a,b)=>a-b);
    setStats(movieList.length || Object.keys(localMovies).length, statsRes?.ratings ?? ratings.length, statsRes?.users_count ?? users.length);
    populateControls(movieList.length ? movieList : Object.values(localMovies), users.length ? users : [1,2,3,4,5,6,7,8]);
    return true;
  } catch {
    const movieList = Object.values(localMovies);
    const users = [...new Set(localRatings.map(r => r.user_id))].sort((a,b)=>a-b);
    setStats(movieList.length, localRatings.length, users.length);
    populateControls(movieList, users);
    return false;
  }
}

function explainContent(seed, candidate) {
  const shared = candidate.genres.filter(g => seed.genres.includes(g));
  if (shared.length) return `Similar because both are ${shared.slice(0,2).join(' and ')}`;
  return 'Similar style/metadata';
}

function recommendContentLocal(movieId, preset='balanced') {
  const seed = moviesById[movieId];
  if (!seed) return [];
  const seedGenres = new Set(seed.genres || []);
  const seedText = `${seed.title||''} ${(seed.genres||[]).join(' ')} ${seed.description||''}`.toLowerCase();
  const seedWords = new Set(seedText.split(/[^a-z0-9]+/).filter(w=>w.length>2));
  const weights = preset==='vibe' ? {genre:0.2,text:0.8} : preset==='plot' ? {genre:0.2,text:0.8} : preset==='creator' ? {genre:0.5,text:0.5} : {genre:0.6,text:0.4};
  return Object.values(moviesById).filter(m => m.movie_id !== movieId).map(m => {
    const overlap = (m.genres||[]).filter(g => seedGenres.has(g)).length;
    const union = new Set([...(m.genres||[]), ...(seed.genres||[])]).size || 1;
    const genreSim = overlap/union;
    const words = ( `${m.title||''} ${(m.genres||[]).join(' ')} ${m.description||''}`.toLowerCase().match(/[a-z0-9]+/g) || [] ).filter(w=>w.length>2);
    const textOverlap = words.filter(w=>seedWords.has(w)).length;
    const textSim = textOverlap / Math.max(3, Math.min(seedWords.size || 1, 12));
    const combined = weights.genre*genreSim + weights.text*textSim;
    const score = Math.max(1, Math.min(10, 2 + combined*10));
    return { ...m, score: Number(score.toFixed(1)), reason: explainContent(seed, m) + (preset!=='balanced' ? ` (${preset} focus)` : '') };
  }).sort((a,b)=>b.score-a.score || a.title.localeCompare(b.title)).slice(0,10);
}

function recommendCollaborativeLocal(userId) {
  const byUser = new Map();
  ratings.forEach(r => { if (!byUser.has(r.user_id)) byUser.set(r.user_id, []); byUser.get(r.user_id).push(r.movie_id); });
  const target = new Set(byUser.get(userId) || []);
  if (!target.size) return recommendPopularLocal(10);
  const scores = new Map();
  byUser.forEach((movieIds, otherUser) => {
    if (otherUser === userId) return;
    const other = new Set(movieIds);
    const common = [...target].filter(id => other.has(id)).length;
    if (!common) return;
    movieIds.forEach(id => { if (!target.has(id)) scores.set(id, (scores.get(id)||0)+common); });
  });
  return [...scores.entries()].map(([id,score]) => {
    const m = moviesById[id]; if (!m) return null;
    return { ...m, score: Number(Math.min(9.8, 5 + score).toFixed(1)), reason: 'Users with similar taste liked this' };
  }).filter(Boolean).sort((a,b)=>b.score-a.score).slice(0,10);
}

function recommendPopularLocal(topN=10) {
  const counts = {};
  ratings.forEach(r => { counts[r.movie_id] = (counts[r.movie_id]||0)+1; });
  return Object.values(moviesById).map(m => ({...m, score: Number(Math.min(9.5, 5 + (counts[m.movie_id]||0)*0.4).toFixed(1)), reason: counts[m.movie_id] ? 'Popular/trending' : 'Discovery pick'}))
    .sort((a,b)=>b.score-a.score).slice(0,topN);
}

async function loadContent() {
  const movieId = Number(movieSelect.value);
  try {
    const data = await fetchJson(`/api/recommend/content/${movieId}?top_n=10&preset=${encodeURIComponent(contentPreset)}`);
    renderMovies(contentResults, data.recommendations || [], 'Similar movie');
  } catch {
    // local fallback with simple preset weighting
    const recs = recommendContentLocal(movieId, contentPreset);
    renderMovies(contentResults, recs, 'Similar movie');
  }
}

async function loadCollaborative() {
  const userId = Number(userSelect.value);
  try {
    const data = await fetchJson(`/api/recommend/collaborative/${userId}?top_n=10`);
    renderMovies(collabResults, data.recommendations || [], 'Collaborative');
  } catch {
    renderMovies(collabResults, recommendCollaborativeLocal(userId), 'Collaborative');
  }
}

async function updateFeatured() {
  const userId = Number(userSelect.value) || 1;
  try {
    const data = await fetchJson(`/api/recommend/hybrid/${userId}?top_n=10`);
    renderMovies(featuredGrid, data.recommendations || [], 'Hybrid');
  } catch {
    const hybrid = [...recommendContentLocal(Number(movieSelect.value) || 1).slice(0,5), ...recommendCollaborativeLocal(userId).slice(0,5)];
    const seen = new Set(); const merged = [];
    hybrid.forEach(m => { if (!seen.has(m.movie_id)) { seen.add(m.movie_id); merged.push(m); } });
    renderMovies(featuredGrid, merged.slice(0,10), 'Hybrid');
  }
}

async function loadWatchlist() {
  const target = document.getElementById('watchlistResults');
  if (!target) return;
  if (authToken) {
    try {
      const data = await fetchJson('/api/watchlist', { headers: authHeaders() });
      watchlistIds = new Set((data.watchlist || []).map(Number));
      renderMovies(target, (data.items || []).map(m => ({...m, reason: 'Saved to your watchlist', score: m.score || 8.0})), 'Watchlist');
      renderAuthState();
      return;
    } catch {
      // if session is invalid, clear it
      setAuth('', null);
    }
  }
  watchlistIds = new Set();
  target.innerHTML = '<div class="reason">Log in to see your saved watchlist.</div>';
  renderAuthState();
}

async function loadPersonal() {
  const target = document.getElementById('personalResults');
  if (!target) return;
  try {
    const data = await fetchJson('/api/recommend/personal', { headers: authHeaders() });
    renderMovies(target, data.recommendations || [], 'Personal');
    return;
  } catch { /* fallback */ }
  // local fallback based on watchlist
  if (watchlistIds.size) {
    const merged = [];
    const seen = new Set([...watchlistIds]);
    [...watchlistIds].slice(0,5).forEach(id => {
      recommendContentLocal(id).forEach(r => { if (!seen.has(r.movie_id)) { seen.add(r.movie_id); merged.push({...r, reason:'Personalized: similar to your watchlist'}); } });
    });
    renderMovies(target, merged.slice(0,10), 'Personal');
  } else {
    renderMovies(target, recommendPopularLocal(10).map(m=>({...m, reason:'Popular onboarding pick (cold start)'})), 'Personal');
  }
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
    status.textContent = `Welcome, ${data.user.name}! Account created.`;
    closeAuthModal();
    await loadWatchlist(); await loadPersonal();
  } catch (e) { status.textContent = 'Register failed. Check email/password or API availability.'; }
}
async function login() {
  const email = document.getElementById('authEmail').value.trim();
  const password = document.getElementById('authPassword').value;
  const status = document.getElementById('authModalStatus');
  try {
    const data = await fetchJson('/api/auth/login', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({email,password}) });
    localStorage.setItem('savedEmail', data.user.email || email);
    setAuth(data.token, data.user);
    status.textContent = `Logged in as ${data.user.name}.`;
    closeAuthModal();
    await loadWatchlist(); await loadPersonal();
  } catch (e) { status.textContent = 'Login failed. Check credentials or API availability.'; }
}
async function askAssistant() {
  const input = document.getElementById('assistantInput');
  const replyEl = document.getElementById('assistantReply');
  const target = document.getElementById('assistantResults');
  const message = (input?.value || '').trim();
  if (!message) { if (replyEl) replyEl.textContent = 'Type what you feel like watching first.'; return; }
  if (replyEl) replyEl.textContent = 'Thinking...';
  try {
    const data = await fetchJson('/api/assistant', { method:'POST', headers: authHeaders(), body: JSON.stringify({message}) });
    if (replyEl) replyEl.textContent = data.reply || 'Here are some picks:';
    renderMovies(target, data.recommendations || [], 'AI assistant');
  } catch (e) {
    // local fallback
    const msg = message.toLowerCase();
    const rules = [
      {keys:['laugh','funny','comedy','joke'], genres:['Comedy']},
      {keys:['romantic','love','date'], genres:['Romance','Drama']},
      {keys:['action','fight','exciting'], genres:['Action','Thriller']},
      {keys:['family','kids','children','animated','cartoon'], genres:['Animation','Family']},
      {keys:['scary','thriller','creepy'], genres:['Thriller','Crime']},
      {keys:['space','sci-fi','future'], genres:['Sci-Fi']},
      {keys:['sad','cry','emotional'], genres:['Drama']},
    ];
    let wanted = [];
    for (const r of rules) if (r.keys.some(k=>msg.includes(k))) wanted.push(...r.genres);
    const picks = Object.values(moviesById).filter(m => wanted.length ? m.genres.some(g=>wanted.includes(g)) : true)
      .slice(0,6).map(m => ({...m, score:8.0, reason: wanted.length ? `Matches your mood: ${wanted.slice(0,2).join(', ')}` : 'Popular pick'}));
    if (replyEl) replyEl.textContent = wanted.length ? `Here’s what can suit you (based on: ${wanted.slice(0,3).join(', ')}):` : "Here are a few picks:";
    renderMovies(target, picks, 'AI assistant');
  }
}

async function logout() {
  setAuth('', null);
  watchlistIds = new Set();
  localStorage.removeItem('watchlist');
  renderAuthState();
  await loadWatchlist();
  await loadPersonal();
}

async function restoreSession() {
  if (!authToken) return;
  try {
    const data = await fetchJson('/api/auth/me', { headers: authHeaders() });
    currentUser = data.user;
    setAuth(authToken, currentUser);
    watchlistIds = new Set((data.user.watchlist || []).map(Number));
  } catch {
    // invalid/expired session
    setAuth('', null);
    watchlistIds = new Set();
  }
}

async function init() {
  await loadCatalog();
  await restoreSession();
  document.getElementById('contentBtn').addEventListener('click', async () => { await loadContent(); await updateFeatured(); });
  document.getElementById('collabBtn').addEventListener('click', async () => { await loadCollaborative(); await updateFeatured(); });
  document.getElementById('personalBtn').addEventListener('click', loadPersonal);
  document.getElementById('registerBtn').addEventListener('click', register);
  document.getElementById('loginBtn').addEventListener('click', login);
  document.getElementById('logoutBtn').addEventListener('click', logout);
  const openReg=document.getElementById('openRegisterBtn'); if(openReg) openReg.addEventListener('click', ()=>openAuthModal('register'));
  const openLog=document.getElementById('openLoginBtn'); if(openLog) openLog.addEventListener('click', ()=>openAuthModal('login'));
  const closeM=document.getElementById('closeAuthModal'); if(closeM) closeM.addEventListener('click', closeAuthModal);
  const modal=document.getElementById('authModal'); if(modal) modal.addEventListener('click', (e)=>{ if(e.target===modal) closeAuthModal(); });
  const aBtn=document.getElementById('assistantBtn'); if(aBtn) aBtn.addEventListener('click', askAssistant);
  const aInput=document.getElementById('assistantInput'); if(aInput) aInput.addEventListener('keydown', (e)=>{ if(e.key==='Enter'){ e.preventDefault(); askAssistant(); } });
  document.querySelectorAll('[data-preset]').forEach(btn => {
    btn.addEventListener('click', async () => {
      contentPreset = btn.getAttribute('data-preset') || 'balanced';
      document.querySelectorAll('[data-preset]').forEach(b => b.classList.toggle('active', b===btn));
      await loadContent();
    });
  });
  const defPreset = document.querySelector('[data-preset="balanced"]'); if (defPreset) defPreset.classList.add('active');
  document.getElementById('contentMovie').addEventListener('change', async () => { await loadContent(); await updateFeatured(); });
  document.getElementById('userSelect').addEventListener('change', async () => { await loadCollaborative(); await updateFeatured(); });
  renderAuthState();
  await loadContent();
  await loadCollaborative();
  await updateFeatured();
  await loadWatchlist();
  await loadPersonal();
}

init();
