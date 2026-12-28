import os
import json
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
import uuid
import urllib.request, urllib.parse

from recommender import (
    load_movies,
    load_ratings,
    recommend_content_based,
    recommend_collaborative,
    recommend_hybrid,
    get_all_users,
    DatabaseManager,
    AIAssistant,
)

app = Flask(__name__, static_folder=".", static_url_path="")
CORS(app)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-change-me')
_token_serializer = URLSafeTimedSerializer(app.config['SECRET_KEY'])

# In-memory fallback stores (used when Supabase is not configured)
USERS = {}       # email -> user dict
WATCHLIST = {}   # user_id -> set(movie_ids)
TOKENS = {}      # token -> user_id (simple fallback)

# --- Load config (env vars take priority, then config.json) ---
BASE_DIR = Path(__file__).resolve().parent

def _load_config():
    cfg = {
        "supabaseUrl": os.environ.get("SUPABASE_URL", ""),
        "supabaseKey": os.environ.get("SUPABASE_KEY", os.environ.get("SUPABASE_ANON_KEY", "")),
    }
    config_path = BASE_DIR / "config.json"
    if config_path.exists():
        try:
            file_cfg = json.loads(config_path.read_text(encoding="utf-8"))
            # don't override env vars
            for k in ("supabaseUrl", "supabaseKey", "supabasePublishableKey"):
                if not cfg.get("supabaseKey") and k in ("supabaseKey", "supabasePublishableKey"):
                    cfg["supabaseKey"] = file_cfg.get(k, "")
                if not cfg.get("supabaseUrl"):
                    cfg["supabaseUrl"] = file_cfg.get("supabaseUrl", "")
        except Exception:
            pass
    return cfg

CONFIG = _load_config()

TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "")
TMDB_BASE = "https://api.themoviedb.org/3"
TMDB_IMG = "https://image.tmdb.org/t/p/w500"

def _tmdb_get(path, params=None):
    if not TMDB_API_KEY:
        raise RuntimeError("TMDB_API_KEY is not configured")
    params = dict(params or {})
    params["api_key"] = TMDB_API_KEY
    url = f"{TMDB_BASE}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Accept":"application/json","User-Agent":"MovieMind/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))

def _tmdb_movie_to_local(d, movie_id):
    genres = [g.get("name") for g in d.get("genres", []) if g.get("name")] or ["Movie"]
    overview = (d.get("overview") or "").strip()
    poster = (TMDB_IMG + d["poster_path"]) if d.get("poster_path") else ""
    credits = d.get("credits", {}) or {}
    director = ", ".join([c.get("name") for c in credits.get("crew", []) if c.get("job") == "Director" and c.get("name")][:2])
    cast = ", ".join([c.get("name") for c in credits.get("cast", []) if c.get("name")][:4])
    keywords = [k.get("name") for k in ((d.get("keywords") or {}).get("keywords") or []) if k.get("name")][:8]
    movie = {
        "movie_id": int(movie_id),
        "title": d.get("title") or d.get("name") or "Untitled",
        "genres": genres[:3],
        "poster_url": poster,
        "description": (overview or "").strip(),
    }
    profile = {
        "year": int((d.get("release_date") or "0000")[:4] or 0),
        "director": director,
        "cast": cast,
        "mood": "",
        "pacing": "",
        "themes": "",
        "style": "",
        "tags": keywords,
        "popularity": round(float(d.get("popularity") or 0), 2),
        "tmdb_id": d.get("id"),
    }
    return movie, profile

DB = DatabaseManager(CONFIG.get("supabaseUrl"), CONFIG.get("supabaseKey"))
DB.connect()
AI = AIAssistant()

def _make_token(user_id):
    return _token_serializer.dumps({"uid": user_id})

def _user_from_request():
    auth = request.headers.get("Authorization", "")
    token = ""
    if auth.lower().startswith("bearer "):
        token = auth.split(" ", 1)[1].strip()
    if not token:
        token = request.args.get("token", "")
    if not token:
        return None
    try:
        data = _token_serializer.loads(token, max_age=60*60*24*30)
        uid = data.get("uid")
    except Exception:
        return None
    # DB-backed
    if DB._connected:
        try:
            res = DB._supabase.table("app_users").select("*").eq("id", uid).limit(1).execute()
            if res.data:
                u = res.data[0]
                u.pop("password_hash", None)
                return u
        except Exception:
            pass
    for u in USERS.values():
        if u.get("id") == uid:
            safe = dict(u); safe.pop("password_hash", None); return safe
    return None

def _get_watchlist_ids(user_id):
    if DB._connected:
        try:
            res = DB._supabase.table("watchlist").select("movie_id").eq("user_id", user_id).execute()
            return [int(r["movie_id"]) for r in (res.data or [])]
        except Exception:
            pass
    return sorted(list(WATCHLIST.get(user_id, set())))

def _resolve_watchlist_movie_id(movie_id: int) -> int:
    """Ensure movie exists in DB for watchlist FK; return local movie_id."""
    mid = int(movie_id)
    movies = _get_movies()
    if mid in movies:
        return mid
    # If TMDB mode/id, import into DB so FK constraints are satisfied
    if TMDB_API_KEY:
        try:
            imported = _tmdb_import_to_db(mid)
            if imported and imported.get("movie_id"):
                return int(imported["movie_id"])
        except Exception:
            pass
    return mid

def _add_watchlist(user_id, movie_id):
    movie_id = _resolve_watchlist_movie_id(int(movie_id))
    if DB._connected:
        try:
            DB._supabase.table("watchlist").upsert({"user_id": user_id, "movie_id": int(movie_id)}).execute()
            return _get_watchlist_ids(user_id)
        except Exception as e:
            print(f"[watchlist] DB add failed, using memory fallback: {e}")
    WATCHLIST.setdefault(user_id, set()).add(int(movie_id))
    return sorted(list(WATCHLIST.get(user_id, set())))

