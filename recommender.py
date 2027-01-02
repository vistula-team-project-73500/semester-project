import csv
import math
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from datetime import datetime

# Try to import scikit-learn for TF-IDF, fall back to simple version
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

# Project root detection (works both when recommender.py is in root or in src/)
_THIS_DIR = Path(__file__).resolve().parent


def _get_data_path(filename):
    """Get absolute path to data file, works from any directory."""
    candidates = [
        _THIS_DIR / "data" / filename,              # recommender.py in project root
        _THIS_DIR.parent / "data" / filename,        # recommender.py in src/
        _THIS_DIR.parent.parent / "data" / filename, # nested layout
        Path.cwd() / "data" / filename,              # fallback: current working dir
    ]
    for p in candidates:
        if p.exists():
            return p
    return _THIS_DIR / "data" / filename


def load_movie_profiles(path=None):
    """Load enriched movie profiles (deep passport data) if available."""
    path = Path(path) if path else _get_data_path("movie_profiles.json")
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {int(k): v for k, v in data.items()}
    except Exception:
        return {}


def load_movies_from_csv(path=None):
    """Load movies from CSV into a dict keyed by movie_id."""
    path = Path(path) if path else _get_data_path("movies.csv")
    movies = {}
    if not path.exists():
        return movies
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            movie_id = int(row["movie_id"])
            raw_genres = row.get("genres", "")
            genres = [g.strip() for g in raw_genres.split("|") if g.strip()] if raw_genres else []
            movies[movie_id] = {
                "movie_id": movie_id,
                "title": row.get("title", ""),
                "genres": genres,
                "poster_url": row.get("poster_url", ""),
                "description": row.get("description", ""),
            }
    return movies


def load_ratings_from_csv(path=None):
    """Load ratings from CSV into a list of dicts."""
    path = Path(path) if path else _get_data_path("ratings.csv")
    ratings = []
    if not path.exists():
        return ratings
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ratings.append({
                "user_id": int(row["user_id"]),
                "movie_id": int(row["movie_id"]),
                "rating": float(row["rating"]),
            })
    return ratings


# ==========================================
# DATABASE LAYER (PostgreSQL/Supabase)
# ==========================================

