import os
import json
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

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
DB = DatabaseManager(CONFIG.get("supabaseUrl"), CONFIG.get("supabaseKey"))
DB.connect()
AI = AIAssistant()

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
        "message": "Movie Recommendation API (Grade 5)",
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
        "service": "semester-project-grade5-movie-recommender",
        "database": "supabase" if DB._connected else "csv-fallback",
        "supabase_configured": bool(CONFIG.get("supabaseUrl") and CONFIG.get("supabaseKey")),
        "supabase_error": DB._last_error,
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


@app.get("/api/recommend/content/<int:movie_id>")
def api_recommend_content(movie_id):
    movies = _get_movies()
    if movie_id not in movies:
        return jsonify({"error": f"Movie ID {movie_id} not found"}), 404
    top_n = request.args.get("top_n", default=10, type=int)
    min_score = request.args.get("min_score", default=3.0, type=float)
    top_n = max(1, min(top_n, 20))
    try:
        recs = recommend_content_based(movie_id, movies, top_n=top_n, min_score=min_score)
        return jsonify({
            "method": "content_based",
            "based_on_movie_id": movie_id,
            "based_on_title": movies[movie_id]["title"],
            "recommendations": recs,
            "total_available": len(movies),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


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


# --- Supabase-backed favorites (grade 5 / SQL demo) ---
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