def _remove_watchlist(user_id, movie_id):
    mid = int(movie_id)
    # also try to resolve TMDB id to local imported movie id
    candidates = {mid}
    movies = _get_movies()
    if mid in movies:
        m = movies[mid]
        if m.get("tmdb_id"): candidates.add(int(m["tmdb_id"]))
    else:
        # mid might be a TMDB id; find local movie row
        for m in movies.values():
            try:
                if int(m.get("tmdb_id") or 0) == mid:
                    candidates.add(int(m["movie_id"]))
            except Exception:
                pass
    if DB._connected:
        try:
            for cid in candidates:
                DB._supabase.table("watchlist").delete().eq("user_id", user_id).eq("movie_id", int(cid)).execute()
            return _get_watchlist_ids(user_id)
        except Exception:
            pass
    for cid in candidates:
        WATCHLIST.setdefault(user_id, set()).discard(int(cid))
    return sorted(list(WATCHLIST.get(user_id, set())))


# --- Data (CSV fallback, enriched by DB when available) ---
MOVIES = load_movies()
RATINGS = load_ratings()

def _get_movies():
    # Prefer DB if connected and has data
    if DB._connected:
        try:
            rows = DB.get_all_movies()
            if rows:
                # normalize shape
                movies = {}
                for row in rows:
                    mid = row.get("id") or row.get("movie_id")
                    if mid is None:
                        continue
                    genres = row.get("genres") or []
                    if isinstance(genres, str):
                        genres = [g for g in genres.split("|") if g]
                    movies[int(mid)] = {
                        "movie_id": int(mid),
                        "title": row.get("title", ""),
                        "genres": genres,
                        "poster_url": row.get("poster_url", ""),
                        "description": row.get("description", ""),
                    }
                if movies:
                    return movies
        except Exception:
            pass
    return MOVIES


def _get_ratings():
    return RATINGS


# --- Pages ---
@app.get("/")
def index():
    # Serve the static demo page if present
    index_path = BASE_DIR / "index.html"
    if index_path.exists():
        return send_from_directory(BASE_DIR, "index.html")
    return jsonify({
        "message": "Movie Recommendation API",
        "docs": "/api/health",
        "endpoints": [
            "/api/movies",
            "/api/ratings",
            "/api/recommend/content/<movie_id>",
            "/api/recommend/collaborative/<user_id>",
            "/api/recommend/hybrid/<user_id>",
            "/api/stats",
            "/api/health",
        ]
    })


@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "movie-recommendation-api",
        "database": "supabase" if DB._connected else "csv-fallback",
        "supabase_configured": bool(CONFIG.get("supabaseUrl") and CONFIG.get("supabaseKey")),
        "supabase_error": DB._last_error,
        "tmdb_configured": bool(TMDB_API_KEY),
        "movies_loaded": len(_get_movies()),
        "ratings_loaded": len(_get_ratings()),
    })


@app.get("/api/movies")
def api_movies():
    movies = list(_get_movies().values())
    return jsonify({"movies": movies, "total": len(movies)})


@app.get("/api/ratings")
def api_ratings():
    ratings = _get_ratings()
    return jsonify({"ratings": ratings, "total": len(ratings)})


@app.get("/api/users")
def api_users():
    ratings = _get_ratings()
    return jsonify({"users": get_all_users(ratings), "total": len(get_all_users(ratings))})



@app.get("/api/tmdb/popular")
def api_tmdb_popular():
    if not TMDB_API_KEY:
        return jsonify({"results": [], "error": "TMDB_API_KEY is not configured on the server."}), 400
    try:
        data = _tmdb_get("/movie/popular", {"page": 1})
        results = [_tmdb_card(m) for m in (data.get("results") or [])[:20]]
        return jsonify({"results": results})
    except Exception as e:
        return jsonify({"results": [], "error": str(e)}), 500



@app.get("/api/tmdb/genres")
def api_tmdb_genres():
    if not TMDB_API_KEY:
        return jsonify({"genres": [], "error": "TMDB_API_KEY is not configured on the server."}), 400
    try:
        data = _tmdb_get("/genre/movie/list", {"language": "en-US"})
        return jsonify({"genres": data.get("genres", [])})
    except Exception as e:
        return jsonify({"genres": [], "error": str(e)}), 500


@app.get("/api/tmdb/discover")
def api_tmdb_discover():
    if not TMDB_API_KEY:
        return jsonify({"results": [], "error": "TMDB_API_KEY is not configured on the server."}), 400
    genre = request.args.get("genre", "").strip()
    year = request.args.get("year", "").strip()
    sort_by = request.args.get("sort_by", "popularity.desc").strip() or "popularity.desc"
    page = request.args.get("page", "1").strip() or "1"
    # whitelist sort options
    allowed_sorts = {"popularity.desc","popularity.asc","vote_average.desc","vote_average.asc","primary_release_date.desc","primary_release_date.asc","revenue.desc"}
    if sort_by not in allowed_sorts:
        sort_by = "popularity.desc"
    params = {"include_adult": "false", "include_video": "false", "language": "en-US", "page": page, "sort_by": sort_by}
    if genre:
        params["with_genres"] = genre
    if year:
        # support year or decade like 1990s? keep simple numeric year
        if len(year) == 4 and year.isdigit():
            params["primary_release_year"] = year
    try:
        data = _tmdb_get("/discover/movie", params)
        results = [_tmdb_card(m) for m in (data.get("results") or [])]
        return jsonify({"results": results, "page": data.get("page", 1), "total_pages": data.get("total_pages", 1)})
    except Exception as e:
        return jsonify({"results": [], "error": str(e)}), 500


