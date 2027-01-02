# Movie Recommendation System (MovieMind)

MovieMind is a full-stack semester project for movie discovery, user accounts, personal watchlists, and hybrid recommendations. It combines a Python/Flask REST API, an HTML/CSS/JavaScript frontend, Supabase (PostgreSQL) persistence, and local CSV/in-memory fallbacks so the application remains usable even without external credentials or optional ML packages.

The public deployment is kept operational from submission (deadline: Saturday, January 2, 2027, 23:59 Warsaw time) until at least the final course grade is awarded.

## Live Links

- **Deployed Application (Render):** https://semester-project-1izh.onrender.com/
- **API Health Check:** https://semester-project-1izh.onrender.com/api/health
- **GitHub Repository:** https://github.com/vistula-team-project-73500/semester-project
- **Static Demo (GitHub Pages):** https://vistula-team-project-73500.github.io/ml_recommendation_systems/

## Team & Individual Contributions

| Student ID | Role | Contributions |
|---|---|---|
| 73500 | Backend, ML, Database & Deployment | Flask REST API, Supabase/PostgreSQL schema and integration, recommendation engine (`recommender.py`), Render deployment, automated tests |
| 72786 | Frontend, UI, QA & Documentation | Frontend interface (`index.html`, `app.js`), catalog presentation, test verification, documentation |

## Key Features

- Movie catalog with posters, genres, descriptions, and search across titles, genres, and descriptions
- Content-based recommendations using multi-factor profiles, genre/text similarity, and safe fallbacks
- Collaborative filtering based on user rating-pattern cosine similarity
- Hybrid recommendations blending collaborative signals, content similarity, and popularity with cold-start handling
- Demo user registration/login and personal watchlist management
- Dual persistence mode: Supabase (PostgreSQL) with automatic CSV fallback and graceful degradation when optional dependencies (`scikit-learn`, `supabase`) are absent

## Architecture

```text
[Browser: index.html + app.js]
           │
           ▼
   [Flask REST API: app.py]
      ├── RecommendationEngine (recommender.py)
      │     ├── Content-based (profiles, genres, keywords)
      │     ├── Collaborative (cosine similarity)
      │     └── Hybrid (weighted blend + cold-start fallback)
      ├── DatabaseManager (Supabase PostgreSQL  ──▶  CSV fallback)
      └── AIAssistant (summary/sentiment with mock fallback)
```

## Tech Stack

- **Backend:** Python, Flask, Flask-CORS, Gunicorn
- **Frontend:** HTML, CSS, JavaScript
- **Database:** Supabase (PostgreSQL) + CSV fallback
- **Recommendation / ML:** Multi-factor movie profiles, cosine similarity, optional `scikit-learn` TF-IDF fallback
- **Deployment:** Render (public subdomain)
- **Testing:** Standalone test runner, `unittest`, optional `pytest`

## Project Structure

```text
semester-project/
├── app.py                  # Flask API and routes
├── recommender.py          # Recommendation engine, DB/AI wrappers, CSV loaders
├── index.html              # Frontend entry page
├── app.js                  # Frontend state and API calls
├── database.sql            # Supabase/PostgreSQL schema
├── requirements.txt        # Python dependencies
├── render.yaml             # Render service configuration
├── Procfile                # Process startup command
├── data/
│   ├── movies.csv          # Movie catalog
│   ├── ratings.csv         # User ratings dataset
│   └── movie_profiles.json # Optional enriched movie profiles
├── images/                 # Local poster assets
├── tests/
│   └── test_recommender.py # Unit and pipeline tests
└── doc/
    ├── tests-passing.png   # Test execution screenshot
    └── app-catalog.png     # Running application screenshot
```

## Local Setup & Run

### 1. Clone the Repository

```bash
git clone [https://github.com/vistula-team-project-73500/semester-project.git](https://github.com/vistula-team-project-73500/semester-project.git)
cd semester-project
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

`scikit-learn` and `supabase` are optional for offline checks; `recommender.py` falls back to CSV loading and non-TF-IDF similarity when they are not installed.

### 3. Configure Supabase (Optional)

Create a local `config.json` (do not commit secrets) or set environment variables:

```json
{
  "supabaseUrl": "https://YOUR_PROJECT.supabase.co",
  "supabaseKey": "YOUR_SUPABASE_ANON_KEY"
}
```

Environment variables:

- `SUPABASE_URL`
- `SUPABASE_KEY`

1. Create a project in Supabase.
2. Run `database.sql` in the SQL Editor.
3. Copy the project URL and anon/public JWT key into `config.json` or hosting environment variables.
4. Confirm `/api/health` reports `"database": "supabase"`.

### 4. Start the Application

```bash
python app.py
```

Endpoints:

- http://127.0.0.1:5000/
- http://127.0.0.1:5000/api/health

## Testing & Safe Evaluation Access

Run the test suite directly (works without `pytest` installed):

```bash
python tests/test_recommender.py
```

Alternative runners:

```bash
python -m unittest discover -s tests -v
python -m pytest tests/test_recommender.py -v
```

To review authenticated features (watchlist, personal recommendations) without exposing real credentials in the repository, use the demo registration/login flow directly in the deployed web UI.

## Screenshots

- Test suite execution:
  ![Tests passing](doc/tests-passing.png)
- Running application catalog and recommendations:
  ![App catalog](doc/app-catalog.png)

## REST API Reference

### Core & Catalog

- `GET /api/health` — service and database status
- `GET /api/movies` — list movies
- `GET /api/ratings` — list ratings
- `GET /api/stats` — aggregate catalog/rating statistics
- `GET /api/search?q=...` — search movies

### Recommendations

- `GET /api/recommend/content/<movie_id>?top_n=10` — content-based recommendations
- `GET /api/recommend/collaborative/<user_id>?top_n=10` — collaborative recommendations
- `GET /api/recommend/hybrid/<user_id>?top_n=10` — hybrid recommendations
- `GET /api/recommend/personal` — watchlist-based recommendations with cold-start fallback

### Auth & Watchlist

- `POST /api/auth/register` — register demo account
- `POST /api/auth/login` — sign in
- `GET /api/auth/me` — current session profile
- `GET /api/watchlist` — fetch saved movies
- `POST /api/watchlist` — add movie to watchlist
- `DELETE /api/watchlist/<movie_id>` — remove movie from watchlist

### Example Request & Response

```bash
curl [https://semester-project-1izh.onrender.com/api/recommend/content/1?top_n=5](https://semester-project-1izh.onrender.com/api/recommend/content/1?top_n=5)
```

```json
{
  "movie": { "movie_id": 1, "title": "The Matrix" },
  "recommendations": [
    {
      "movie_id": 3,
      "title": "Inception",
      "score": 7.4,
      "reason": "Similar genres, keywords, and description"
    }
  ]
}
```

## Deployment (Render)

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `gunicorn app:app --bind 0.0.0.0:$PORT`
- **Environment variables:**
  - `SUPABASE_URL` (optional, enables PostgreSQL persistence)
  - `SUPABASE_KEY` (optional, Supabase anon/public JWT key)
  - `SECRET_KEY` (optional, token signing secret)
  - `TMDB_API_KEY` (optional, enables TMDB search/import; never commit keys)

## Notes & Attribution

- TMDB integration is optional: this product uses the TMDB API but is not endorsed or certified by TMDB.
- Local poster assets live in `images/`, and CSV datasets live in `data/` so offline/fallback runs stay reproducible.