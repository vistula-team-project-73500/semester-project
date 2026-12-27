
import os, json, csv, urllib.request, urllib.parse
from pathlib import Path

API_KEY = os.environ.get("TMDB_API_KEY", "")
BASE = "https://api.themoviedb.org/3"
IMG = "https://image.tmdb.org/t/p/w500"

def _get(url, params=None):
    params = dict(params or {})
    params["api_key"] = API_KEY
    full = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(full, headers={"Accept":"application/json","User-Agent":"MovieMind/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))

def search_movies(query, page=1):
    return _get(f"{BASE}/search/movie", {"query": query, "page": page, "include_adult": "false"})

def movie_details(movie_id):
    return _get(f"{BASE}/movie/{movie_id}", {"append_to_response":"credits,keywords"})

def to_local_movie(d, movie_id):
    genres = [g["name"] for g in d.get("genres", [])] or ["Movie"]
    overview = (d.get("overview") or "").strip()
    poster = (IMG + d["poster_path"]) if d.get("poster_path") else ""
    credits = d.get("credits", {})
    director = ", ".join([c["name"] for c in credits.get("crew", []) if c.get("job") == "Director"][:2])
    cast = ", ".join([c["name"] for c in credits.get("cast", [])[:4]])
    keywords = [k["name"] for k in (d.get("keywords", {}).get("keywords") or [])[:8]]
    return {
        "movie_id": movie_id,
        "title": d.get("title") or d.get("name") or "Untitled",
        "genres": "|".join(genres[:3]),
        "poster_url": poster,
        "description": overview[:280],
    }, {
        "year": int((d.get("release_date") or "0")[:4] or 0),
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

if __name__ == "__main__":
    import sys
    if not API_KEY:
        print("Set TMDB_API_KEY first."); raise SystemExit(1)
    query = " ".join(sys.argv[1:]) or "Matrix"
    data = search_movies(query)
    for m in (data.get("results") or [])[:5]:
        print(m.get("id"), "|", m.get("title"), "|", (m.get("release_date") or "")[:4])
