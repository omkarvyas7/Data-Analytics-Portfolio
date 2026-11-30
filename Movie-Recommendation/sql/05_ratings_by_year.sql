-- Ratings per year: one row per year with ratings, active users, average rating.
-- The data is a sample of 610 users, so yearly counts reflect who was sampled, not platform volume.
-- The first and last years (1996, 2018) are partial.
SELECT CAST(strftime('%Y', datetime(timestamp, 'unixepoch')) AS INTEGER) AS rating_year,
       COUNT(*)                AS ratings,
       COUNT(DISTINCT userId)  AS active_users,
       ROUND(AVG(rating), 3)   AS avg_rating
FROM ratings
GROUP BY rating_year
ORDER BY rating_year;
