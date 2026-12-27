-- Supabase schema for Movie Recommendation demo (Grade 5)
-- Run this in Supabase SQL Editor.

CREATE TABLE IF NOT EXISTS movies (
  id BIGINT PRIMARY KEY,
  title TEXT NOT NULL,
  genres TEXT NOT NULL,
  poster_url TEXT,
  description TEXT
);

-- For existing DBs created without description/id identity:
ALTER TABLE movies ADD COLUMN IF NOT EXISTS description TEXT;

CREATE TABLE IF NOT EXISTS ratings (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id BIGINT NOT NULL,
  movie_id BIGINT NOT NULL REFERENCES movies(id) ON DELETE CASCADE,
  rating NUMERIC NOT NULL
);

-- App users (simple auth for demo)
CREATE TABLE IF NOT EXISTS app_users (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Watchlist / liked movies
CREATE TABLE IF NOT EXISTS watchlist (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES app_users(id) ON DELETE CASCADE,
  movie_id BIGINT NOT NULL REFERENCES movies(id) ON DELETE CASCADE,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(user_id, movie_id)
);

-- Seed movies (upsert by id)
INSERT INTO movies (id, title, genres, poster_url, description) VALUES
(1,'The Matrix','Action|Sci-Fi','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-matrix.jpg','A hacker discovers reality is a simulation and joins a rebellion against its machine overlords.'),
(2,'John Wick','Action|Thriller','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/john-wick.jpg','A retired hitman returns to the underworld to avenge the killing of his dog, a final gift from his wife.'),
(3,'Inception','Action|Sci-Fi|Thriller','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/inception.jpg','A skilled thief enters people''s dreams to plant an idea, risking everything in layered subconscious heists.'),
(4,'The Notebook','Romance|Drama','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-notebook.jpg','A poor young man and a rich young woman fall in love aboard an ill-fated ship, remembered years later.'),
(5,'Pride and Prejudice','Romance|Drama','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/pride-and-prejudice.jpg','A tender romance about two lovers from different worlds whose bond is tested by time and memory.'),
(6,'Ratatouille','Animation|Comedy|Family','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/ratatouille.jpg','A rat with a passion for cooking secretly helps a young kitchen worker become a top Paris chef.'),
(7,'Finding Nemo','Animation|Adventure|Family','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/finding-nemo.jpg','After his son is captured, a timid clownfish crosses the ocean with a forgetful friend to bring him home.'),
(8,'Toy Story','Animation|Adventure|Family','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/toy-story.jpg','A cowboy toy feels threatened by a new space ranger until they must work together to get back home.'),
(9,'The Avengers','Action|Sci-Fi','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/avengers.jpg','A team of superheroes reunites to stop a powerful villain threatening humanity.'),
(10,'The Dark Knight','Action|Crime|Drama','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-dark-knight.jpg','Batman faces the Joker, a criminal mastermind who plunges Gotham into chaos to test its moral limits.'),
(11,'Avengers: Endgame','Action|Sci-Fi|Adventure','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/avengers-endgame.jpg','Earth''s mightiest heroes assemble to stop Loki and an alien invasion in New York City.'),
(12,'The Lion King','Animation|Drama|Family','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/lion-king.jpg','A lion cub prince flees his kingdom after tragedy and returns as an adult to reclaim his place.'),
(13,'Inside Out','Animation|Comedy|Family','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/inside-out.jpg','A girl whose emotions come to life must navigate a difficult move and learn that sadness has value.'),
(14,'The Hangover','Comedy','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-hangover.jpg','Three friends retrace a wild bachelor party in Las Vegas to find the missing groom before the wedding.'),
(15,'Superbad','Comedy','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/superbad.jpg','Two mismatched detectives team up to solve a case that becomes an unlikely friendship.'),
(16,'Interstellar','Sci-Fi|Drama|Adventure','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/interstellar.jpg','A former pilot leads a mission through a wormhole to find a new home for humanity as Earth fades.'),
(17,'The Godfather','Crime|Drama','https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=500&auto=format&fit=crop','The aging patriarch of an organized crime dynasty transfers control to his reluctant son.'),
(18,'Pulp Fiction','Crime|Drama|Thriller','https://images.unsplash.com/photo-1594909122845-11baa439b7bf?w=500&auto=format&fit=crop','Interwoven crime stories in Los Angeles unfold with dark humor, violence, and unforgettable dialogue.'),
(19,'Forrest Gump','Drama|Romance','https://images.unsplash.com/photo-1524985069026-dd778a71c7b4?w=500&auto=format&fit=crop','A kind-hearted man witnesses historic moments while pursuing his lifelong love, Jenny.'),
(20,'The Shawshank Redemption','Drama','https://images.unsplash.com/photo-1478720568477-152d9b164e26?w=500&auto=format&fit=crop','A banker sentenced for a crime he didn''t commit forms a deep friendship and plans hope behind bars.'),
(21,'Gladiator','Action|Drama|Adventure','https://images.unsplash.com/photo-1534447677768-be436bb09401?w=500&auto=format&fit=crop','A betrayed Roman general becomes a gladiator and fights his way toward justice for his family.'),
(22,'Parasite','Drama|Thriller','https://images.unsplash.com/photo-1517604931442-7e0c8ed2963c?w=500&auto=format&fit=crop','A poor family schemes to infiltrate a wealthy household, exposing class tensions with shocking turns.'),
(23,'Spider-Man: Into the Spider-Verse','Animation|Action|Adventure','https://images.unsplash.com/photo-1531259683007-016a7b628fc3?w=500&auto=format&fit=crop','Teenager Miles Morales becomes Spider-Man and teams up with heroes from other dimensions.'),
(24,'Coco','Animation|Family|Adventure','https://images.unsplash.com/photo-1512149177596-f817c7ef5d4c?w=500&auto=format&fit=crop','A young musician journeys to the Land of the Dead to uncover his family''s hidden history.'),
(25,'Mad Max: Fury Road','Action|Sci-Fi|Thriller','https://images.unsplash.com/photo-1485846234645-a62644f84728?w=500&auto=format&fit=crop','In a desert wasteland, rebels flee a tyrant in a high-octane chase for freedom.'),
(26,'La La Land','Romance|Drama|Comedy','https://images.unsplash.com/photo-1514525253161-7a46d19cd819?w=500&auto=format&fit=crop','An aspiring actress and a jazz musician fall in love while chasing their dreams in Los Angeles.'),
(27,'The Grand Budapest Hotel','Comedy|Drama','https://images.unsplash.com/photo-1460881680858-30d872d5b530?w=500&auto=format&fit=crop','A legendary concierge and his protege get caught up in a murder mystery and a stolen painting.'),
(28,'Se7en','Crime|Thriller|Drama','https://images.unsplash.com/photo-1509347528160-9a9e33742cdb?w=500&auto=format&fit=crop','Two detectives hunt a serial killer who uses the seven deadly sins as his motive.'),
(29,'The Social Network','Drama','https://images.unsplash.com/photo-1522202176988-66273c2fd55f?w=500&auto=format&fit=crop','The turbulent founding of Facebook sparks ambition, betrayal, and legal battles.'),
(30,'Dune','Sci-Fi|Adventure|Drama','https://images.unsplash.com/photo-1446776811953-b23d57bd21aa?w=500&auto=format&fit=crop','A gifted young noble travels to a dangerous desert planet where spice, power, and destiny collide.')
ON CONFLICT (id) DO UPDATE SET title=EXCLUDED.title, genres=EXCLUDED.genres, poster_url=EXCLUDED.poster_url, description=EXCLUDED.description;

INSERT INTO ratings (user_id, movie_id, rating) VALUES
(1,1,5),(1,2,4),(1,3,5),(1,7,4),(1,11,5),
(2,4,5),(2,5,4),(2,12,5),(2,6,3),
(3,8,5),(3,9,4),(3,15,5),(3,10,4),
(4,1,4),(4,3,5),(4,6,5),(4,13,4),
(5,2,5),(5,7,5),(5,14,5),(5,3,4),
(6,4,4),(6,5,5),(6,12,4),(6,13,3),
(7,8,4),(7,9,5),(7,10,3),(7,15,4),
(8,1,5),(8,11,4),(8,2,4),(8,6,5)
ON CONFLICT DO NOTHING;

-- RLS / grants (demo-friendly)
GRANT USAGE ON SCHEMA public TO anon;
GRANT SELECT ON TABLE movies, ratings TO anon;
GRANT SELECT, INSERT, UPDATE ON TABLE app_users TO anon;
GRANT SELECT, INSERT, DELETE ON TABLE watchlist TO anon;

ALTER TABLE movies ENABLE ROW LEVEL SECURITY;
ALTER TABLE ratings ENABLE ROW LEVEL SECURITY;
ALTER TABLE app_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE watchlist ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "public read movies" ON movies;
CREATE POLICY "public read movies" ON movies FOR SELECT TO anon USING (true);

DROP POLICY IF EXISTS "public read ratings" ON ratings;
CREATE POLICY "public read ratings" ON ratings FOR SELECT TO anon USING (true);

DROP POLICY IF EXISTS "public read app_users" ON app_users;
DROP POLICY IF EXISTS "public insert app_users" ON app_users;
CREATE POLICY "public read app_users" ON app_users FOR SELECT TO anon USING (true);
CREATE POLICY "public insert app_users" ON app_users FOR INSERT TO anon WITH CHECK (true);

DROP POLICY IF EXISTS "public read watchlist" ON watchlist;
DROP POLICY IF EXISTS "public insert watchlist" ON watchlist;
DROP POLICY IF EXISTS "public delete watchlist" ON watchlist;
CREATE POLICY "public read watchlist" ON watchlist FOR SELECT TO anon USING (true);
CREATE POLICY "public insert watchlist" ON watchlist FOR INSERT TO anon WITH CHECK (true);
CREATE POLICY "public delete watchlist" ON watchlist FOR DELETE TO anon USING (true);

-- Favorites table (kept for compatibility)
CREATE TABLE IF NOT EXISTS favorites (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id BIGINT NOT NULL,
  movie_id BIGINT NOT NULL REFERENCES movies(id) ON DELETE CASCADE,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(user_id, movie_id)
);
GRANT SELECT, INSERT, DELETE ON TABLE favorites TO anon;
ALTER TABLE favorites ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "public read favorites" ON favorites;
DROP POLICY IF EXISTS "public insert favorites" ON favorites;
DROP POLICY IF EXISTS "public delete favorites" ON favorites;
CREATE POLICY "public read favorites" ON favorites FOR SELECT TO anon USING (true);
CREATE POLICY "public insert favorites" ON favorites FOR INSERT TO anon WITH CHECK (true);
CREATE POLICY "public delete favorites" ON favorites FOR DELETE TO anon USING (true);
