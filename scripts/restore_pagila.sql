-- Run this after restoring the base Pagila schema/data.
UPDATE film
SET streaming_available = CASE
    WHEN rating IN ('G', 'PG') THEN TRUE
    WHEN film_id % 3 = 0 THEN TRUE
    ELSE FALSE
END;
