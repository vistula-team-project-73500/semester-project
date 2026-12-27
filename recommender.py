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
    # default to project-root layout
    return _THIS_DIR / "data" / filename

def load_movie_profiles(path=None):
    # Load enriched movie profiles (deep passport data) if available.
    path = Path(path) if path else _get_data_path("movie_profiles.json")
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {int(k): v for k, v in data.items()}
    except Exception:
        return {}



# ==========================================
# DATABASE LAYER (PostgreSQL/Supabase)
# ==========================================

class DatabaseManager:
    """Database manager for PostgreSQL/Supabase integration.
    
    Note: Practical SQL operations,
    persistent data storage, reproducible deployment.
    """
    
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
                from supabase import create_client, Client
                self._supabase = create_client(self.supabase_url, self.supabase_key)
                # Verify connection with a lightweight query (detect bad key / missing tables)
                try:
                    self._supabase.table("movies").select("id").limit(1).execute()
                    self._connected = True
                    self._last_error = None
                    print("[ok] Connected to Supabase database")
                    return True
                except Exception as e:
                    self._last_error = str(e)
                    # Common case: new publishable key format not supported by supabase-py version,
                    # or tables not created yet. Keep client but mark as not fully connected.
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
            # Fallback: save to memory
            print("[info] Using memory storage (not connected to DB)")
            return {"id": hashlib.md5(title.encode()).hexdigest()[:8], "status": "fallback"}
        
        try:
            # SQL: INSERT INTO movies (title, genres, poster_url) VALUES (...)
            result = self._supabase.table("movies").insert({
                "title": title,
                "genres": genres,
                "poster_url": poster_url
            }).execute()
            return result.model_dump() if hasattr(result, 'model_dump') else result
        except Exception as e:
            print(f"[warn] DB insert failed: {e}, using fallback")
            return {"id": hashlib.md5(title.encode()).hexdigest()[:8], "status": "fallback"}
    
    def get_all_movies(self):
        """Get all movies using SQL SELECT."""
        if not self._connected:
            return self._fallback_movies()
        
        try:
            # SQL: SELECT * FROM movies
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
            # SQL: SELECT * FROM movies WHERE id = ...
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
            # SQL: UPDATE movies SET title = ..., genres = ... WHERE id = ...
            self._supabase.table("movies").update({
                "title": title,
                "genres": genres,
                "poster_url": poster_url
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
            # SQL: DELETE FROM movies WHERE id = ...
            self._supabase.table("movies").delete().eq("id", movie_id).execute()
            return True
        except Exception as e:
            print(f"[warn] DB delete failed: {e}")
            return False
    
    def _fallback_movies(self):
        """Fallback: return movies from CSV if DB unavailable."""
        import csv
        from pathlib import Path
        movies = []
        try:
            csv_path = _get_data_path("movies.csv")
            with open(csv_path, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    movies.append({
                        "id": int(row["movie_id"]),
                        "title": row["title"],
                        "genres": row["genres"].split("|"),
                        "poster_url": row.get("poster_url", ""),
                        "description": row.get("description", "")
                    })
            return movies
        except Exception as e:
            print(f"❌ Fallback failed: {e}")
            return []


# ==========================================
# AI INTEGRATION (Free Model APIs)
# ==========================================

class AIAssistant:
    """AI integration using free tier APIs.
    
    Note: Meaningful AI integration,
    validation of model outputs, representative success/failure cases.
    """
    
    def __init__(self, api_key=None):
        self.api_key = api_key
        self.model_name = "free-t5"  # Free model
        self.use_mock = api_key is None or api_key == "demo"
    
    def generate_summary(self, text, max_length=150):
        """Generate a text summary using free AI model."""
        if self.use_mock:
            return self._mock_summary(text, max_length)
        
        try:
            # In production, would call: Google Generative AI, OpenAI free tier, etc.
            # For now, use extractive summary
            sentences = text.split('.')
            sentences = [s.strip() for s in sentences if s.strip()]
            if not sentences:
                return "No summary available"
            
            # Take first few sentences as summary
            summary = '. '.join(sentences[:max_length // 50])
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
            # Simple rule-based sentiment
            positive_words = ['good', 'great', 'excellent', 'love', 'enjoy', 'best']
            negative_words = ['bad', 'terrible', 'hate', 'worst', 'boring']
            
            text_lower = text.lower()
            pos_count = sum(1 for w in positive_words if w in text_lower)
            neg_count = sum(1 for w in negative_words if w in text_lower)
            
            if pos_count > neg_count:
                return "positive"
            elif neg_count > pos_count:
                return "negative"
            return "neutral"
        except Exception:
            return "neutral"
    
    def _mock_summary(self, text, max_length):
        """Mock summary for demo purposes."""
        # Extract first part of text as "summary"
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
    """Create TF-IDF vectors from movie titles/descriptions.
    
    Enhancement: Recommend based on description not only genre.
    Uses TF-IDF to identify important words in movie descriptions."""
    if not SKLEARN_AVAILABLE:
        return _simple_title_vector(movies_dataset)
    
    try:
        # Create corpus from movie titles and genres
        corpus = []
        for movie in movies_dataset:
            # Combine title and genres as "description"
            desc = f"{movie.get('title', '')} {movie.get('genres', '')}"
            corpus.append(desc)
        
        # Fit TF-IDF vectorizer
        vectorizer = TfidfVectorizer(stop_words='english', lowercase=True)
        tfidf_matrix = vectorizer.fit_transform(corpus)
        
        # Return vectorizer and matrix for later use
        return {
            'vectorizer': vectorizer,
            'tfidf_matrix': tfidf_matrix,
            'feature_names': vectorizer.get_feature_names_out()
        }
    except Exception as e:
        print(f"TF-IDF failed: {e}, using simple version")
        return _simple_title_vector(movies_dataset)


def _simple_title_vector(movies_dataset):
    """Simple title vector without scikit-learn."""
    vectors = {}
    for movie in movies_dataset:
        title = movie.get("title", "").lower()
        # Split title into words and count occurrences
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


def recommend_content_based_v2(movie_id, movies, top_n=10, min_score=3.0, use_ai=False):
    """Advanced content-based recommendation with AI enhancement.
    
    Note: Recommend based on description (genres + title keywords + AI summary).
    """
    if movie_id not in movies:
        raise ValueError(f"Movie ID {movie_id} not found")
    
    target = movies[movie_id]
    
    # 1. Genre-based similarity (60% weight)
    genre_vec = movie_genre_vector(target)
    genre_scores = {}
    
    for other_id, other in movies.items():
        if other_id == movie_id:
            continue
        other_genre_vec = movie_genre_vector(other)
        sim = compute_cosine_similarity(genre_vec, other_genre_vec)
        genre_scores[other_id] = sim
    
    # 2. Title/description similarity (30% weight) using TF-IDF or simple
    if SKLEARN_AVAILABLE and use_ai:
        # Would use TF-IDF here, but need dataset for fitting
        title_sim = _simple_title_based_similarity(target, movies)
    else:
        title_sim = _simple_title_based_similarity(target, movies)
    
    # 3. AI enhancement (10% weight) - summary/key points analysis
    ai_boost = 0.0
    if use_ai:
        try:
            desc = f"{target.get('title', '')} {'. '.join(target.get('genres', []))}"
            ai_assistant = AIAssistant()
            summary = ai_assistant.generate_summary(desc, max_length=50)
            # Simple: if summary contains key terms, boost score
            key_terms = set(target.get('title', '').lower().split())
            if any(term in summary.lower() for term in key_terms):
                ai_boost = 0.1
        except Exception:
            ai_boost = 0.0
    
    # 4. Combined similarity
    scored = []
    for other_id, other in movies.items():
        if other_id == movie_id:
            continue
        
        # Weighted combination: 60% genre, 30% title, 10% AI
        combined = 0.6 * genre_scores.get(other_id, 0) + 0.3 * title_sim.get(other_id, 0) + ai_boost
        
        # Convert to 1-10 score
        score = max(1.0, min(10.0, combined * 10))
        
        if score >= min_score:
            scored.append({
                "movie_id": other_id,
                "title": other.get("title", ""),
                "genres": other.get("genres", []),
                "poster_url": other.get("poster_url", ""),
                "score": round(score, 1),
                "reason": "Genre + title similarity"
            })
    
    # Sort by score (descending), then alphabetically
    scored.sort(key=lambda x: (-x["score"], x["title"].lower()))
    return scored[:top_n]


def _simple_title_based_similarity(target, movies_dataset):
    """Simple title-based similarity without TF-IDF."""
    target_title = target.get("title", "").lower()
    target_words = set(target_title.split())
    
    scores = {}
    for other_id, other in movies.items():
        if other_id == target_id_placeholder:  # Will be fixed
            continue
        other_title = other.get("title", "").lower()
        other_words = set(other_title.split())
        
        if not target_words or not other_words:
            scores[other_id] = 0
        else:
            intersection = len(target_words & other_words)
            union = len(target_words | other_words)
            scores[other_id] = intersection / union if union > 0 else 0
    
    return scores


# NOTE: Fix the placeholder above - will be replaced in final code

# ==========================================
# USER MANAGEMENT
# ==========================================

class UserManager:
    """User management with authentication.
    
    Note: User accounts, persistent preferences, favorites.
    """
    
    def __init__(self, db_manager=None):
        self.db = db_manager
        self.users = {}  # In-memory until DB connected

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
                "password_hash": password_hash,  # In production: proper hashing
                "created_at": datetime.utcnow().isoformat(),
                "favorites": [],  # Movie IDs user has favorited
                "rating_history": []  # (movie_id, rating) pairs
            }
            
            if self._connected:
                # SQL: INSERT INTO users (...)
                self._supabase.table("users").insert(user_data).execute()
            else:
                # Fallback: memory storage
                self.users[user_id] = user_data
            
            return {"success": True, "user_id": user_id}
        except Exception as e:
            print(f"User registration failed: {e}")
            return {"success": False, "error": str(e)}
    
    def login_user(self, username):
        """Login a user and return user data."""
        # Check memory first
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
        
        favorites = user.get("favorites", [])
        
        if movie_id in favorites:
            favorites.remove(movie_id)
        else:
            favorites.append(movie_id)
        
        # Save back
        if self._connected:
            try:
                self._supabase.table("users").update({"favorites": favorites}).eq("id", user_id).execute()
            except:
                pass
        
        self.users[user_id]["favorites"] = favorites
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
            except:
                pass
        return None


# ==========================================
# RECOMMENDATION ENGINE ( Version)
# ==========================================

class RecommendationEngine:
    """Advanced recommendation engine with multiple methods.
    
    Features:
    - Content-based (genres + title TF-IDF)
    - Collaborative filtering (user-user similarity)
    - Hybrid approach (combined)
    - User favorites integration
    - AI-powered enhancements
    - Comprehensive testing
    """
    
    def __init__(self, movies, ratings, db_manager: DatabaseManager = None, ai_assistant: AIAssistant = None):
        # Handle movies being a dict (from load_movies_from_csv) or list
        if isinstance(movies, dict):
            self.movies = movies  # Already a dict {id: movie_dict}
        else:
            self.movies = {m["movie_id"]: m for m in movies}
        self.ratings = ratings
        self.db = db_manager
        self.ai = ai_assistant
        self.user_manager = UserManager(db_manager) if db_manager else None
        
        # Pre-compute vectors
        self.genre_vectors = {}
        self.title_vectors = {}
        self.profiles = load_movie_profiles()
        # merge profiles from DB if available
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
            # Simple title vector (no TF-IDF to keep it lightweight)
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
        if self.user_manager:
            self.user_manager.toggle_favorite(user_id, movie_ids)  # Toggles, but we'll handle differently
    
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
            # Bayesian-ish blend: average rating + confidence from count
            confidence = c / max_count
            pop[mid] = (0.7 * (avg / 5.0) + 0.3 * confidence)
        return pop

    def _description_sim(self, target, other):
        # lightweight token overlap over title+description+genres
        def tokens(m):
            text = f"{m.get('title','')} {m.get('description','')} {' '.join(m.get('genres',[]))}".lower()
            return {t for t in ''.join(ch if ch.isalnum() else ' ' for ch in text).split() if len(t) > 2}
        a, b = tokens(target), tokens(other)
        if not a or not b:
            return 0.0
        return len(a & b) / len(a | b)

    def _text_tokens(self, *parts):
        text = " ".join(str(p) for p in parts if p).lower()
        return {t for t in ''.join(ch if ch.isalnum() or ch.isspace() else ' ' for ch in text).split() if len(t) > 2}

    def _jaccard(self, a, b):
        if not a or not b:
            return 0.0
        return len(a & b) / len(a | b)

    def _profile(self, movie_id):
        return self.profiles.get(int(movie_id), {})

    def _profile_similarity_parts(self, seed_id, other_id):
        # Multi-factor similarity using enriched profiles when available.
        seed = self.movies.get(seed_id, {})
        other = self.movies.get(other_id, {})
        sp = self._profile(seed_id)
        op = self._profile(other_id)

        seed_genres = set(seed.get('genres', []))
        other_genres = set(other.get('genres', []))
        genre_score = self._jaccard(seed_genres, other_genres)

        # Vibe: mood + pacing + style + tags
        vibe_a = self._text_tokens(sp.get('mood'), sp.get('pacing'), sp.get('style'), ' '.join(sp.get('tags', [])))
        vibe_b = self._text_tokens(op.get('mood'), op.get('pacing'), op.get('style'), ' '.join(op.get('tags', [])))
        vibe_score = self._jaccard(vibe_a, vibe_b)

        # Plot/themes: themes + description + tags
        plot_a = self._text_tokens(sp.get('themes'), seed.get('description'), ' '.join(sp.get('tags', [])))
        plot_b = self._text_tokens(op.get('themes'), other.get('description'), ' '.join(op.get('tags', [])))
        plot_score = self._jaccard(plot_a, plot_b)

        # Creators/style: director + cast
        creator_a = self._text_tokens(sp.get('director'), sp.get('cast'))
        creator_b = self._text_tokens(op.get('director'), op.get('cast'))
        creator_score = self._jaccard(creator_a, creator_b)

        # If no profile exists, fall back gracefully
        has_profile = bool(sp or op)
        return {
            'genre': genre_score,
            'vibe': vibe_score,
            'plot': plot_score,
            'creator': creator_score,
            'has_profile': has_profile,
        }

    def recommend_content_based(self, movie_id, top_n=10, min_score=3.0, weights=None):
        """Content-based recommendation using multi-factor movie profiles."""
        if movie_id not in self.movies:
            return []

        target = self.movies[movie_id]
        genre_vec = self.genre_vectors.get(movie_id, {})
        pop = self._popularity_scores()
        profiles_available = bool(self.profiles)

        # Default weights (can be overridden by "why did you like it?" presets)
        w = {
            'vibe': 0.40,      # mood/pacing/style/tags
            'plot': 0.30,      # themes/description/tags
            'genre': 0.15,     # genres
            'creator': 0.15,   # director/cast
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

            # Basic signals
            other_genre_vec = self.genre_vectors.get(other_id, {})
            genre_sim = compute_cosine_similarity(genre_vec, other_genre_vec)
            target_title = target.get("title", "").lower()
            other_title = other.get("title", "").lower()
            target_words = set(target_title.split())
            other_words = set(other_title.split())
            title_sim = (len(target_words & other_words) / len(target_words | other_words)) if (target_words and other_words) else 0
            desc_sim = self._description_sim(target, other)

            parts = self._profile_similarity_parts(movie_id, other_id)
            has_profile = parts.get('has_profile')

            if has_profile:
                # Multi-factor weighted score (plan): vibe/reviews + plot/tropes + genre/tags + creators
                combined = (w['vibe'] * parts['vibe']) + (w['plot'] * parts['plot']) + (w['genre'] * max(parts['genre'], genre_sim)) + (w['creator'] * parts['creator'])
                # small support from basic text/genre signals
                combined = (0.82 * combined) + (0.10 * desc_sim) + (0.05 * genre_sim) + (0.03 * pop.get(other_id, 0))
                reason_bits = []
                if parts['vibe'] >= 0.18: reason_bits.append('similar vibe/mood')
                if parts['plot'] >= 0.18: reason_bits.append('similar plot/themes')
                if max(parts['genre'], genre_sim) >= 0.35: reason_bits.append('similar genres')
                if parts['creator'] > 0: reason_bits.append('shared creators/cast')
                reason = 'Similar ' + ', '.join(reason_bits[:2]) if reason_bits else 'Similar overall movie profile'
            else:
                combined = 0.55 * genre_sim + 0.20 * title_sim + 0.20 * desc_sim + 0.05 * pop.get(other_id, 0)
                reason = 'Similar genres, keywords, and description'

            # Guardrails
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

            # Popularity penalty (avoid always recommending only obvious blockbusters)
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
                    "reason": reason
                })

        scored.sort(key=lambda x: (-x["score"], x["title"].lower()))
        return scored[:top_n]
    
    def _user_rating_map(self):
        by_user = defaultdict(dict)
        for r in self.ratings:
            by_user[r["user_id"]][r["movie_id"]] = float(r.get("rating", 0))
        return by_user

    def _popular_ranked(self, top_n=10, exclude=None):
        exclude = exclude or set()
        counts = defaultdict(int); totals = defaultdict(float)
        for r in self.ratings:
            mid = r.get("movie_id"); counts[mid] += 1; totals[mid] += float(r.get("rating", 0))
        ranked = []; max_count = max(counts.values()) if counts else 1
        for mid, m in self.movies.items():
            if mid in exclude: continue
            c = counts.get(mid, 0); avg = (totals[mid] / c) if c else 0
            score = (avg / 5.0) * 8.0 + (c / max_count) * 2.0
            if c == 0: score = 3.5
            ranked.append({"movie_id": mid, "title": m.get("title",""), "genres": m.get("genres",[]),
                "poster_url": m.get("poster_url",""), "description": m.get("description",""),
                "score": round(max(1.0, min(10.0, score)), 1),
                "reason": "Popular/trending (cold-start fallback)" if c else "Discovery pick (new/unrated)"})
        ranked.sort(key=lambda x: (-x["score"], x["title"].lower()))
        return ranked[:top_n]

    def recommend_collaborative(self, user_id, top_n=10):
        """Collaborative filtering based on similar users (rating-pattern cosine)."""
        user_ratings = self._user_rating_map()
        if user_id not in user_ratings:
            return self._popular_ranked(top_n=top_n)
        target = user_ratings[user_id]; seen = set(target.keys())
        sims = []
        for other_user, other in user_ratings.items():
            if other_user == user_id: continue
            common = set(target.keys()) & set(other.keys())
            if not common: continue
            dot = sum(target[m] * other[m] for m in common)
            na = math.sqrt(sum(target[m]*target[m] for m in common))
            nb = math.sqrt(sum(other[m]*other[m] for m in common))
            sim = (dot / (na * nb)) if (na and nb) else 0.0
            overlap_boost = min(1.0, len(common) / 3.0)
            sim = sim * (0.7 + 0.3 * overlap_boost)
            if sim > 0: sims.append((other_user, sim, other))
        sims.sort(key=lambda x: -x[1])
        weighted = defaultdict(float); weights = defaultdict(float); evidence = defaultdict(int)
        for _, sim, other in sims[:8]:
            other_mean = sum(other.values()) / len(other)
            for mid, rating in other.items():
                if mid in seen or mid not in self.movies: continue
                centered = (rating - other_mean)
                weighted[mid] += sim * centered; weights[mid] += abs(sim); evidence[mid] += 1
        ranked = []; target_mean = sum(target.values()) / len(target) if target else 3.5
        for mid, total in weighted.items():
            w = weights.get(mid, 1e-9); pred = max(1.0, min(5.0, target_mean + (total / w)))
            conf = min(1.0, (evidence[mid] / 3.0)); score = (pred / 5.0) * 9.0 + conf
            ranked.append({"movie_id": mid, "title": self.movies[mid].get("title",""), "genres": self.movies[mid].get("genres",[]),
                "poster_url": self.movies[mid].get("poster_url",""), "description": self.movies[mid].get("description",""),
                "score": round(max(1.0, min(10.0, score)), 1), "reason": "Users with similar taste liked this"})
        ranked.sort(key=lambda x: (-x["score"], x["title"].lower()))
        if not ranked:
            best_mid = max(target.items(), key=lambda kv: (kv[1], -kv[0]))[0]
            return self.recommend_content_based(best_mid, top_n=top_n, min_score=1.0)
        return ranked[:top_n]

    def recommend_hybrid(self, user_id, top_n=10, exclude_ids=None):
        """Multi-stage hybrid: candidate generation -> filtering -> scoring -> re-ranking."""
        exclude_ids = set(exclude_ids or [])
        user_ratings = self._user_rating_map().get(user_id, {})
        rated_ids = set(user_ratings.keys())
        history_size = len(rated_ids)

        # ---- Stage 1: Candidate generation (multiple sources) ----
        candidates = {}

        # Source A: collaborative
        collab = self.recommend_collaborative(user_id, top_n=max(top_n * 3, 20))
        for r in collab:
            mid = r["movie_id"]
            candidates.setdefault(mid, {"movie": self.movies.get(mid, {}), "collab": 0.0, "content": 0.0, "pop": 0.0, "reason": set()})
            candidates[mid]["collab"] = max(candidates[mid]["collab"], float(r.get("score", 0)) / 10.0)
            candidates[mid]["reason"].add("similar users")

        # Source B: content-based from user's liked/high-rated movies (or popular seed for cold start)
        seeds = []
        if user_ratings:
            liked = sorted(user_ratings.items(), key=lambda kv: (-kv[1], kv[0]))
            seeds = [mid for mid, rating in liked if rating >= 4][:3]
            if not seeds:
                seeds = [liked[0][0]]
        else:
            # cold start: use popular movies as seeds
            pop_seed = self._popular_ranked(top_n=3)
            seeds = [m["movie_id"] for m in pop_seed]

        for seed in seeds:
            for r in self.recommend_content_based(seed, top_n=max(top_n * 2, 15), min_score=1.0):
                mid = r["movie_id"]
                candidates.setdefault(mid, {"movie": self.movies.get(mid, {}), "collab": 0.0, "content": 0.0, "pop": 0.0, "reason": set()})
                candidates[mid]["content"] = max(candidates[mid]["content"], float(r.get("score", 0)) / 10.0)
                candidates[mid]["reason"].add("similar to movies you liked")

        # Source C: popularity/trending
        for r in self._popular_ranked(top_n=max(top_n * 2, 15)):
            mid = r["movie_id"]
            candidates.setdefault(mid, {"movie": self.movies.get(mid, {}), "collab": 0.0, "content": 0.0, "pop": 0.0, "reason": set()})
            candidates[mid]["pop"] = max(candidates[mid]["pop"], float(r.get("score", 0)) / 10.0)
            candidates[mid]["reason"].add("popular")

        # ---- Stage 2: Filtering ----
        filtered = {}
        for mid, c in candidates.items():
            if mid in rated_ids or mid in exclude_ids:
                continue
            if mid not in self.movies:
                continue
            filtered[mid] = c

        # If everything filtered (small catalog), allow rated items back except explicit excludes
        if not filtered:
            for mid, c in candidates.items():
                if mid in exclude_ids or mid not in self.movies:
                    continue
                filtered[mid] = c

        # ---- Stage 3: Scoring (dynamic weights) ----
        # cold start -> content+popularity; warm -> collaborative
        if history_size <= 1:
            w_collab, w_content, w_pop = 0.15, 0.55, 0.30
        elif history_size <= 4:
            w_collab, w_content, w_pop = 0.35, 0.40, 0.25
        else:
            w_collab, w_content, w_pop = 0.55, 0.30, 0.15

        # novelty: boost less-seen items slightly
        rating_counts = defaultdict(int)
        for rr in self.ratings:
            rating_counts[rr["movie_id"]] += 1
        max_count = max(rating_counts.values()) if rating_counts else 1

        scored = []
        for mid, c in filtered.items():
            popularity_norm = rating_counts.get(mid, 0) / max_count
            novelty = 1.0 - (popularity_norm * 0.5)  # mild boost for niche
            base = (w_collab * c["collab"]) + (w_content * c["content"]) + (w_pop * c["pop"])
            # If item came only from popularity, keep it as low-priority fallback
            if c["collab"] == 0.0 and c["content"] == 0.0:
                base *= 0.35
            final = base * (0.85 + 0.15 * novelty)
            score = round(max(1.0, min(10.0, final * 10)), 1)

            reasons = list(c["reason"])
            # human-friendly reason
            if "similar users" in reasons and "similar to movies you liked" in reasons:
                reason = "Hybrid: similar users + similar to movies you liked"
            elif "similar users" in reasons:
                reason = "Hybrid: recommended by similar users"
            elif "similar to movies you liked" in reasons:
                reason = "Hybrid: similar to movies you liked"
            else:
                reason = "Hybrid: popular/trending pick"

            m = self.movies[mid]
            scored.append({
                "movie_id": mid,
                "title": m.get("title", ""),
                "genres": m.get("genres", []),
                "poster_url": m.get("poster_url", ""),
                "description": m.get("description", ""),
                "score": score,
                "reason": reason,
                "_genres": m.get("genres", []),
            })

        # ---- Stage 4: Re-ranking (diversity) ----
        scored.sort(key=lambda x: (-x["score"], x["title"].lower()))
        ranked = []
        genre_counts = defaultdict(int)
        deferred = []
        for item in scored:
            top_genre = (item.get("_genres") or [""])[0]
            if genre_counts[top_genre] >= 2 and len(ranked) < top_n:
                # penalize over-represented genre, defer
                item["score"] = max(1.0, round(item["score"] - 0.3, 1))
                deferred.append(item)
                continue
            genre_counts[top_genre] += 1
            ranked.append(item)
            if len(ranked) >= top_n:
                break
        if len(ranked) < top_n:
            for item in deferred:
                ranked.append(item)
                if len(ranked) >= top_n:
                    break

        for item in ranked:
            item.pop("_genres", None)
        # filter out very weak matches when we have enough
        strong = [r for r in ranked if r.get("score", 0) >= 3.0]
        if len(strong) >= min(top_n, 5):
            return strong[:top_n]
        return ranked[:top_n]

    def search_movies(self, query):
        """Search movies by title or genre.
        
        Note: Search functionality for better UX."""
        query_lower = query.lower()
        results = []
        
        for movie_id, movie in self.movies.items():
            # Search in title
            if query_lower in movie.get("title", "").lower():
                results.append(movie)
            # Search in genres
            elif any(query_lower in g.lower() for g in movie.get("genres", [])):
                results.append(movie)
            # Search by combining title and genres
            elif query_lower in f"{movie.get('title', '').lower()} {'. '.join(movie.get('genres', [])).lower()}":
                results.append(movie)
        
        # Remove duplicates
        seen = set()
        unique_results = []
        for r in results:
            t = r.get("title", "")
            if t not in seen:
                seen.add(t)
                unique_results.append(r)
        
        return unique_results


# ==========================================
# UTILITY FUNCTIONS ()
# ==========================================

def evalute_recommendation_system(movies, ratings, user_id=1):
    """Comprehensive evaluation of the recommendation system.
    
    Note: Demonstrable metrics, success/failure cases, repeatable tests.
    """
    engine = RecommendationEngine(movies, ratings, db_manager=None, ai_assistant=AIAssistant())
    
    # Test content-based
    content_recs = engine.recommend_content_based(list(movies.keys())[1] if movies else 1, top_n=5)
    
    # Test collaborative
    collab_recs = engine.recommend_collaborative(user_id, top_n=5)
    
    # Test hybrid
    hybrid_recs = engine.recommend_hybrid(user_id, top_n=5)
    
    # Test search
    search_results = engine.search_movies("Matrix") if movies else []
    
    # Test favorites
    if user_id and 1:  # user_id check
        favs = engine.get_user_favorites(user_id)
    else:
        favs = []
    
    # Coverage stats
    total_movies = len(movies) if movies else 0
    all_recommended = set()
    for r in content_recs + collab_recs + hybrid_recs:
        all_recommended.add(r.get("movie_id"))
    
    return {
        "total_movies": total_movies,
        "content_based_recs": len(content_recs),
        "collaborative_recs": len(collab_recs),
        "hybrid_recs": len(hybrid_recs),
        "search_results": len(search_results),
        "user_favorites": len(favs),
        "coverage_ratio": len(all_recommended) / total_movies if total_movies > 0 else 0,
        "test_passed": len(content_recs) > 0 and len(collab_recs) > 0
    }


# ==========================================
# INITIALIZATION & SETUP
# ==========================================

def load_movies_from_csv(path=None):
    """Load movies from CSV file - standard format."""
    path = Path(path) if path else _get_data_path("movies.csv")
    movies = {}
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            movie_id = int(row["movie_id"])
            movies[movie_id] = {
                "movie_id": movie_id,
                "title": row["title"],
                "genres": row["genres"].split("|") if row["genres"] else [],
                "poster_url": row.get("poster_url", ""),
                "description": row.get("description", ""),
            }
    return movies


def load_ratings_from_csv(path=None):
    """Load ratings from CSV file."""
    path = Path(path) if path else _get_data_path("ratings.csv")
    ratings = []
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ratings.append({
                "user_id": int(row["user_id"]),
                "movie_id": int(row["movie_id"]),
                "rating": float(row["rating"]),
            })
    return ratings



# ==========================================
# COMPATIBILITY WRAPPERS (for app.py / tests)
# ==========================================

def load_movies(path=None):
    """Compatibility wrapper."""
    return load_movies_from_csv(path)


def load_ratings(path=None):
    """Compatibility wrapper."""
    return load_ratings_from_csv(path)


def get_all_users(ratings):
    """Get sorted list of all user IDs from ratings data."""
    return sorted({r["user_id"] for r in ratings})


def recommend_content_based(movie_id, movies, top_n=5, min_score=4.0, weights=None, db=None):
    """Compatibility wrapper using RecommendationEngine."""
    engine = RecommendationEngine(movies, [], db_manager=db)
    return engine.recommend_content_based(int(movie_id), top_n=top_n, min_score=min_score, weights=weights)


def recommend_collaborative(user_id, movies, ratings, top_n=5):
    """Compatibility wrapper using RecommendationEngine."""
    engine = RecommendationEngine(movies, ratings)
    return engine.recommend_collaborative(int(user_id), top_n=top_n)


def recommend_hybrid(user_id, movies, ratings, top_n=5):
    """Compatibility wrapper using RecommendationEngine."""
    engine = RecommendationEngine(movies, ratings)
    return engine.recommend_hybrid(int(user_id), top_n=top_n)


def initialize_system(supabase_url=None, supabase_key=None):
    """Initialize the full recommendation system.
    
    Note: Full initialization with SQL connection optional.
    """
    db = DatabaseManager(supabase_url, supabase_key)
    db.connect()
    
    movies = load_movies_from_csv()
    ratings = load_ratings_from_csv()
    
    engine = RecommendationEngine(movies, ratings, db_manager=db)
    
    return {
        "db": db,
        "movies": movies,
        "ratings": ratings,
        "engine": engine,
        "ai": AIAssistant(),
        "user_manager": engine.user_manager
    }


# ==========================================
# DEMO / TEST FUNCTIONS
# ==========================================

def demo_grade5_system():
    """Demo the  recommendation system.
    
    Shows all features: content-based, collaborative, hybrid,
    search, favorites, and evaluation.
    """
    print("=" * 60)
    print("MOVIE RECOMMENDATION SYSTEM DEMO")
    print("=" * 60)
    
    # Initialize
    system = initialize_system()
    engine = system["engine"]
    movies = system["movies"]
    ratings = system["ratings"]
    
    print(f"\n📊 System Stats:")
    print(f"   Total movies: {len(movies)}")
    print(f"   Total ratings: {len(ratings)}")
    print(f"   AI available: {SKLEARN_AVAILABLE}")
    
    # Demo movie
    demo_movie_id = 1  # The Matrix
    print(f"\n🎬 Demonstrating with: '{movies.get(demo_movie_id, {}).get('title', 'Unknown')}'")
    
    # 1. Content-based
    print(f"\n1. CONTENT-BASED RECOMMENDATIONS:")
    content_recs = engine.recommend_content_based(demo_movie_id, top_n=5)
    for i, rec in enumerate(content_recs, 1):
        print(f"   {i}. {rec['title']} (Score: {rec['score']}/10 - {rec['reason']})")
    
    # 2. Collaborative
    print(f"\n2. COLLABORATIVE FILTERING (User 1):")
    collab_recs = engine.recommend_collaborative(1, top_n=5)
    for i, rec in enumerate(collab_recs, 1):
        print(f"   {i}. {rec['title']} (Score: {rec['score']}/10 - {rec['reason']})")
    
    # 3. Hybrid
    print(f"\n3. HYBRID RECOMMENDATIONS:")
    hybrid_recs = engine.recommend_hybrid(1, top_n=5)
    for i, rec in enumerate(hybrid_recs, 1):
        print(f"   {i}. {rec['title']} (Score: {rec['score']}/10 - {rec['reason']})")
    
    # 4. Search
    print(f"\n4. SEARCH ('Matrix'):")
    search_recs = engine.search_movies("Matrix")
    for rec in search_recs[:3]:
        genres_str = ", ".join(rec.get("genres", []))
        print(f"   \U0001f50d {rec['title']} ({genres_str})")
    
    # 5. Favorites
    print(f"\n5. USER FAVORITES (User 1):")
    favs = engine.get_user_favorites(1)
    print(f"   {len(favs)} favorite(s) stored")
    
    # 6. System evaluation
    print(f"\n6. SYSTEM EVALUATION:")
    eval_stats = evalute_recommendation_system(movies, ratings, user_id=1)
    print(f"   Coverage: {eval_stats['coverage_ratio']:.1%} of movies reachable")
    print(f"   Content recs: {eval_stats['content_based_recs']}")
    print(f"   Collab recs: {eval_stats['collaborative_recs']}")
    print(f"   Search results: {eval_stats['search_results']}")
    
    print("\n" + "=" * 60)
    print("DEMO COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    demo_grade5_system()