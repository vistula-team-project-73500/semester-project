import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from recommender import get_all_users, load_movies, load_ratings, recommend_collaborative, recommend_content_based

MOVIES = load_movies()
RATINGS = load_ratings()

HTML = """<!DOCTYPE html>
<html lang='en'>
<head>
  <meta charset='UTF-8'>
  <meta name='viewport' content='width=device-width, initial-scale=1.0'>
  <title>Movie Recommendation Demo</title>
  <style>
    :root {
      --bg: #071a24;
      --bg2: #0d2a36;
      --panel: rgba(10, 35, 48, 0.88);
      --panel2: #113545;
      --line: rgba(120, 200, 210, 0.18);
      --text: #ecf9fb;
      --muted: #9ec3cb;
      --teal: #2dd4bf;
      --blue: #38bdf8;
      --accent: linear-gradient(135deg, #2dd4bf, #38bdf8);
      --shadow: 0 16px 40px rgba(0,0,0,.28);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Segoe UI", Tahoma, Geneva, Verdana, sans-serif;
      color: var(--text);
      background:
        radial-gradient(circle at top right, rgba(56,189,248,.18), transparent 30%),
        radial-gradient(circle at left 20%, rgba(45,212,191,.14), transparent 25%),
        linear-gradient(180deg, #06151d 0%, var(--bg) 100%);
      min-height: 100vh;
    }
    .hero {
      position: relative;
      min-height: 320px;
      display: flex;
      align-items: flex-end;
      overflow: hidden;
      border-bottom: 1px solid var(--line);
      background: #0a2230;
    }
    .hero-bg {
      position: absolute; inset: 0;
      background-size: cover; background-position: center;
      filter: saturate(.9) brightness(.55);
      transform: scale(1.02);
    }
    .hero-overlay {
      position: absolute; inset: 0;
      background: linear-gradient(90deg, rgba(6,21,29,.96) 0%, rgba(6,21,29,.72) 45%, rgba(6,21,29,.35) 100%),
                  linear-gradient(180deg, rgba(6,21,29,.1) 0%, rgba(6,21,29,.85) 100%);
    }
    .hero-content {
      position: relative; z-index: 2;
      max-width: 1200px; width: 100%; margin: 0 auto; padding: 40px 24px;
      display: grid; grid-template-columns: 1.4fr .8fr; gap: 24px; align-items: end;
    }
    .eyebrow { color: var(--teal); font-weight: 700; letter-spacing: .12em; text-transform: uppercase; font-size: 12px; margin-bottom: 10px; }
    h1 { margin: 0; font-size: clamp(2rem, 5vw, 3.5rem); line-height: 1.05; }
    .hero p { color: #d3e8ec; max-width: 720px; line-height: 1.7; }
    .hero-meta { display:flex; gap:10px; flex-wrap:wrap; margin-top: 18px; }
    .pill { padding: 8px 12px; border-radius: 999px; background: rgba(45,212,191,.12); border: 1px solid rgba(45,212,191,.25); color: #bff7ee; font-size: 13px; font-weight: 600; }
    .featured-card {
      background: rgba(9, 31, 42, .72); border: 1px solid var(--line); border-radius: 18px; padding: 18px;
      backdrop-filter: blur(8px); box-shadow: var(--shadow);
    }
    .featured-card img { width: 100%; max-width: 220px; border-radius: 14px; display:block; box-shadow: 0 10px 28px rgba(0,0,0,.35); }
    .featured-title { margin: 14px 0 4px; font-size: 1.1rem; font-weight: 700; }
    .featured-genres { color: var(--muted); font-size: 14px; }
    .wrap { max-width: 1200px; margin: 0 auto; padding: 28px 24px 50px; }
    .section-title { display:flex; justify-content:space-between; align-items:end; gap:16px; margin: 10px 0 18px; flex-wrap:wrap; }
    .section-title h2 { margin:0; font-size: 1.5rem; }
    .section-title p { margin:6px 0 0; color: var(--muted); }
    .grid { display:grid; grid-template-columns: 1fr 1fr; gap: 22px; }
    .panel {
      background: var(--panel); border: 1px solid var(--line); border-radius: 20px; padding: 22px; box-shadow: var(--shadow);
    }
    .panel-header { display:flex; align-items:center; gap:12px; margin-bottom: 16px; }
    .icon {
      width: 42px; height: 42px; border-radius: 12px; background: rgba(45,212,191,.12); color: var(--teal);
      display:grid; place-items:center; font-weight: 800; border: 1px solid rgba(45,212,191,.2);
    }
    .panel h3 { margin:0; font-size: 1.2rem; }
    .panel .sub { margin:4px 0 0; color: var(--muted); font-size: 14px; }
    label { display:block; font-weight: 600; margin-bottom: 8px; color: #d8eff2; }
    select, button {
      width: 100%; padding: 12px 14px; font-size: 14px; border-radius: 12px; border: 1px solid var(--line);
    }
    select { background: #0b2733; color: var(--text); margin-bottom: 12px; }
    select:focus { outline: 2px solid rgba(56,189,248,.25); border-color: var(--blue); }
    button {
      background: var(--accent); color: #04252a; border: none; cursor: pointer; font-weight: 800; margin-bottom: 18px;
      box-shadow: 0 8px 20px rgba(45,212,191,.18);
    }
    button:hover { filter: brightness(1.06); }
    .cards { display:grid; gap: 14px; }
    .movie-card {
      display:grid; grid-template-columns: 86px 1fr; gap: 14px; align-items: stretch;
      background: rgba(17, 53, 69, .75); border: 1px solid var(--line); border-radius: 16px; overflow: hidden;
    }
    .poster { width: 86px; height: 128px; object-fit: cover; background: #163a4a; display:block; }
    .movie-body { padding: 12px 12px 12px 0; }
    .movie-title { font-weight: 700; margin: 0 0 6px; font-size: 1rem; }
    .movie-genres { color: var(--muted); font-size: 13px; margin-bottom: 10px; }
    .movie-meta { display:flex; gap:8px; flex-wrap:wrap; align-items:center; }
    .score { background: rgba(56,189,248,.14); color: #9ee7ff; border: 1px solid rgba(56,189,248,.2); padding: 5px 8px; border-radius: 999px; font-size: 12px; font-weight: 700; }
    .reason { color: #b9d7dd; font-size: 12px; }
    .footer {
      margin-top: 24px; padding: 18px 20px; border-radius: 16px; background: rgba(10,35,48,.7); border: 1px solid var(--line); color: var(--muted);
    }
    code { color: #9ee7ff; }
    @media (max-width: 900px) {
      .hero-content, .grid { grid-template-columns: 1fr; }
      .featured-card img { max-width: 180px; }
    }
  </style>
</head>
<body>
  <section class="hero">
    <div class="hero-bg" id="heroBg"></div>
    <div class="hero-overlay"></div>
    <div class="hero-content">
      <div>
        <div class="eyebrow">Team Project IT · Machine Learning</div>
        <h1>Movie Recommendation System</h1>
        <p>Discover movies using two recommendation approaches: content-based filtering by genre similarity and collaborative filtering based on similar users' ratings.</p>
        <div class="hero-meta">
          <span class="pill">Student ID: 73500</span>
          <span class="pill">Student ID: 72786</span>
          <span class="pill">Blue-Teal Demo</span>
        </div>
      </div>
      <div class="featured-card">
        <img id="featuredPoster" alt="Featured movie poster">
        <div class="featured-title" id="featuredTitle">Selected movie</div>
        <div class="featured-genres" id="featuredGenres"></div>
      </div>
    </div>
  </section>

  <div class="wrap">
    <div class="section-title">
      <div>
        <h2>Recommendation Dashboard</h2>
        <p>Choose a movie or user and generate personalized recommendations.</p>
      </div>
    </div>

    <div class="grid">
      <div class="panel">
        <div class="panel-header">
          <div class="icon">CB</div>
          <div>
            <h3>Content-Based Filtering</h3>
            <p class="sub">Finds movies with similar genres.</p>
          </div>
        </div>
        <label for="movieSelect">Choose a movie</label>
        <select id="movieSelect"></select>
        <button onclick="loadContent()">Recommend Similar Movies</button>
        <div id="contentResults" class="cards"></div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div class="icon">CF</div>
          <div>
            <h3>Collaborative Filtering</h3>
            <p class="sub">Uses ratings from similar users.</p>
          </div>
        </div>
        <label for="userSelect">Choose a user</label>
        <select id="userSelect"></select>
        <button onclick="loadCollaborative()">Recommend For User</button>
        <div id="collabResults" class="cards"></div>
      </div>
    </div>

    <div class="footer">
      API endpoints: <code>/api/movies</code>, <code>/api/users</code>, <code>/api/recommend/content?movie_id=1</code>, <code>/api/recommend/collaborative?user_id=1</code>
    </div>
  </div>

<script>
let movies = [];

function movieCard(item) {
  const genres = (item.genres || []).join(', ');
  const poster = item.poster_url || '';
  return `
    <article class="movie-card">
      <img class="poster" src="${poster}" alt="${item.title} poster" loading="lazy" onerror="this.style.display='none'">
      <div class="movie-body">
        <h4 class="movie-title">${item.title}</h4>
        <div class="movie-genres">${genres}</div>
        <div class="movie-meta">
          <span class="score">Score: ${item.score}/10</span>
          <span class="reason">${item.reason}</span>
        </div>
      </div>
    </article>`;
}

function render(list, elId) {
  const el = document.getElementById(elId);
  el.innerHTML = list.map(movieCard).join('');
}

function updateFeatured() {
  const movieId = Number(document.getElementById('movieSelect').value);
  const movie = movies.find(m => m.movie_id === movieId) || movies[0];
  if (!movie) return;
  document.getElementById('featuredPoster').src = movie.poster_url || '';
  document.getElementById('featuredPoster').alt = movie.title + ' poster';
  document.getElementById('featuredTitle').textContent = movie.title;
  document.getElementById('featuredGenres').textContent = (movie.genres || []).join(' • ');
  document.getElementById('heroBg').style.backgroundImage = `url('${movie.poster_url || ''}')`;
}

async function init() {
  movies = await (await fetch('/api/movies')).json();
  const users = await (await fetch('/api/users')).json();

  const movieSelect = document.getElementById('movieSelect');
  movies.forEach(m => {
    const opt = document.createElement('option');
    opt.value = m.movie_id;
    opt.textContent = `${m.title} (${m.genres.join(', ')})`;
    movieSelect.appendChild(opt);
  });
  movieSelect.addEventListener('change', () => { updateFeatured(); loadContent(); });

  const userSelect = document.getElementById('userSelect');
  users.forEach(u => {
    const opt = document.createElement('option');
    opt.value = u;
    opt.textContent = `User ${u}`;
    userSelect.appendChild(opt);
  });

  updateFeatured();
  loadContent();
  loadCollaborative();
}

async function loadContent() {
  const movieId = document.getElementById('movieSelect').value;
  const data = await (await fetch(`/api/recommend/content?movie_id=${movieId}`)).json();
  render(data, 'contentResults');
}

async function loadCollaborative() {
  const userId = document.getElementById('userSelect').value;
  const data = await (await fetch(`/api/recommend/collaborative?user_id=${userId}`)).json();
  render(data, 'collabResults');
}

init();
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html):
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        try:
            if path == "/":
                return self._send_html(HTML)
            if path == "/api/movies":
                return self._send_json(list(MOVIES.values()))
            if path == "/api/users":
                return self._send_json(get_all_users(RATINGS))
            if path == "/api/recommend/content":
                movie_id = int(qs.get("movie_id", [1])[0])
                return self._send_json(recommend_content_based(movie_id, MOVIES))
            if path == "/api/recommend/collaborative":
                user_id = int(qs.get("user_id", [1])[0])
                return self._send_json(recommend_collaborative(user_id, MOVIES, RATINGS))
            self._send_json({"error": "Not found"}, status=404)
        except Exception as e:
            self._send_json({"error": str(e)}, status=400)

    def log_message(self, format, *args):
        print(f"[{self.log_date_time_string()}] {self.address_string()} - {format % args}")


def run(host="127.0.0.1", port=8000):
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Recommendation demo running at http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


if __name__ == "__main__":
    run()
