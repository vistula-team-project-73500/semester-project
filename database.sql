-- Supabase schema for Movie Recommendation demo
CREATE TABLE IF NOT EXISTS movies (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  title TEXT NOT NULL,
  genres TEXT NOT NULL,
  poster_url TEXT
);

CREATE TABLE IF NOT EXISTS ratings (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id BIGINT NOT NULL,
  movie_id BIGINT NOT NULL REFERENCES movies(id) ON DELETE CASCADE,
  rating NUMERIC NOT NULL
);

INSERT INTO movies (title, genres, poster_url) VALUES
('The Matrix','Action|Sci-Fi','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-matrix.jpg'),
('John Wick','Action|Thriller','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/john-wick.jpg'),
('Inception','Action|Sci-Fi|Thriller','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/inception.jpg'),
('The Notebook','Romance|Drama','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-notebook.jpg'),
('Pride and Prejudice','Romance|Drama','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/pride-and-prejudice.jpg'),
('Interstellar','Sci-Fi|Drama','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/interstellar.jpg'),
('The Dark Knight','Action|Crime|Drama','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-dark-knight.jpg'),
('Toy Story','Animation|Family|Comedy','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/toy-story.jpg'),
('Finding Nemo','Animation|Family|Adventure','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/finding-nemo.jpg'),
('The Hangover','Comedy','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-hangover.jpg'),
('Avengers','Action|Sci-Fi|Adventure','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/avengers.jpg'),
('Titanic','Romance|Drama','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/titanic.jpg'),
('Shutter Island','Thriller|Drama|Mystery','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/shutter-island.jpg'),
('The Godfather','Crime|Drama','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/the-godfather.jpg'),
('Inside Out','Animation|Family|Comedy','https://vistula-team-project-73500.github.io/ml-recommendation-presentation/images/inside-out.jpg');

INSERT INTO ratings (user_id, movie_id, rating) VALUES
(1,1,5),(1,2,4),(1,3,5),(1,7,4),(1,11,5),
(2,4,5),(2,5,4),(2,12,5),(2,6,3),
(3,8,5),(3,9,4),(3,15,5),(3,10,4),
(4,1,4),(4,3,5),(4,6,5),(4,13,4),
(5,2,5),(5,7,5),(5,14,5),(5,3,4),
(6,4,4),(6,5,5),(6,12,4),(6,13,3),
(7,8,4),(7,9,5),(7,10,3),(7,15,4),
(8,1,5),(8,11,4),(8,2,4),(8,6,5);

GRANT USAGE ON SCHEMA public TO anon;
GRANT SELECT ON TABLE movies, ratings TO anon;

ALTER TABLE movies ENABLE ROW LEVEL SECURITY;
ALTER TABLE ratings ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "public read movies" ON movies;
DROP POLICY IF EXISTS "public read ratings" ON ratings;
CREATE POLICY "public read movies" ON movies FOR SELECT TO anon USING (true);
CREATE POLICY "public read ratings" ON ratings FOR SELECT TO anon USING (true);


-- Favorites table (demonstrates INSERT/SELECT/DELETE for Grade 5)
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
