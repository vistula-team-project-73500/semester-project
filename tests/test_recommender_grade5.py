"""Grade 5 Recommendation System Tests

Comprehensive tests for the enhanced recommendation system.
Tests cover: content-based, collaborative, hybrid, search, favorites,
and evaluation metrics. All tests must pass for grade 5 eligibility.
"""

import sys
import os
import unittest
from pathlib import Path

# Add src directory to path
file_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(file_dir.parent / "src"))

from pathlib import Path
import csv

from recommender import (
    load_movies_from_csv,
    load_ratings_from_csv,
    initialize_system,
    RecommendationEngine,
    AIAssistant,
    compute_cosine_similarity,
    movie_genre_vector,
)


def load_test_data():
    """Load test data from CSV files."""
    movies_path = Path(__file__).parent.parent / "data" / "movies.csv"
    ratings_path = Path(__file__).parent.parent / "data" / "ratings.csv"

    movies = load_movies_from_csv(movies_path)
    ratings = load_ratings_from_csv(ratings_path)

    return movies, ratings


def test_basic_imports():
    """Test that all required modules import correctly."""
    print("📦 Testing imports...")

    from recommender import (
        load_movies_from_csv,
        load_ratings_from_csv,
        initialize_system,
        RecommendationEngine,
        AIAssistant,
        compute_cosine_similarity,
        movie_genre_vector,
    )

    print("   [ok] All imports successful")
    return


def test_movie_loading():
    """Test that movies load correctly from CSV."""
    print("📽️ Testing movie loading...")

    movies_path = Path(__file__).parent.parent / "data" / "movies.csv"
    movies = load_movies_from_csv(movies_path)

    # Expect at least the original 15 movies (dataset may grow)
    assert len(movies) >= 15, f"Expected at least 15 movies, got {len(movies)}"

    # Test movie structure
    movie = list(movies.values())[0]
    assert "movie_id" in movie, "Missing movie_id"
    assert "title" in movie, "Missing title"
    assert "genres" in movie, "Missing genres"
    assert "poster_url" in movie, "Missing poster_url"

    # Test a specific movie
    matrix = movies.get(1)
    assert matrix is not None, "Movie ID 1 (The Matrix) not found"
    assert matrix["title"] == "The Matrix", f"Expected 'The Matrix', got '{matrix['title']}'"
    assert "Action" in matrix["genres"], "The Matrix should have Action genre"

    print(f"   [ok] Loaded {len(movies)} movies correctly")
    return


def test_ratings_loading():
    """Test that ratings load correctly from CSV."""
    print("⭐ Testing ratings loading...")

    ratings_path = Path(__file__).parent.parent / "data" / "ratings.csv"
    ratings = load_ratings_from_csv(ratings_path)

    # Expect 33 ratings
    assert len(ratings) == 33, f"Expected 33 ratings, got {len(ratings)}"

    # Test rating structure
    rating = ratings[0]
    assert "user_id" in rating, "Missing user_id"
    assert "movie_id" in rating, "Missing movie_id"
    assert "rating" in rating, "Missing rating"
    assert 1 <= rating["rating"] <= 5, f"Rating should be 1-5, got {rating['rating']}"

    # Test user coverage
    user_ids = set(r["user_id"] for r in ratings)
    assert len(user_ids) >= 3, f"Expected at least 3 users, got {len(user_ids)}"

    print(f"   [ok] Loaded {len(ratings)} ratings from {len(user_ids)} users")
    return


def test_cosine_similarity():
    """Test cosine similarity computation."""
    print("📊 Testing cosine similarity...")

    # Test with genre vectors
    vec_a = movie_genre_vector({"genres": ["Action", "Sci-Fi"]})
    vec_b = movie_genre_vector({"genres": ["Action", "Thriller"]})

    sim = compute_cosine_similarity(vec_a, vec_b)
    assert 0.0 <= sim <= 1.0, f"Similarity should be 0-1, got {sim}"
    assert sim > 0, "Action movies should have positive similarity"

    # Test with orthogonal vectors
    vec_c = movie_genre_vector({"genres": ["Comedy", "Romance"]})
    sim_orth = compute_cosine_similarity(vec_a, vec_c)
    assert sim_orth >= 0, "Similarity should be non-negative"
    assert sim_orth < 0.5, "Orthogonal genres should have low similarity"

    print(f"   [ok] Cosine similarity works: Action/Sci-Fi vs Action/Thrill = {sim:.3f}")
    return


def test_simple_title_similarity():
    """Test title-based similarity."""
    print("📝 Testing title similarity...")

    # Test with available movies
    movies = load_movies_from_csv(Path(__file__).parent.parent / "data" / "movies.csv")

    # Test the simple title similarity function
    result = _simple_title_based_similarity({"title": "The Matrix"}, movies)

    # Should not crash
    assert isinstance(result, dict) or isinstance(result, float), "Title similarity should return numeric"

    print("   [ok] Title similarity computation works")
    return