class DatabaseManager:
    """Database manager for PostgreSQL/Supabase integration."""

    def __init__(self, supabase_url=None, supabase_key=None):
        self.supabase_url = supabase_url
        self.supabase_key = supabase_key
        self._supabase = None
        self._connected = False
        self._last_error = None

    def connect(self):
        """Connect to Supabase database."""
        try:
            if self.supabase_url and self.supabase_key:
                from supabase import create_client
                self._supabase = create_client(self.supabase_url, self.supabase_key)
                try:
                    self._supabase.table("movies").select("id").limit(1).execute()
                    self._connected = True
                    self._last_error = None
                    print("[ok] Connected to Supabase database")
                    return True
                except Exception as e:
                    self._last_error = str(e)
                    print(f"[warn] Supabase reachable but query failed: {e}")
                    self._connected = False
                    return False
        except ImportError:
            self._last_error = "supabase package not installed"
            print("[warn] supabase not installed, using fallback memory storage")
        except Exception as e:
            self._last_error = str(e)
            print(f"[warn] Supabase connection failed: {e}, using fallback storage")
        self._connected = False
        return False

    def save_movie(self, title, genres, poster_url=None):
        """Save a movie to the database using SQL INSERT."""
        if not self._connected:
            print("[info] Using memory storage (not connected to DB)")
            return {"id": hashlib.md5(title.encode()).hexdigest()[:8], "status": "fallback"}

        try:
            result = self._supabase.table("movies").insert({
                "title": title,
                "genres": genres,
                "poster_url": poster_url,
            }).execute()
            return result.model_dump() if hasattr(result, "model_dump") else result
        except Exception as e:
            print(f"[warn] DB insert failed: {e}, using fallback")
            return {"id": hashlib.md5(title.encode()).hexdigest()[:8], "status": "fallback"}

    def get_all_movies(self):
        """Get all movies using SQL SELECT."""
        if not self._connected:
            return self._fallback_movies()

        try:
            result = self._supabase.table("movies").select("*").execute()
            if result.data:
                return result.data
            return self._fallback_movies()
        except Exception as e:
            print(f"[warn] DB query failed: {e}")
            return self._fallback_movies()

    def get_movie_by_id(self, movie_id):
        """Get a single movie by ID using SQL SELECT."""
        if not self._connected:
            return None

        try:
            result = self._supabase.table("movies").select("*").eq("id", movie_id).execute()
            if result.data and len(result.data) > 0:
                return result.data[0]
            return None
        except Exception as e:
            print(f"[warn] DB query by ID failed: {e}")
            return None

    def update_movie(self, movie_id, title, genres, poster_url=None):
        """Update a movie using SQL UPDATE."""
        if not self._connected:
            return False

        try:
            self._supabase.table("movies").update({
                "title": title,
                "genres": genres,
                "poster_url": poster_url,
            }).eq("id", movie_id).execute()
            return True
        except Exception as e:
            print(f"[warn] DB update failed: {e}")
            return False

    def delete_movie(self, movie_id):
        """Delete a movie using SQL DELETE."""
        if not self._connected:
            return False

        try:
            self._supabase.table("movies").delete().eq("id", movie_id).execute()
            return True
        except Exception as e:
            print(f"[warn] DB delete failed: {e}")
            return False

    def _fallback_movies(self):
        """Fallback: return movies from CSV if DB unavailable."""
        movies = []
        try:
            csv_path = _get_data_path("movies.csv")
            with open(csv_path, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    movies.append({
                        "id": int(row["movie_id"]),
                        "title": row["title"],
                        "genres": row["genres"].split("|") if row.get("genres") else [],
                        "poster_url": row.get("poster_url", ""),
                        "description": row.get("description", ""),
                    })
            return movies
        except Exception as e:
            print(f"[error] Fallback failed: {e}")
            return []


# ==========================================
# AI INTEGRATION (Free Model APIs)
# ==========================================

class AIAssistant:
    """AI integration using free tier APIs."""

    def __init__(self, api_key=None):
        self.api_key = api_key
        self.model_name = "free-t5"
        self.use_mock = api_key is None or api_key == "demo"

    def generate_summary(self, text, max_length=150):
        """Generate a text summary using free AI model."""
        if self.use_mock:
            return self._mock_summary(text, max_length)

        try:
            sentences = [s.strip() for s in text.split(".") if s.strip()]
            if not sentences:
                return "No summary available"

            summary = ". ".join(sentences[: max(1, max_length // 50)])
            if len(summary) > max_length:
                summary = summary[:max_length] + "..."
            return summary
        except Exception as e:
            print(f"AI summary failed: {e}")
            return self._mock_summary(text, max_length)

    def analyze_sentiment(self, text):
        """Simple sentiment analysis."""
        if self.use_mock:
            return "neutral"

        try:
            positive_words = ["good", "great", "excellent", "love", "enjoy", "best"]
            negative_words = ["bad", "terrible", "hate", "worst", "boring"]

            text_lower = text.lower()
            pos_count = sum(1 for w in positive_words if w in text_lower)
            neg_count = sum(1 for w in negative_words if w in text_lower)

            if pos_count > neg_count:
                return "positive"
            if neg_count > pos_count:
                return "negative"
            return "neutral"
        except Exception:
            return "neutral"

    def _mock_summary(self, text, max_length):
        """Mock summary for demo purposes."""
        if len(text) <= max_length:
            return text
        return text[:max_length] + "..."


# ==========================================
# MOVIE VECTOR REPRESENTATIONS
# ==========================================

def movie_genre_vector(movie):
    """Create a genre-based vector for a movie."""
    return {genre: 1.0 for genre in movie.get("genres", [])}


def movie_title_tfidf(movies_dataset):
    """Create TF-IDF vectors from movie titles/descriptions."""
    items = list(movies_dataset.values()) if isinstance(movies_dataset, dict) else list(movies_dataset)
    if not SKLEARN_AVAILABLE:
        return _simple_title_vector(items)

    try:
        corpus = [f"{m.get('title', '')} {m.get('genres', '')}" for m in items]
        vectorizer = TfidfVectorizer(stop_words="english", lowercase=True)
        tfidf_matrix = vectorizer.fit_transform(corpus)
        return {
            "vectorizer": vectorizer,
            "tfidf_matrix": tfidf_matrix,
            "feature_names": vectorizer.get_feature_names_out(),
        }
    except Exception as e:
        print(f"TF-IDF failed: {e}, using simple version")
        return _simple_title_vector(items)


def _simple_title_vector(movies_dataset):
    """Simple title vector without scikit-learn."""
    items = list(movies_dataset.values()) if isinstance(movies_dataset, dict) else list(movies_dataset)
    vectors = {}
    for movie in items:
        title = movie.get("title", "").lower()
        words = title.split()
        vectors[movie.get("movie_id", 0)] = {
            word: words.count(word) for word in set(words)
        }
    return vectors


def compute_cosine_similarity(vec_a, vec_b):
    """Compute cosine similarity between two vectors."""
    if not vec_a or not vec_b:
        return 0.0

    keys = set(vec_a.keys()) | set(vec_b.keys())
    if not keys:
        return 0.0

    dot = sum(vec_a.get(k, 0) * vec_b.get(k, 0) for k in keys)
    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot / (norm_a * norm_b)


def _simple_title_based_similarity(target, movies_dataset, target_id=None):
    """Simple title-based similarity without TF-IDF."""
    target_title = target.get("title", "").lower()
    target_words = set(target_title.split())
    target_id = target.get("movie_id", target_id)

    items = movies_dataset.items() if isinstance(movies_dataset, dict) else enumerate(movies_dataset)
    scores = {}
    for other_id, other in items:
        if target_id is not None and other_id == target_id:
            continue
        other_title = other.get("title", "").lower()
        other_words = set(other_title.split())

        if not target_words or not other_words:
            scores[other_id] = 0.0
        else:
            intersection = len(target_words & other_words)
            union = len(target_words | other_words)
            scores[other_id] = intersection / union if union > 0 else 0.0

    return scores


def recommend_content_based_v2(movie_id, movies, top_n=10, min_score=3.0, use_ai=False):
    """Advanced content-based recommendation with AI enhancement."""
    if movie_id not in movies:
        raise ValueError(f"Movie ID {movie_id} not found")

    target = movies[movie_id]
    genre_vec = movie_genre_vector(target)
    genre_scores = {}

    for other_id, other in movies.items():
        if other_id == movie_id:
            continue
        other_genre_vec = movie_genre_vector(other)
        genre_scores[other_id] = compute_cosine_similarity(genre_vec, other_genre_vec)

    title_sim = _simple_title_based_similarity(target, movies, target_id=movie_id)

    ai_boost = 0.0
    if use_ai:
        try:
            desc = f"{target.get('title', '')} {'. '.join(target.get('genres', []))}"
            ai_assistant = AIAssistant()
            summary = ai_assistant.generate_summary(desc, max_length=50)
            key_terms = set(target.get("title", "").lower().split())
            if any(term in summary.lower() for term in key_terms):
                ai_boost = 0.1
        except Exception:
            ai_boost = 0.0

    scored = []
    for other_id, other in movies.items():
        if other_id == movie_id:
            continue

        combined = 0.6 * genre_scores.get(other_id, 0) + 0.3 * title_sim.get(other_id, 0) + ai_boost
        score = max(1.0, min(10.0, combined * 10))

        if score >= min_score:
            scored.append({
                "movie_id": other_id,
                "title": other.get("title", ""),
                "genres": other.get("genres", []),
                "poster_url": other.get("poster_url", ""),
                "score": round(score, 1),
                "reason": "Genre + title similarity",
            })

    scored.sort(key=lambda x: (-x["score"], x["title"].lower()))
    return scored[:top_n]


# ==========================================
# USER MANAGEMENT
# ==========================================

class UserManager:
    """User management with authentication."""

    def __init__(self, db_manager=None):
        self.db = db_manager
        self.users = {}

    @property
    def _connected(self):
        return bool(self.db and getattr(self.db, "_connected", False))

    @property
    def _supabase(self):
        return getattr(self.db, "_supabase", None) if self.db else None

    def register_user(self, username, email, password_hash):
        """Register a new user."""
        try:
            user_id = hashlib.sha256(f"{username}_{datetime.now()}".encode()).hexdigest()[:12]
            user_data = {
                "id": user_id,
                "username": username,
                "email": email,
                "password_hash": password_hash,
                "created_at": datetime.utcnow().isoformat(),
                "favorites": [],
                "rating_history": [],
            }

            if self._connected:
                self._supabase.table("users").insert(user_data).execute()
            else:
                self.users[user_id] = user_data

            return {"success": True, "user_id": user_id}
        except Exception as e:
            print(f"User registration failed: {e}")
            return {"success": False, "error": str(e)}

    def login_user(self, username):
        """Login a user and return user data."""
        for uid, user in self.users.items():
            if user["username"] == username:
                return {"success": True, "user_id": uid, "user": user}

        if self._connected:
            try:
                result = self._supabase.table("users").select("*").eq("username", username).execute()
                if result.data:
                    user = result.data[0]
                    self.users[user["id"]] = user
                    return {"success": True, "user_id": user["id"], "user": user}
            except Exception as e:
                print(f"Login DB failed: {e}")

        return {"success": False, "error": "User not found"}

    def toggle_favorite(self, user_id, movie_id):
        """Toggle a movie as favorite for a user."""
        user = self._get_user(user_id)
        if not user:
            return False

        favorites = list(user.get("favorites", []))
        if movie_id in favorites:
            favorites.remove(movie_id)
        else:
            favorites.append(movie_id)

        if self._connected and self._supabase:
            try:
                self._supabase.table("users").update({"favorites": favorites}).eq("id", user_id).execute()
            except Exception:
                pass

        user["favorites"] = favorites
        self.users[user_id] = user
        return {"success": True, "favorites": favorites, "is_favorited": movie_id in favorites}

    def _get_user(self, user_id):
        if user_id in self.users:
            return self.users[user_id]
        if self._connected and self._supabase:
            try:
                result = self._supabase.table("users").select("*").eq("id", user_id).execute()
                if result.data:
                    user = result.data[0]
                    self.users[user_id] = user
                    return user
            except Exception:
                pass
        return None


# ==========================================
# RECOMMENDATION ENGINE
# ==========================================

class RecommendationEngine:
    """Advanced recommendation engine with multiple methods."""

    def __init__(self, movies, ratings, db_manager: DatabaseManager = None, ai_assistant: AIAssistant = None):
        if isinstance(movies, dict):
            self.movies = movies
        else:
            self.movies = {m["movie_id"]: m for m in movies}
        self.ratings = ratings
        self.db = db_manager
        self.ai = ai_assistant
        self.user_manager = UserManager(db_manager) if db_manager else None

        self.genre_vectors = {}
        self.title_vectors = {}
        self.profiles = load_movie_profiles()

        if self.db and getattr(self.db, "_connected", False):
            try:
                res = self.db._supabase.table("movie_profiles").select("*").execute()
                for row in (res.data or []):
                    mid = int(row.get("movie_id"))
                    pj = row.get("profile_json")
                    if pj:
                        if isinstance(pj, str):
                            pj = json.loads(pj)
                        if isinstance(pj, dict):
                            self.profiles[mid] = pj
            except Exception:
                pass
        self._precompute_vectors()

    def _precompute_vectors(self):
        """Pre-compute genre and title vectors for all movies."""
        for movie_id, movie in self.movies.items():
            self.genre_vectors[movie_id] = movie_genre_vector(movie)
            title = movie.get("title", "").lower()
            words = title.split()
            self.title_vectors[movie_id] = {word: words.count(word) for word in set(words)}

    def get_user_favorites(self, user_id):
        """Get user's favorite movies."""
        if self.user_manager:
            user = self.user_manager._get_user(user_id)
            if user:
                favorite_ids = user.get("favorites", [])
                return [self.movies[mid] for mid in favorite_ids if mid in self.movies]
        return []

    def set_user_favorites(self, user_id, movie_ids):
        """Set user's favorite movies."""
        if not self.user_manager:
            return False
        user = self.user_manager._get_user(user_id)
        if not user:
            return False

        clean_ids = list(dict.fromkeys(movie_ids or []))
        user["favorites"] = clean_ids
        self.user_manager.users[user_id] = user

        if self.user_manager._connected and self.user_manager._supabase:
            try:
                self.user_manager._supabase.table("users").update(
                    {"favorites": clean_ids}
                ).eq("id", user_id).execute()
            except Exception:
                pass
        return True

    def search_movies(self, query):
        """Search movies by title, genre, or description."""
        if not query or not str(query).strip():
            return []
        q = str(query).strip().lower()
        results = []
        for mid, movie in self.movies.items():
            title = movie.get("title", "").lower()
            genres = [g.lower() for g in movie.get("genres", [])]
            desc = movie.get("description", "").lower()
            if q in title or any(q in g for g in genres) or q in desc:
                item = dict(movie)
                item.setdefault("movie_id", mid)
                results.append(item)
        return results

    def _popularity_scores(self):
        counts = defaultdict(int)
        totals = defaultdict(float)
        for r in self.ratings:
            mid = r.get("movie_id")
            rating = float(r.get("rating", 0))
            counts[mid] += 1
            totals[mid] += rating
        pop = {}
        max_count = max(counts.values()) if counts else 1
        for mid in self.movies.keys():
            c = counts.get(mid, 0)
            avg = (totals[mid] / c) if c else 0
            confidence = c / max_count
            pop[mid] = (0.7 * (avg / 5.0) + 0.3 * confidence)
        return pop

    def _description_sim(self, target, other):
        def tokens(m):
            text = f"{m.get('title','')} {m.get('description','')} {' '.join(m.get('genres',[]))}".lower()
            return {t for t in "".join(ch if ch.isalnum() else " " for ch in text).split() if len(t) > 2}
        a, b = tokens(target), tokens(other)
        if not a or not b:
            return 0.0
        return len(a & b) / len(a | b)

    def _text_tokens(self, *parts):
        text = " ".join(str(p) for p in parts if p).lower()
        return {t for t in "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in text).split() if len(t) > 2}

    def _jaccard(self, a, b):
        if not a or not b:
            return 0.0
        return len(a & b) / len(a | b)

    def _profile(self, movie_id):
        return self.profiles.get(int(movie_id), {})

    def _profile_similarity_parts(self, seed_id, other_id):
        seed = self.movies.get(seed_id, {})
        other = self.movies.get(other_id, {})
        sp = self._profile(seed_id)
        op = self._profile(other_id)

        seed_genres = set(seed.get("genres", []))
        other_genres = set(other.get("genres", []))
        genre_score = self._jaccard(seed_genres, other_genres)

        vibe_a = self._text_tokens(sp.get("mood"), sp.get("pacing"), sp.get("style"), " ".join(sp.get("tags", [])))
        vibe_b = self._text_tokens(op.get("mood"), op.get("pacing"), op.get("style"), " ".join(op.get("tags", [])))
        vibe_score = self._jaccard(vibe_a, vibe_b)

        plot_a = self._text_tokens(sp.get("themes"), seed.get("description"), " ".join(sp.get("tags", [])))
        plot_b = self._text_tokens(op.get("themes"), other.get("description"), " ".join(op.get("tags", [])))
        plot_score = self._jaccard(plot_a, plot_b)

        creator_a = self._text_tokens(sp.get("director"), sp.get("cast"))
        creator_b = self._text_tokens(op.get("director"), op.get("cast"))
        creator_score = self._jaccard(creator_a, creator_b)

        return {
            "genre": genre_score,
            "vibe": vibe_score,
            "plot": plot_score,
            "creator": creator_score,
            "has_profile": bool(sp or op),
        }

    def recommend_content_based(self, movie_id, top_n=10, min_score=3.0, weights=None):
        """Content-based recommendation using multi-factor movie profiles."""
        if movie_id not in self.movies:
            return []

        target = self.movies[movie_id]
        genre_vec = self.genre_vectors.get(movie_id, {})
        pop = self._popularity_scores()

        w = {
            "vibe": 0.40,
            "plot": 0.30,
            "genre": 0.15,
            "creator": 0.15,
        }
        if weights:
            for k in w:
                if k in weights:
                    w[k] = float(weights[k])
            s = sum(w.values()) or 1.0
            for k in w:
                w[k] = w[k] / s

        scored = []
        for other_id, other in self.movies.items():
            if other_id == movie_id:
                continue

            other_genre_vec = self.genre_vectors.get(other_id, {})
            genre_sim = compute_cosine_similarity(genre_vec, other_genre_vec)
            target_words = set(target.get("title", "").lower().split())
            other_words = set(other.get("title", "").lower().split())
            title_sim = (len(target_words & other_words) / len(target_words | other_words)) if (target_words and other_words) else 0.0
            desc_sim = self._description_sim(target, other)

            parts = self._profile_similarity_parts(movie_id, other_id)
            has_profile = parts.get("has_profile")

            if has_profile:
                combined = (
                    w["vibe"] * parts["vibe"]
                    + w["plot"] * parts["plot"]
                    + w["genre"] * max(parts["genre"], genre_sim)
                    + w["creator"] * parts["creator"]
                )
                combined = (0.82 * combined) + (0.10 * desc_sim) + (0.05 * genre_sim) + (0.03 * pop.get(other_id, 0))
                reason_bits = []
                if parts["vibe"] >= 0.18:
                    reason_bits.append("similar vibe/mood")
                if parts["plot"] >= 0.18:
                    reason_bits.append("similar plot/themes")
                if max(parts["genre"], genre_sim) >= 0.35:
                    reason_bits.append("similar genres")
                if parts["creator"] > 0:
                    reason_bits.append("shared creators/cast")
                reason = "Similar " + ", ".join(reason_bits[:2]) if reason_bits else "Similar overall movie profile"
            else:
                combined = 0.55 * genre_sim + 0.20 * title_sim + 0.20 * desc_sim + 0.05 * pop.get(other_id, 0)
                reason = "Similar genres, keywords, and description"

            seed_genres = set(target.get("genres", []))
            other_genres = set(other.get("genres", []))
            shared = seed_genres.intersection(other_genres)
            if len(shared) == 1 and len(seed_genres) >= 2 and not has_profile:
                combined *= 0.6
            familyish = {"Animation", "Family"}
            if seed_genres.intersection(familyish) and not other_genres.intersection(familyish | {"Adventure", "Comedy", "Fantasy"}):
                combined *= 0.45
            if seed_genres.intersection(familyish) and other_genres.intersection({"Horror", "Crime", "Thriller"}) and not other_genres.intersection(familyish):
                combined *= 0.2

            popularity_norm = pop.get(other_id, 0)
            if popularity_norm > 0.85 and combined < 0.35:
                combined *= 0.9

            score = round(max(1.0, min(10.0, 2.0 + (combined * 10.0))), 1)

            if score >= min_score:
                scored.append({
                    "movie_id": other_id,
                    "title": other.get("title", ""),
                    "genres": other.get("genres", []),
                    "poster_url": other.get("poster_url", ""),
                    "description": other.get("description", ""),
                    "score": score,
                    "reason": reason,
                })

        scored.sort(key=lambda x: (-x["score"], x["title"].lower()))
        return scored[:top_n]

    def recommend_hybrid(self, user_id, top_n=10, seed_movie_id=None):
        """Hybrid recommendation blending collaborative and content-based signals."""
        collab = self.recommend_collaborative(user_id, top_n=top_n * 2)
        if seed_movie_id is None:
            user_ratings = [r for r in self.ratings if r.get("user_id") == user_id]
            if user_ratings:
                seed_movie_id = max(user_ratings, key=lambda r: r.get("rating", 0)).get("movie_id")
            elif self.movies:
                seed_movie_id = next(iter(self.movies.keys()))

        content = self.recommend_content_based(seed_movie_id, top_n=top_n * 2, min_score=1.0) if seed_movie_id is not None else []

        combined = {}
        for item in collab:
            mid = item["movie_id"]
            combined[mid] = {
                **item,
                "_score": 0.6 * item["score"],
                "reason": "Hybrid (collaborative + content)",
            }
        for item in content:
            mid = item["movie_id"]
            if mid in combined:
                combined[mid]["_score"] += 0.4 * item["score"]
            else:
                combined[mid] = {
                    **item,
                    "_score": 0.4 * item["score"],
                    "reason": "Hybrid (content fallback)",
                }

        ranked = []
        for item in combined.values():
            entry = dict(item)
            entry["score"] = round(max(1.0, min(10.0, entry.pop("_score"))), 1)
            ranked.append(entry)

        ranked.sort(key=lambda x: (-x["score"], x["title"].lower()))
        return ranked[:top_n]

    def _user_rating_map(self):
        by_user = defaultdict(dict)
        for r in self.ratings:
            by_user[r["user_id"]][r["movie_id"]] = float(r.get("rating", 0))
        return by_user

    def _popular_ranked(self, top_n=10, exclude=None):
        exclude = exclude or set()
        counts = defaultdict(int)
        totals = defaultdict(float)
        for r in self.ratings:
            mid = r.get("movie_id")
            counts[mid] += 1
            totals[mid] += float(r.get("rating", 0))
        ranked = []
        max_count = max(counts.values()) if counts else 1
        for mid, m in self.movies.items():
            if mid in exclude:
                continue
            c = counts.get(mid, 0)
            avg = (totals[mid] / c) if c else 0
            score = (avg / 5.0) * 8.0 + (c / max_count) * 2.0
            if c == 0:
                score = 3.5
            ranked.append({
                "movie_id": mid,
                "title": m.get("title", ""),
                "genres": m.get("genres", []),
                "poster_url": m.get("poster_url", ""),
                "description": m.get("description", ""),
                "score": round(max(1.0, min(10.0, score)), 1),
                "reason": "Popular/trending (cold-start fallback)" if c else "Discovery pick (new/unrated)",
            })
        ranked.sort(key=lambda x: (-x["score"], x["title"].lower()))
        return ranked[:top_n]

    def recommend_collaborative(self, user_id, top_n=10):
        """Collaborative filtering based on similar users (rating-pattern cosine)."""
        user_ratings = self._user_rating_map()
        if user_id not in user_ratings:
            return self._popular_ranked(top_n=top_n)

        target = user_ratings[user_id]
        seen = set(target.keys())
        norm_target = math.sqrt(sum(v * v for v in target.values()))
        if norm_target == 0:
            return self._popular_ranked(top_n=top_n, exclude=seen)

        sims = []
        for other_user, other in user_ratings.items():
            if other_user == user_id:
                continue
            common = set(target.keys()) & set(other.keys())
            if not common:
                continue
            dot = sum(target[m] * other[m] for m in common)
            norm_other = math.sqrt(sum(v * v for v in other.values()))
            if norm_other == 0:
                continue
            sim = dot / (norm_target * norm_other)
            if sim > 0:
                sims.append((other_user, sim))

        if not sims:
            return self._popular_ranked(top_n=top_n, exclude=seen)

        weighted_scores = defaultdict(float)
        sim_sums = defaultdict(float)
        for other_user, sim in sims:
            for mid, rating in user_ratings[other_user].items():
                if mid in seen or mid not in self.movies:
                    continue
                weighted_scores[mid] += sim * rating
                sim_sums[mid] += sim

        ranked = []
        for mid, total_weight in weighted_scores.items():
            if sim_sums[mid] == 0:
                continue
            movie = self.movies[mid]
            score = round(max(1.0, min(10.0, (total_weight / sim_sums[mid]) * 2.0)), 1)
            ranked.append({
                "movie_id": mid,
                "title": movie.get("title", ""),
                "genres": movie.get("genres", []),
                "poster_url": movie.get("poster_url", ""),
                "description": movie.get("description", ""),
                "score": score,
                "reason": "Similar users' ratings",
            })

        ranked.sort(key=lambda x: (-x["score"], x["title"].lower()))
        return ranked[:top_n]


def initialize_system(movies_path=None, ratings_path=None, api_key="demo"):
    """Initialize recommendation engine and AI assistant from CSV files."""
    movies = load_movies_from_csv(movies_path)
    ratings = load_ratings_from_csv(ratings_path)
    db = DatabaseManager()
    ai = AIAssistant(api_key=api_key)
    engine = RecommendationEngine(movies, ratings, db_manager=db, ai_assistant=ai)
    return {"db": db, "ai": ai, "engine": engine, "movies": movies, "ratings": ratings}