@app.get("/api/tmdb/catalog")
def api_tmdb_catalog():
    if not TMDB_API_KEY:
        return jsonify({"sections": [], "error": "TMDB_API_KEY is not configured on the server."}), 400
    try:
        # small curated genre set
        genres = [
            ("Popular", None),
            ("Action", 28),
            ("Comedy", 35),
            ("Drama", 18),
            ("Horror", 27),
            ("Romance", 10749),
            ("Sci-Fi", 878),
            ("Animation", 16),
        ]
        sections = []
        for name, gid in genres:
            if gid is None:
                data = _tmdb_get("/movie/popular", {"page": 1})
            else:
                data = _tmdb_get("/discover/movie", {"with_genres": gid, "sort_by":"popularity.desc", "page": 1, "include_adult":"false"})
            items = [_tmdb_card(m) for m in (data.get("results") or [])[:12]]
            sections.append({"name": name, "results": items})
        return jsonify({"sections": sections})
    except Exception as e:
        return jsonify({"sections": [], "error": str(e)}), 500

@app.get("/api/tmdb/movie/<int:tmdb_id>")
def api_tmdb_movie(tmdb_id):
    if not TMDB_API_KEY:
        return jsonify({"error": "TMDB_API_KEY is not configured on the server."}), 400
    try:
        _, card = _tmdb_movie_full(tmdb_id)
        return jsonify({"movie": card})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.get("/api/tmdb/recommend/<int:tmdb_id>")