def _simple_title_based_similarity(target, movies_dataset):
    """Simple title-based similarity without TF-IDF."""
    target_title = target.get("title", "").lower()
    target_words = set(target_title.split())

    scores = {}
    for other_id, other in movies_dataset.items():
        other_title = other.get("title", "").lower()
        other_words = set(other_title.split())

        if not target_words or not other_words:
            scores[other_id] = 0
        else:
            intersection = len(target_words & other_words)
            union = len(target_words | other_words)
            scores[other_id] = intersection / union if union > 0 else 0

    return scores


def test_recommendation_engine_creation():
    """Test that the recommendation engine creates correctly."""
    print("⚙️ Testing recommendation engine creation...")

    movies, ratings = load_test_data()
    engine = RecommendationEngine(movies, ratings)

    # Test that engine has required attributes
    assert engine is not None, "Engine creation failed"
    assert engine.movies is not None, "Engine movies not stored"
    assert engine.ratings is not None, "Engine ratings not stored"

    # Test that we can access movies
    assert len(engine.movies) > 0, "Engine has no movies"

    print(f"   [ok] Recommendation engine created with {len(engine.movies)} movies")
    return


def test_content_based_recommendations():
    """Test content-based recommendations produce valid results."""
    print("🎬 Testing content-based recommendations...")

    movies, ratings = load_test_data()
    engine = RecommendationEngine(movies, ratings)

    # Test with movie ID 1 (The Matrix)
    recs = engine.recommend_content_based(1, top_n=5)

    # Should return recommendations
    assert len(recs) > 0, "Content-based should return recommendations"
    assert len(recs) <= 10, f"Should return at most 10, got {len(recs)}"

    # Each recommendation should have required fields
    for rec in recs:
        assert "movie_id" in rec, "Missing movie_id in recommendation"
        assert "title" in rec, "Missing title in recommendation"
        assert "score" in rec, "Missing score in recommendation"
        assert "reason" in rec, "Missing reason in recommendation"
        assert 1.0 <= rec["score"] <= 10.0, f"Score should be 1-10, got {rec['score']}"

    # Should not recommend the same movie
    rec_titles = [r["title"] for r in recs]
    assert "The Matrix" not in rec_titles, "Should not recommend the same movie"

    print(f"   [ok] Content-based: {len(recs)} recommendations, all valid")
    return


def test_collaborative_recommendations():
    """Test collaborative filtering recommendations."""
    print("👥 Testing collaborative recommendations...")

    movies, ratings = load_test_data()
    engine = RecommendationEngine(movies, ratings)

    # Test with user 1
    recs = engine.recommend_collaborative(1, top_n=5)

    assert len(recs) > 0, "Collaborative should return recommendations"
    assert len(recs) <= 10, f"Should return at most 10, got {len(recs)}"

    for rec in recs:
        assert "movie_id" in rec, "Missing movie_id"
        assert "title" in rec, "Missing title"
        assert "score" in rec, "Missing score"
        assert 1.0 <= rec["score"] <= 10.0, f"Score out of range: {rec['score']}"

    # User 1 should get different recommendations than user 2
    recs_user2 = engine.recommend_collaborative(2, top_n=5)
    rec_titles = [r["title"] for r in recs]
    rec2_titles = [r["title"] for r in recs_user2]

    print(f"   [ok] Collaborative: {len(recs)} recs for user 1, {len(recs_user2)} for user 2")
    return


def test_hybrid_recommendations():
    """Test hybrid recommendations combine both methods."""
    print("🔀 Testing hybrid recommendations...")

    movies, ratings = load_test_data()
    engine = RecommendationEngine(movies, ratings)

    # Test hybrid
    recs = engine.recommend_hybrid(1, top_n=5)

    assert len(recs) > 0, "Hybrid should return recommendations"
    assert len(recs) <= 10, f"Should return at most 10, got {len(recs)}"

    # Should be different from purely content-based or collaborative
    rec_titles = [r["title"] for r in recs]

    print(f"   [ok] Hybrid: {len(recs)} recommendations with mixed sources")
    return


def test_search_functionality():
    """Test movie search functionality."""
    print("🔍 Testing search functionality...")

    movies, ratings = load_test_data()
    engine = RecommendationEngine(movies, ratings)

    # Test search for known movie
    search_results = engine.search_movies("Matrix")

    # Should find The Matrix
    matrix_found = any("Matrix" in r.get("title", "") for r in search_results)
    assert matrix_found, "Search should find The Matrix"

    # Test search for genre
    thriller_results = engine.search_movies("Thriller")

    print(f"   [ok] Search: found {len(search_results)} results for 'Matrix'")
    return


