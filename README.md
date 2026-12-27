# Movie Recommendation System (MovieMind)

## Overview

This is our semester project for the IT course. We built a movie recommendation web app where users can browse movies, create an account, save movies to a watchlist, and get recommendations.

The project includes a Python/Flask backend, a simple frontend (HTML/CSS/JavaScript), a Supabase/PostgreSQL database option, and a CSV fallback so the app still works when the database is not configured.

## Team

| Student ID | Role | What I worked on |
|---|---|---|
| 73500 | Team member | Flask API, database setup (Supabase), recommendation logic, deployment, testing |
| 72786 | Team member | Frontend, movie catalog/UI, testing, documentation |

## Live Links

- **GitHub repository:** https://github.com/vistula-team-project-73500/semester-project
- **Deployed app (Render):** https://semester-project-1izh.onrender.com/
- **API health check:** https://semester-project-1izh.onrender.com/api/health
- **Static demo (GitHub Pages):** https://vistula-team-project-73500.github.io/ml-recommendation-presentation/

## What the app can do

- Show a movie catalog (with posters and descriptions)
- Recommend similar movies (content-based: genres + title/description keywords)
- Recommend movies for a user profile (collaborative filtering based on ratings)
- Show hybrid recommendations (mix of content + collaborative + popularity)
- Register/login users (demo auth)
- Save movies to a personal watchlist
- Show personal recommendations based on watchlist (or popular picks for new users)
- Work with Supabase/PostgreSQL, or fall back to CSV data if DB is not connected

## Tech Stack

- **Backend:** Python, Flask, Flask-CORS
- **Frontend:** HTML, CSS, JavaScript
- **Database:** Supabase (PostgreSQL) + CSV fallback
- **Deployment:** Render
- **Testing:** pytest / unittest

## Project Structure

```text
semester-project/
├── app.py                  # Flask API and routes
├── recommender.py          # Recommendation logic
├── index.html              # Frontend page
├── app.js                  # Frontend logic
├── database.sql            # Supabase/PostgreSQL schema
├── requirements.txt        # Python dependencies
├── render.yaml             # Render config
├── Procfile                # Render start command
├── data/
│   ├── movies.csv          # Movie catalog
│   └── ratings.csv         # User ratings
├── images/                 # Local poster images
├── tests/
│   └── test_recommender.py
└── doc/
    └── tests-passing.png
```

## How to run locally

### 1. Clone the repo

```bash
git clone https://github.com/vistula-team-project-73500/semester-project.git
cd semester-project
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. (Optional) Configure Supabase

Create a `config.json` file (or use environment variables):

```json
{
  "supabaseUrl": "https://YOUR_PROJECT.supabase.co",
  "supabaseKey": "YOUR_SUPABASE_ANON_KEY"
}
```

You can also set env vars:

- `SUPABASE_URL`
- `SUPABASE_KEY`

If Supabase is not configured, the app uses local CSV files.

### 4. Run the app

```bash
python app.py
```

Open:

- http://127.0.0.1:5000/
- http://127.0.0.1:5000/api/health

## Supabase setup (optional but recommended)

1. Create a Supabase project.
2. Open SQL Editor and run `database.sql`.
3. Copy your project URL and anon key from Supabase settings.
4. Add them to `config.json` or Render environment variables.

> Note: for `supabase-py` in this project, use the Supabase **anon/public key** that works with the Python client (JWT format). After setup, `/api/health` should show `"database": "supabase"`.

## API Endpoints

### Main
- `GET /api/health` - health/status
- `GET /api/movies` - list movies
- `GET /api/ratings` - list ratings
- `GET /api/stats` - basic stats
- `GET /api/search?q=...` - search movies

### Recommendations
- `GET /api/recommend/content/<movie_id>?top_n=10`
- `GET /api/recommend/collaborative/<user_id>?top_n=10`
- `GET /api/recommend/hybrid/<user_id>?top_n=10`
- `GET /api/recommend/personal` (uses logged-in watchlist; cold-start fallback)

### Auth / Watchlist
- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `GET /api/watchlist`
- `POST /api/watchlist`
- `DELETE /api/watchlist/<movie_id>`

### Example

```bash
curl https://semester-project-1izh.onrender.com/api/recommend/content/1?top_n=5
```

Example response (shortened):

```json
{
  "movie": { "movie_id": 1, "title": "The Matrix" },
  "recommendations": [
    { "movie_id": 3, "title": "Inception", "score": 7.4, "reason": "Similar genres, keywords, and description" }
  ]
}
```

## How recommendations work (simple explanation)

- **Content-based:** compares movies by genres and text (title/description keywords).
- **Collaborative:** looks at users with similar rating patterns and recommends movies they liked.
- **Hybrid:** combines both approaches, adds popularity for cold start, filters already seen/rated items, and tries to keep results diverse.

## Tests

Run tests locally:

```bash
python -m pytest tests/test_recommender.py -v
```

![Tests passing](doc/tests-passing.png)

## Deployment (Render)

The app is deployed on Render:

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app --bind 0.0.0.0:$PORT`

Environment variables (if using Supabase):

- `SUPABASE_URL`
- `SUPABASE_KEY`
- `SECRET_KEY` (optional, for auth token signing)
- `TMDB_API_KEY` (optional, for TMDB search/import)

## TMDB (optional)

You can connect TMDB API for movie search/import.

- Set `TMDB_API_KEY` in environment variables (do not commit the key).
- Use the sidebar “Import from TMDB” box.
- Attribution: This product uses the TMDB API but is not endorsed or certified by TMDB.

## Notes

- This project was made as a student team project.
- If Supabase is not connected, the app still runs using CSV data.
- Some poster images are local (`images/`), and the app is deployed so they load from the same project.