def api_tmdb_recommend(tmdb_id):
    if not TMDB_API_KEY:
        return jsonify({"error": "TMDB_API_KEY is not configured on the server."}), 400
    preset = (request.args.get("preset") or "balanced").strip().lower()
    top_n = max(1, min(request.args.get("top_n", default=10, type=int), 20))
    try:
        details, seed = _tmdb_movie_full(tmdb_id)
        # gather candidates from TMDB recommendations + similar
        candidates = []
        for src in [details.get("recommendations", {}).get("results", []), details.get("similar", {}).get("results", [])]:
            for m in src:
                if m.get("id") and m.get("id") != tmdb_id:
                    candidates.append(m)
        # de-dup
        seen = set()
        uniq = []
        for m in candidates:
            if m["id"] in seen: continue
            seen.add(m["id"]); uniq.append(m)

        seed_genres = set(seed.get("genres", []))
        seed_genre_ids = set()
        genre_name_to_id = {"Action":28,"Adventure":12,"Animation":16,"Comedy":35,"Crime":80,"Documentary":99,"Drama":18,"Family":10751,"Fantasy":14,"History":36,"Horror":27,"Music":10402,"Mystery":9648,"Romance":10749,"Science Fiction":878,"Sci-Fi":878,"TV Movie":10770,"Thriller":53,"War":10752,"Western":37}
        for g in seed_genres:
            if g in genre_name_to_id: seed_genre_ids.add(genre_name_to_id[g])
        seed_kw = set([k.lower() for k in seed.get("keywords", [])])
        seed_title_words = set([w for w in ''.join(ch if ch.isalnum() else ' ' for ch in (seed.get("title") or "").lower()).split() if len(w) > 2])

        # explicit weights per preset (sum ~= 1.0 for main signals)
        preset_weights = {
            "balanced": {"genre": 0.30, "keywords": 0.20, "title": 0.05, "rating": 0.25, "popularity": 0.10, "quality_penalty": 0.10},
            "plot":     {"genre": 0.15, "keywords": 0.40, "title": 0.10, "rating": 0.20, "popularity": 0.05, "quality_penalty": 0.10},
            "vibe":     {"genre": 0.40, "keywords": 0.10, "title": 0.00, "rating": 0.20, "popularity": 0.20, "quality_penalty": 0.10},
            "creator":  {"genre": 0.20, "keywords": 0.05, "title": 0.05, "rating": 0.30, "popularity": 0.30, "quality_penalty": 0.10},
            "unusual":  {"genre": 0.15, "keywords": 0.30, "title": 0.05, "rating": 0.25, "popularity": -0.10, "quality_penalty": 0.10},
        }
        w = preset_weights.get(preset, preset_weights["balanced"])

        scored = []
        for m in uniq:
            card = _tmdb_card(m)
            genre_ids = set(m.get("genre_ids") or [])
            genre_overlap = len(seed_genre_ids & genre_ids) if seed_genre_ids else 0
            genre_score = min(1.0, genre_overlap / max(1, min(len(seed_genre_ids), 3))) if seed_genre_ids else 0.3

            title_words = set([w for w in ''.join(ch if ch.isalnum() else ' ' for ch in (card.get("title") or "").lower()).split() if len(w) > 2])
            overview_words = set([w for w in ''.join(ch if ch.isalnum() else ' ' for ch in (card.get("description") or "").lower()).split() if len(w) > 3])
            kw_overlap = len(seed_kw & overview_words)
            title_overlap = len(seed_title_words & title_words)

            keyword_score = min(1.0, kw_overlap / 4.0)
            title_score = min(1.0, title_overlap / 2.0)

            vote_avg = float(m.get("vote_average") or 0)
            vote_count = float(m.get("vote_count") or 0)
            rating_score = max(0.0, min(1.0, (vote_avg - 4.0) / 5.0))  # 4.0->0, 9.0->1
            popularity = min(1.0, float(m.get("popularity") or 0) / 100.0)

            # quality penalty for weakly rated / low-confidence movies
            quality = 1.0
            if vote_avg and vote_avg < 5.5:
                quality -= 0.35
            if vote_avg and vote_avg < 4.5:
                quality -= 0.25
            if vote_count < 50:
                quality -= 0.10
            quality = max(0.2, min(1.0, quality))

            base = (
                (genre_score * w["genre"]) +
                (keyword_score * w["keywords"]) +
                (title_score * w["title"]) +
                (rating_score * w["rating"]) +
                (popularity * w["popularity"]) +
                (quality * w["quality_penalty"])
            )
            # normalize to 0..10 with less inflation
            final_score = max(1.0, min(9.7, (base * 9.5)))
            # extra guard: clearly bad movies cannot look like perfect matches
            if vote_avg and vote_avg < 5.0:
                final_score = min(final_score, 5.8)
            if vote_avg and vote_avg < 4.0:
                final_score = min(final_score, 4.2)

            reasons = {
                "plot": "Similar plot/themes",
                "vibe": "Similar vibe/genre",
                "creator": "Similar style/popular match",
                "unusual": "More unusual pick",
                "balanced": f"Similar to {seed.get('title')}"
            }
            card["score"] = round(final_score, 1)
            card["reason"] = reasons.get(preset, reasons["balanced"])
            scored.append(card)
        scored.sort(key=lambda x: (-x.get("score",0), -(float(x.get("vote_average") or 0)), -(float(x.get("popularity") or 0))))
        return jsonify({"movie": seed, "preset": preset, "recommendations": scored[:top_n], "source": "tmdb"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.get("/api/tmdb/blend")
def api_tmdb_blend():
    if not TMDB_API_KEY:
        return jsonify({"error": "TMDB_API_KEY is not configured on the server."}), 400
    a = request.args.get("movie_a", type=int)
    b = request.args.get("movie_b", type=int)
    top_n = max(1, min(request.args.get("top_n", default=10, type=int), 20))
    if not a or not b:
        return jsonify({"error": "movie_a and movie_b are required"}), 400
    try:
        details_a, seed_a = _tmdb_movie_full(a)
        details_b, seed_b = _tmdb_movie_full(b)
        def collect(details):
            out = {}
            for src in [details.get("recommendations", {}).get("results", []), details.get("similar", {}).get("results", [])]:
                for m in src:
                    if m.get("id"): out[m["id"]] = m
            return out
        ca, cb = collect(details_a), collect(details_b)
        ids = set(ca.keys()) | set(cb.keys())
        blended = []
        for mid in ids:
            if mid == a or mid == b: continue
            ma = ca.get(mid); mb = cb.get(mid)
            score_a = float((ma or {}).get("vote_average") or 0) / 10.0
            score_b = float((mb or {}).get("vote_average") or 0) / 10.0
            presence = (1.0 if ma else 0.0) + (1.0 if mb else 0.0)
            blend = 4.5 + (2.0 * score_a) + (2.0 * score_b) + (1.5 * (min(presence,2)/2)) + (1.5 if ma and mb else 0)
            card = _tmdb_card(ma or mb)
            card["score"] = round(min(10.0, blend), 1)
            if ma and mb:
                card["reason"] = f"Matches both '{seed_a['title']}' and '{seed_b['title']}'"
            elif ma:
                card["reason"] = f"Closer to '{seed_a['title']}' (blend pick)"
            else:
                card["reason"] = f"Closer to '{seed_b['title']}' (blend pick)"
            blended.append(card)
        blended.sort(key=lambda x: (-x.get("score",0), -(float(x.get("year") or 0))))
        return jsonify({"movie_a": seed_a, "movie_b": seed_b, "recommendations": blended[:top_n], "source": "tmdb"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.get("/api/recommend/content/<int:movie_id>")
def api_recommend_content(movie_id):
    movies = _get_movies()
    if movie_id not in movies:
        return jsonify({"error": "Movie not found"}), 404

    top_n = request.args.get("top_n", default=10, type=int)
    min_score = request.args.get("min_score", default=4.0, type=float)
    preset = (request.args.get("preset") or "balanced").strip().lower()
    top_n = max(1, min(top_n, 20))
    min_score = max(0.0, min(min_score, 10.0))

    presets = {
        "balanced": {"vibe": 0.40, "plot": 0.30, "genre": 0.15, "creator": 0.15},
        "vibe": {"vibe": 0.70, "plot": 0.10, "genre": 0.10, "creator": 0.10},
        "plot": {"vibe": 0.10, "plot": 0.70, "genre": 0.10, "creator": 0.10},
        "creator": {"vibe": 0.10, "plot": 0.10, "genre": 0.20, "creator": 0.60},
        "unusual": {"vibe": 0.35, "plot": 0.35, "genre": 0.10, "creator": 0.20},
    }
    weights = presets.get(preset, presets["balanced"])
    effective_min_score = 2.5 if preset == "unusual" else min_score

    recs = recommend_content_based(movie_id, movies, top_n=top_n, min_score=effective_min_score, weights=weights, db=DB)
    return jsonify({
        "movie": movies[movie_id],
        "preset": preset,
        "weights": weights,
        "recommendations": recs
    })


@app.get("/api/recommend/collaborative/<int:user_id>")
def api_recommend_collaborative(user_id):
    movies = _get_movies()
    ratings = _get_ratings()
    top_n = request.args.get("top_n", default=10, type=int)
    top_n = max(1, min(top_n, 20))
    try:
        recs = recommend_collaborative(user_id, movies, ratings, top_n=top_n)
        return jsonify({
            "method": "collaborative_filtering",
            "user_id": user_id,
            "recommendations": recs,
            "total_users": len(get_all_users(ratings)),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500



@app.get("/api/recommend/blend")
def api_recommend_blend():
    movies = _get_movies()
    a = request.args.get("movie_a", type=int)
    b = request.args.get("movie_b", type=int)
    top_n = request.args.get("top_n", default=10, type=int)
    preset = (request.args.get("preset") or "balanced").strip().lower()
    if not a or not b or a not in movies or b not in movies:
        return jsonify({"error": "movie_a and movie_b are required and must exist"}), 400
    top_n = max(1, min(top_n, 20))
    presets = {
        "balanced": {"vibe": 0.40, "plot": 0.30, "genre": 0.15, "creator": 0.15},
        "vibe": {"vibe": 0.70, "plot": 0.10, "genre": 0.10, "creator": 0.10},
        "plot": {"vibe": 0.10, "plot": 0.70, "genre": 0.10, "creator": 0.10},
        "creator": {"vibe": 0.10, "plot": 0.10, "genre": 0.20, "creator": 0.60},
        "unusual": {"vibe": 0.35, "plot": 0.35, "genre": 0.10, "creator": 0.20},
    }
    weights = presets.get(preset, presets["balanced"])
    recs_a = recommend_content_based(a, movies, top_n=30, min_score=0.0, weights=weights, db=DB)
    recs_b = recommend_content_based(b, movies, top_n=30, min_score=0.0, weights=weights, db=DB)
    map_a = {r['movie_id']: r for r in recs_a}
    map_b = {r['movie_id']: r for r in recs_b}
    ids = set(map_a.keys()) | set(map_b.keys())
    blended = []
    for mid in ids:
        if mid == a or mid == b:
            continue
        ra = map_a.get(mid, {}).get('score', 0)
        rb = map_b.get(mid, {}).get('score', 0)
        # reward movies that match BOTH
        score = (0.45 * ra) + (0.45 * rb) + (0.25 * min(ra, rb))
        m = movies.get(mid)
        if not m:
            continue
        reason = f"Blend of '{movies[a]['title']}' and '{movies[b]['title']}'"
        if ra > 0 and rb > 0:
            reason += " (matches both)"
        elif ra > rb:
            reason += f" (closer to {movies[a]['title']})"
        else:
            reason += f" (closer to {movies[b]['title']})"
        blended.append({**m, "score": round(min(10.0, score), 1), "reason": reason, "match_a": ra, "match_b": rb})
    blended.sort(key=lambda x: (-x['score'], x['title'].lower()))
    return jsonify({"movie_a": movies[a], "movie_b": movies[b], "preset": preset, "recommendations": blended[:top_n]})

@app.get("/api/recommend/hybrid/<int:user_id>")
def api_recommend_hybrid(user_id):
    movies = _get_movies()
    ratings = _get_ratings()
    top_n = request.args.get("top_n", default=10, type=int)
    top_n = max(1, min(top_n, 20))
    try:
        recs = recommend_hybrid(user_id, movies, ratings, top_n=top_n)
        return jsonify({
            "method": "hybrid",
            "user_id": user_id,
            "recommendations": recs,
            "total_users": len(get_all_users(ratings)),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.get("/api/stats")
def api_stats():
    movies = _get_movies()
    ratings = _get_ratings()
    users = get_all_users(ratings)
    all_genres = []
    for m in movies.values():
        all_genres.extend(m.get("genres", []))
    genre_dist = {}
    for g in all_genres:
        genre_dist[g] = genre_dist.get(g, 0) + 1
    return jsonify({
        "total_movies": len(movies),
        "total_ratings": len(ratings),
        "total_users": len(users),
        "genre_distribution": genre_dist,
        "database": "supabase" if DB._connected else "csv-fallback",
    })




def _tmdb_card(m):
    return {
        "tmdb_id": m.get("id"),
        "movie_id": m.get("id"),  # use tmdb id in TMDB mode
        "title": m.get("title") or m.get("name") or "Untitled",
        "genres": [g.get("name") for g in m.get("genres", [])] if isinstance(m.get("genres"), list) and m.get("genres") and isinstance(m.get("genres")[0], dict) else (m.get("genre_names") or []),
        "genre_ids": m.get("genre_ids") or [],
        "poster_url": (TMDB_IMG + m["poster_path"]) if m.get("poster_path") else "",
        "description": (m.get("overview") or "").strip(),
        "year": (m.get("release_date") or "")[:4],
    }

def _tmdb_movie_full(tmdb_id):
    d = _tmdb_get(f"/movie/{int(tmdb_id)}", {"append_to_response":"credits,keywords,recommendations,similar"})
    genres = [g.get("name") for g in d.get("genres", []) if g.get("name")]
    credits = d.get("credits", {}) or {}
    director = ", ".join([c.get("name") for c in credits.get("crew", []) if c.get("job") == "Director" and c.get("name")][:2])
    cast = ", ".join([c.get("name") for c in credits.get("cast", []) if c.get("name")][:4])
    keywords = [k.get("name") for k in ((d.get("keywords") or {}).get("keywords") or []) if k.get("name")][:10]
    card = _tmdb_card(d)
    card["genres"] = genres[:4]
    card["director"] = director
    card["cast"] = cast
    card["keywords"] = keywords
    return d, card

@app.get("/api/tmdb/search")
def api_tmdb_search():
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify({"results": [], "error": None})
    if not TMDB_API_KEY:
        return jsonify({"results": [], "error": "TMDB_API_KEY is not configured on the server."}), 400
    try:
        data = _tmdb_get("/search/movie", {"query": q, "page": 1, "include_adult": "false"})
        results = []
        for m in (data.get("results") or [])[:8]:
            results.append({
                "tmdb_id": m.get("id"),
                "title": m.get("title"),
                "year": (m.get("release_date") or "")[:4],
                "overview": (m.get("overview") or "").strip(),
                "poster_url": (TMDB_IMG + m["poster_path"]) if m.get("poster_path") else "",
            })
        return jsonify({"results": results, "error": None})
    except Exception as e:
        return jsonify({"results": [], "error": str(e)}), 500


@app.post("/api/tmdb/import")
def api_tmdb_import():
    payload = request.get_json(silent=True) or {}
    tmdb_id = payload.get("tmdb_id")
    if not tmdb_id:
        return jsonify({"error": "tmdb_id is required"}), 400
    if not TMDB_API_KEY:
        return jsonify({"error": "TMDB_API_KEY is not configured on the server."}), 400
    try:
        details = _tmdb_get(f"/movie/{int(tmdb_id)}", {"append_to_response": "credits,keywords"})
        movies = _get_movies()
        # avoid duplicate by tmdb title/year
        title_lower = (details.get("title") or "").strip().lower()
        for m in movies.values():
            if (m.get("title") or "").strip().lower() == title_lower:
                return jsonify({"status": "exists", "movie": m})
        next_id = max(movies.keys()) + 1 if movies else 1
        movie, profile = _tmdb_movie_to_local(details, next_id)
        # persist to CSV
        csv_path = BASE_DIR / "data" / "movies.csv"
        rows = []
        if csv_path.exists():
            import csv
            with csv_path.open(newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        rows.append({
            "movie_id": str(movie["movie_id"]),
            "title": movie["title"],
            "genres": "|".join(movie.get("genres", [])),
            "poster_url": movie.get("poster_url", ""),
            "description": movie.get("description", ""),
        })
        import csv
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["movie_id","title","genres","poster_url","description"])
            w.writeheader(); w.writerows(rows)
        # persist profile
        profiles_path = BASE_DIR / "data" / "movie_profiles.json"
        prof = {}
        if profiles_path.exists():
            try: prof = json.loads(profiles_path.read_text(encoding="utf-8"))
            except: prof = {}
        prof[str(next_id)] = profile
        profiles_path.write_text(json.dumps(prof, ensure_ascii=False, indent=2), encoding="utf-8")

        # update in-memory
        MOVIES[next_id] = movie

        # persist to Supabase if configured
        db_saved = False
        if DB._connected:
            try:
                DB._supabase.table("movies").upsert({
                    "id": movie["movie_id"],
                    "title": movie["title"],
                    "genres": "|".join(movie.get("genres", [])),
                    "poster_url": movie.get("poster_url", ""),
                    "description": movie.get("description", "")
                }).execute()
                db_saved = True
            except Exception as e:
                print(f"[warn] TMDB import DB save failed: {e}")
            # optional profile table (if exists)
            try:
                DB._supabase.table("movie_profiles").upsert({
                    "movie_id": movie["movie_id"],
                    "profile_json": json.dumps(profile, ensure_ascii=False)
                }).execute()
            except Exception:
                pass

        return jsonify({"status": "imported", "movie": movie, "saved_to_db": db_saved})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.get("/api/search")
def api_search():
    query = (request.args.get("q") or "").strip().lower()
    if not query:
        return jsonify({"error": "Query parameter 'q' is required"}), 400
    movies = _get_movies()
    results = []
    for m in movies.values():
        hay = (m.get("title", "") + " " + " ".join(m.get("genres", []))).lower()
        if query in hay:
            results.append(m)
    return jsonify({"query": query, "results": results, "total": len(results)})




def _assistant_recommend(message, movies, limit=6, user_watchlist_ids=None):
    msg = (message or "").lower().strip()
    user_watchlist_ids = set(int(x) for x in (user_watchlist_ids or []))

    # Intent / mood rules (simple NLP-ish keyword mapping)
    rules = [
        (["laugh", "funny", "comedy", "joke", "hilarious", "fun", "silly"], ["Comedy"]),
        (["scary", "horror", "fear", "creepy", "tense"], ["Thriller", "Crime", "Mystery"]),
        (["sad", "cry", "emotional", "drama", "touching", "heartbreaking"], ["Drama", "Romance"]),
        (["romantic", "love", "date", "romance"], ["Romance", "Drama"]),
        (["action", "fight", "exciting", "adrenaline", "epic"], ["Action", "Thriller", "Adventure"]),
        (["family", "kids", "children", "cartoon", "animated", "animation", "kid"], ["Animation", "Family", "Adventure", "Comedy"]),
        (["mind", "smart", "twist", "psychological", "mystery", "mind-bending", "mindbending"], ["Thriller", "Sci-Fi", "Mystery", "Drama"]),
        (["space", "sci-fi", "science fiction", "future", "alien", "planet"], ["Sci-Fi", "Adventure"]),
        (["adventure", "journey", "quest"], ["Adventure", "Action", "Family"]),
        (["classic", "crime", "mafia", "gangster"], ["Crime", "Drama"]),
        (["inspiring", "motivation", "feel good", "feel-good", "uplifting"], ["Drama", "Comedy", "Family"]),
        (["superhero", "marvel", "heroes"], ["Action", "Sci-Fi", "Adventure"]),
        (["music", "musical", "song"], ["Drama", "Romance", "Comedy"]),
    ]

    wanted = []
    for keywords, genres in rules:
        if any(k in msg for k in keywords):
            for g in genres:
                if g not in wanted:
                    wanted.append(g)

    # Detect "like <movie title>" intent
    liked_seed = None
    for m in movies:
        title = (m.get('title') or '').lower()
        if title and (f"like {title}" in msg or f"similar to {title}" in msg):
            liked_seed = m
            break

    stop = {"i","want","something","to","with","me","a","the","and","or","for","movie","film","watch","about","that","is","it","of","some","please","recommend","recommendation","good","nice","show"}
    words = [w for w in ''.join(ch if ch.isalnum() or ch.isspace() else ' ' for ch in msg).split() if len(w) > 2 and w not in stop]

    # Build a small user taste profile from watchlist (implicit positive signal)
    watchlist_movies = [m for m in movies if int(m.get('movie_id', -1)) in user_watchlist_ids]
    wl_genres = {}
    for m in watchlist_movies:
        for g in m.get('genres', []):
            wl_genres[g] = wl_genres.get(g, 0) + 1

    scored = []
    for m in movies:
        mid = int(m.get('movie_id', -1))
        if mid in user_watchlist_ids:
            continue
        title = (m.get('title') or '')
        genres = m.get('genres', []) or []
        desc = (m.get('description') or '')
        hay = f"{title} {' '.join(genres)} {desc}".lower()

        score = 0.0
        matched = []
        # mood/genre intent
        for g in wanted:
            if g.lower() in [x.lower() for x in genres]:
                score += 3.0
                matched.append(g)
        # keyword overlap (title/description)
        for w in words:
            if w in hay:
                score += 1.2
        # seed-movie similarity ("like X")
        if liked_seed and liked_seed.get('movie_id') != mid:
            seed_genres = set(liked_seed.get('genres', []))
            overlap = len(seed_genres.intersection(set(genres)))
            union = len(seed_genres.union(set(genres))) or 1
            score += (overlap / union) * 4.0
            if overlap:
                matched.extend(list(seed_genres.intersection(set(genres)))[:2])
        # watchlist/profile affinity (implicit feedback)
        for g in genres:
            if g in wl_genres:
                score += min(1.5, 0.4 * wl_genres[g])

        # light popularity/quality prior (keeps results sensible)
        prior = 0.2
        if genres:
            prior += 0.1
        score += prior

        # penalize obvious mismatch for strong kid/family intent
        if wanted and any(g in wanted for g in ["Animation", "Family"]) and not any(g in genres for g in ["Animation", "Family", "Comedy", "Adventure"]):
            score -= 2.0

        if score > 0.5:
            # de-dup matched labels
            uniq = []
            for x in matched:
                if x not in uniq:
                    uniq.append(x)
            scored.append((score, m, uniq))

    scored.sort(key=lambda x: (-x[0], x[1].get('title','').lower()))

    # diversity: avoid too many same-first-genre in a row
    picks = []
    genre_counts = {}
    deferred = []
    for score, m, matched in scored:
        g0 = (m.get('genres') or [''])[0]
        if genre_counts.get(g0, 0) >= 2 and len(picks) < limit:
            deferred.append((score, m, matched))
            continue
        genre_counts[g0] = genre_counts.get(g0, 0) + 1
        reason = "Matches your mood: " + ", ".join(matched[:3]) if matched else "Matches what you described"
        picks.append({**m, "score": round(min(10.0, 5.5 + score), 1), "reason": reason})
        if len(picks) >= limit:
            break
    if len(picks) < limit:
        for score, m, matched in deferred:
            reason = "Matches your mood: " + ", ".join(matched[:3]) if matched else "Matches what you described"
            picks.append({**m, "score": round(min(10.0, 5.5 + score), 1), "reason": reason})
            if len(picks) >= limit:
                break

    if not picks:
        picks = [{**m, "score": 7.0, "reason": "Popular pick you might enjoy"} for m in list(movies)[:limit]]

    if liked_seed:
        reply = f"Since you liked {liked_seed.get('title')}, here are some similar picks:"
    elif wanted:
        reply = f"Here’s what can suit you (based on: {', '.join(wanted[:3])}):"
    elif words:
        reply = "Here’s what can suit what you described:"
    else:
        reply = "Tell me what mood you’re in (funny, romantic, action, family, sci-fi, etc.) and I’ll suggest something."

    return reply, picks

@app.post("/api/assistant")
def api_assistant():
    payload = request.get_json(silent=True) or {}
    message = (payload.get("message") or "").strip()
    if not message:
        return jsonify({"error": "message is required"}), 400
    movies = list(_get_movies().values())
    user = _user_from_request()
    watchlist_ids = _get_watchlist_ids(user["id"]) if user else []
    reply, picks = _assistant_recommend(message, movies, limit=6, user_watchlist_ids=watchlist_ids)
    return jsonify({"reply": reply, "recommendations": picks, "message": message, "personalized": bool(user and watchlist_ids)})

# --- Auth (accounts) ---
@app.post("/api/auth/register")
def api_register():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    if not name or not email or len(password) < 6:
        return jsonify({"error": "name, email and password (min 6 chars) are required"}), 400

    if DB._connected:
        try:
            existing = DB._supabase.table("app_users").select("id").eq("email", email).limit(1).execute()
            if existing.data:
                return jsonify({"error": "Email already registered"}), 409
            uid = str(uuid.uuid4())
            row = {"id": uid, "name": name, "email": email, "password_hash": generate_password_hash(password)}
            DB._supabase.table("app_users").insert(row).execute()
            token = _make_token(uid)
            return jsonify({"token": token, "user": {"id": uid, "name": name, "email": email}}), 201
        except Exception as e:
            # fall back to memory if table missing
            pass

    if email in USERS:
        return jsonify({"error": "Email already registered"}), 409
    uid = str(uuid.uuid4())
    USERS[email] = {"id": uid, "name": name, "email": email, "password_hash": generate_password_hash(password)}
    token = _make_token(uid)
    return jsonify({"token": token, "user": {"id": uid, "name": name, "email": email}}), 201


@app.post("/api/auth/login")
def api_login():
    payload = request.get_json(silent=True) or {}
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    if not email or not password:
        return jsonify({"error": "email and password are required"}), 400

    if DB._connected:
        try:
            res = DB._supabase.table("app_users").select("*").eq("email", email).limit(1).execute()
            if res.data:
                u = res.data[0]
                if not check_password_hash(u.get("password_hash", ""), password):
                    return jsonify({"error": "Invalid credentials"}), 401
                token = _make_token(u["id"])
                return jsonify({"token": token, "user": {"id": u["id"], "name": u.get("name",""), "email": u.get("email","")}})
        except Exception:
            pass

    u = USERS.get(email)
    if not u or not check_password_hash(u.get("password_hash", ""), password):
        return jsonify({"error": "Invalid credentials"}), 401
    token = _make_token(u["id"])
    return jsonify({"token": token, "user": {"id": u["id"], "name": u.get("name",""), "email": u.get("email","")}})


@app.get("/api/auth/me")
def api_me():
    user = _user_from_request()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    user["watchlist"] = _get_watchlist_ids(user["id"])
    return jsonify({"user": user})


# --- Watchlist / liked movies ---
@app.get("/api/watchlist")
def api_watchlist():
    user = _user_from_request()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    ids = _get_watchlist_ids(user["id"])
    movies = _get_movies()
    items = []
    out_ids = []
    for mid in ids:
        m = movies.get(int(mid))
        if m:
            items.append(m)
            out_ids.append(int(m.get("tmdb_id") or m.get("movie_id") or mid))
            continue
        # maybe it's a raw TMDB id saved in memory fallback
        if TMDB_API_KEY:
            try:
                _, card = _tmdb_movie_full(int(mid))
                items.append(card)
                out_ids.append(int(card.get("tmdb_id") or mid))
                continue
            except Exception:
                pass
        out_ids.append(int(mid))
    # dedupe ids while preserving order
    seen=set(); deduped=[]
    for x in out_ids:
        if x in seen: continue
        seen.add(x); deduped.append(x)
    return jsonify({"user_id": user["id"], "watchlist": deduped, "items": items})


@app.post("/api/watchlist")
def api_watchlist_add():
    user = _user_from_request()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    payload = request.get_json(silent=True) or {}
    movie_id = payload.get("movie_id")
    if movie_id is None:
        return jsonify({"error": "movie_id is required"}), 400
    ids = _add_watchlist(user["id"], int(movie_id))
    return jsonify({"status": "ok", "watchlist": ids}), 201


@app.delete("/api/watchlist/<int:movie_id>")
def api_watchlist_remove(movie_id):
    user = _user_from_request()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    ids = _remove_watchlist(user["id"], movie_id)
    return jsonify({"status": "ok", "watchlist": ids})


@app.get("/api/recommend/personal")
def api_recommend_personal():
    """Personalized recommendations using watchlist/likes as signals (cold-start friendly)."""
    user = _user_from_request()
    movies = _get_movies()
    watchlist_ids = []
    if user:
        watchlist_ids = _get_watchlist_ids(user["id"])

    # If user has watchlist, use content-based from liked movies + popular blend
    if watchlist_ids:
        # build a pseudo-user profile by merging content recs from watchlist items
        candidate_scores = {}
        for wid in watchlist_ids[:5]:
            if int(wid) in movies:
                for rec in recommend_content_based(int(wid), movies, top_n=10, min_score=1.0):
                    mid = rec["movie_id"]
                    if mid in watchlist_ids:
                        continue
                    entry = candidate_scores.setdefault(mid, {"rec": rec, "score": 0.0, "hits": 0})
                    entry["score"] += float(rec.get("score", 0))
                    entry["hits"] += 1
        ranked = []
        for mid, e in candidate_scores.items():
            rec = dict(e["rec"])
            rec["score"] = round(min(10.0, (e["score"] / max(1, e["hits"])) + min(1.5, e["hits"] * 0.3)), 1)
            rec["reason"] = "Personalized: similar to your watchlist"
            ranked.append(rec)
        ranked.sort(key=lambda x: (-x["score"], x["title"].lower()))
        # fill with popular if needed
        if len(ranked) < 10:
            seen = {r["movie_id"] for r in ranked} | set(int(x) for x in watchlist_ids)
            for m in movies.values():
                if m["movie_id"] in seen:
                    continue
                ranked.append({**m, "score": 6.0, "reason": "Popular pick to explore"})
                if len(ranked) >= 10:
                    break
        return jsonify({
            "mode": "personalized-watchlist",
            "user_id": user["id"] if user else None,
            "watchlist_count": len(watchlist_ids),
            "recommendations": ranked[:10]
        })

    # Cold start: popular/diverse onboarding picks
    popular = []
    # use ratings count as popularity
    counts = {}
    for r in _get_ratings():
        counts[r["movie_id"]] = counts.get(r["movie_id"], 0) + 1
    for m in movies.values():
        popular.append({**m, "score": round(5.0 + min(4.0, counts.get(m["movie_id"], 0) * 0.3), 1),
                        "reason": "Popular onboarding pick (cold start)"})
    popular.sort(key=lambda x: (-x["score"], x["title"].lower()))
    return jsonify({
        "mode": "cold-start-popular",
        "user_id": user["id"] if user else None,
        "watchlist_count": 0,
        "recommendations": popular[:10]
    })

# --- Supabase-backed favorites ---
@app.get("/api/favorites/<int:user_id>")
def api_get_favorites(user_id):
    if not DB._connected:
        return jsonify({"error": "Supabase not configured", "favorites": []}), 200
    try:
        res = DB._supabase.table("favorites").select("*").eq("user_id", user_id).execute()
        return jsonify({"user_id": user_id, "favorites": res.data or [], "total": len(res.data or [])})
    except Exception as e:
        return jsonify({"error": str(e), "favorites": []}), 500


@app.post("/api/favorites")
def api_add_favorite():
    if not DB._connected:
        return jsonify({"error": "Supabase not configured. Set SUPABASE_URL and SUPABASE_KEY."}), 503
    payload = request.get_json(silent=True) or {}
    user_id = payload.get("user_id")
    movie_id = payload.get("movie_id")
    if not user_id or not movie_id:
        return jsonify({"error": "user_id and movie_id are required"}), 400
    try:
        res = DB._supabase.table("favorites").insert({
            "user_id": int(user_id),
            "movie_id": int(movie_id),
        }).execute()
        return jsonify({"status": "created", "data": res.data}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.delete("/api/favorites")
def api_delete_favorite():
    if not DB._connected:
        return jsonify({"error": "Supabase not configured. Set SUPABASE_URL and SUPABASE_KEY."}), 503
    payload = request.get_json(silent=True) or {}
    user_id = payload.get("user_id")
    movie_id = payload.get("movie_id")
    if not user_id or not movie_id:
        return jsonify({"error": "user_id and movie_id are required"}), 400
    try:
        DB._supabase.table("favorites").delete().eq("user_id", int(user_id)).eq("movie_id", int(movie_id)).execute()
        return jsonify({"status": "deleted"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    print(f"Starting server on 0.0.0.0:{port} (debug={debug})")
    print(f"Database mode: {'supabase' if DB._connected else 'csv-fallback'}")
    app.run(host="0.0.0.0", port=port, debug=debug)