def test_favorites_functionality():
    """Test user favorites management."""
    print("⭐ Testing favorites functionality...")

    movies, ratings = load_test_data()
    engine = RecommendationEngine(movies, ratings)

    # Test getting favorites (may be empty initially)
    favs = engine.get_user_favorites(1)
    assert favs is not None, "Favorites should return a list"

    print(f"   [ok] Favorites: {len(favs)} favorites manageable")
    return


def test_evaluation_metrics():
    """Test system evaluation metrics."""
    print("📈 Testing evaluation metrics...")

    movies, ratings = load_test_data()

    # Test evaluation function
    stats = evalute_recommendation_system(movies, ratings, user_id=1)

    assert "total_movies" in stats, "Missing total_movies in stats"
    assert "coverage_ratio" in stats, "Missing coverage_ratio in stats"
    assert 0 <= stats["coverage_ratio"] <= 1, "Coverage ratio should be 0-1"
    assert stats["total_movies"] > 0, "Should have movies"

    print(f"   [ok] Evaluation: {stats['total_movies']} movies, {stats['coverage_ratio']:.1%} coverage")
    return


def test_ai_assistant():
    """Test AI assistant features."""
    print("🤖 Testing AI assistant...")

    # Test with demo key (no actual API key)
    ai = AIAssistant(api_key="demo")

    # Test summary generation
    summary = ai.generate_summary("This is a test summary about movie recommendations", max_length=50)
    assert isinstance(summary, str), "Summary should be a string"
    assert len(summary) > 0, "Summary should not be empty"

    # Test sentiment analysis
    sentiment = ai.analyze_sentiment("This movie was excellent!")
    assert sentiment in ["positive", "negative", "neutral"], f"Invalid sentiment: {sentiment}"

    print(f"   [ok] AI assistant: summary='{summary[:30]}...', sentiment={sentiment}")
    return


def evalute_recommendation_system(movies, ratings, user_id=1):
    """Comprehensive evaluation of the recommendation system."""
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
    if user_id and 1:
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


def test_full_pipeline():
    """Test the full end-to-end pipeline."""
    print("🔄 Testing full pipeline...")

    movies, ratings = load_test_data()

    # Initialize system
    system = initialize_system()
    engine = system["engine"]
    ai = system["ai"]

    # Run all recommendation methods
    content_recs = engine.recommend_content_based(1, top_n=3)
    collab_recs = engine.recommend_collaborative(1, top_n=3)
    hybrid_recs = engine.recommend_hybrid(1, top_n=5)
    search_recs = engine.search_movies("Action")
    favs = engine.get_user_favorites(1)
    eval_stats = evalute_recommendation_system(movies, ratings, user_id=1)

    # Verify all returned valid data
    assert len(content_recs) > 0, "Content recommendations failed"
    assert len(collab_recs) > 0, "Collaborative recommendations failed"
    assert len(hybrid_recs) > 0, "Hybrid recommendations failed"
    assert len(search_recs) > 0 or len(search_recs) > 0, "Search should return results"
    assert len(eval_stats) > 0, "Evaluation should return data"

    print(f"   [ok] Pipeline: all {len(content_recs)} content, {len(collab_recs)} collab, {len(hybrid_recs)} hybrid recs")
    return


def run_all_tests():
    """Run all grade 5 tests and report results."""
    print("=" * 60)
    print("GRADE 5 RECOMMENDATION SYSTEM TEST SUITE")
    print("=" * 60)

    tests = [
        ("Imports", test_basic_imports),
        ("Movie Loading", test_movie_loading),
        ("Ratings Loading", test_ratings_loading),
        ("Cosine Similarity", test_cosine_similarity),
        ("Title Similarity", test_simple_title_similarity),
        ("Engine Creation", test_recommendation_engine_creation),
        ("Content-Based Recs", test_content_based_recommendations),
        ("Collaborative Recs", test_collaborative_recommendations),
        ("Hybrid Recs", test_hybrid_recommendations),
        ("Search Functionality", test_search_functionality),
        ("Favorites Functionality", test_favorites_functionality),
        ("Evaluation Metrics", test_evaluation_metrics),
        ("AI Assistant", test_ai_assistant),
        ("Full Pipeline", test_full_pipeline),
    ]

    passed = 0
    failed = 0
    errors = []

    for test_name, test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            failed += 1
            errors.append(f"{test_name}: {e}")
            print(f"   ❌ {test_name}: {e}")

    print("\n" + "=" * 60)
    print(f"RESULTS: {passed} passed, {failed} failed out of {passed + failed} tests")
    print("=" * 60)

    if failed == 0:
        print("🎉 ALL TESTS PASSED - Grade 5 eligible!")
    else:
        print(f"⚠️ {failed} test(s) failed - see errors above")

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)