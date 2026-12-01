-- SQLite. All transactions and merchants are fictional.
DROP TABLE IF EXISTS transactions;
CREATE TABLE transactions (
    transaction_id INTEGER PRIMARY KEY,
    transaction_date TEXT NOT NULL,
    merchant TEXT NOT NULL,
    channel TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    outcome TEXT NOT NULL CHECK (outcome IN ('approved', 'declined'))
);

-- Build 8,000 reproducible attempts across two comparable weekends.
WITH RECURSIVE ids(id) AS (
    SELECT 1
    UNION ALL
    SELECT id + 1 FROM ids WHERE id < 8000
), features AS (
    SELECT id,
           date('2026-09-12', printf('+%d days',
               CASE WHEN id > 4000 THEN 7 ELSE 0 END + ((id / 2) % 2))) AS day,
           CASE (id % 5)
               WHEN 0 THEN 'Cedar Market' WHEN 1 THEN 'North Books'
               WHEN 2 THEN 'Union Outfitters' WHEN 3 THEN 'Harbour Cafe'
               ELSE 'Parkside Goods'
           END AS merchant,
           CASE id % 2 WHEN 0 THEN 'online' ELSE 'in_store' END AS channel,
           500 + ((id * 107) % 19500) AS amount_cents,
           ((id * id * 173 + id * 687 + 13) % 997) AS score
    FROM ids
)
INSERT INTO transactions
SELECT id, day, merchant, channel, amount_cents,
       CASE WHEN score < CASE
            WHEN id > 4000 AND merchant = 'Union Outfitters' AND channel = 'online'
            THEN 290 ELSE 50 END
       THEN 'declined' ELSE 'approved' END
FROM features;

-- Question 1: Did the decline rate change, or did only volume change?
SELECT CASE WHEN transaction_date < '2026-09-19' THEN 'baseline' ELSE 'comparison' END AS weekend,
       COUNT(*) AS attempts,
       SUM(outcome = 'declined') AS declines,
       ROUND(100.0 * AVG(outcome = 'declined'), 2) AS decline_rate_pct
FROM transactions
GROUP BY weekend
ORDER BY weekend;

-- Question 2: Which merchant and channel generated the most excess declines?
WITH segment_counts AS (
    SELECT merchant, channel,
           SUM(transaction_date < '2026-09-19') AS baseline_attempts,
           SUM(transaction_date >= '2026-09-19') AS comparison_attempts,
           SUM(transaction_date < '2026-09-19' AND outcome = 'declined') AS baseline_declines,
           SUM(transaction_date >= '2026-09-19' AND outcome = 'declined') AS comparison_declines
    FROM transactions
    GROUP BY merchant, channel
)
SELECT merchant, channel, baseline_attempts, comparison_attempts,
       ROUND(100.0 * baseline_declines / baseline_attempts, 2) AS baseline_rate_pct,
       ROUND(100.0 * comparison_declines / comparison_attempts, 2) AS comparison_rate_pct,
       ROUND(comparison_declines - comparison_attempts * 1.0 *
             baseline_declines / baseline_attempts, 1) AS excess_declines
FROM segment_counts
WHERE baseline_attempts >= 100 AND comparison_attempts >= 100
ORDER BY excess_declines DESC, merchant, channel;
