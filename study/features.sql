SELECT
    tx_id, card_id, ts, amount, category, is_fraud,
    hour(ts)   AS hour,
    isodow(ts) AS weekday,
    amount / avg(amount) OVER card_30d          AS amount_vs_card,
    amount / avg(amount) OVER card_category_90d AS amount_vs_category,
    count(*) OVER card_1h                       AS tx_count_1h,
    count(*) OVER card_24h                      AS tx_count_24h,
    coalesce(sum(amount) OVER card_24h, 0)      AS amount_sum_24h,
    date_diff('second', max(ts) OVER card_past, ts) / 60.0 AS minutes_since_prev
FROM transactions
WINDOW
    card_1h AS (PARTITION BY card_id ORDER BY ts
        RANGE BETWEEN INTERVAL 1 HOUR PRECEDING AND INTERVAL 1 SECOND PRECEDING),
    card_24h AS (PARTITION BY card_id ORDER BY ts
        RANGE BETWEEN INTERVAL 24 HOUR PRECEDING AND INTERVAL 1 SECOND PRECEDING),
    card_30d AS (PARTITION BY card_id ORDER BY ts
        RANGE BETWEEN INTERVAL 30 DAY PRECEDING AND INTERVAL 1 SECOND PRECEDING),
    card_category_90d AS (PARTITION BY card_id, category ORDER BY ts
        RANGE BETWEEN INTERVAL 90 DAY PRECEDING AND INTERVAL 1 SECOND PRECEDING),
    card_past AS (PARTITION BY card_id ORDER BY ts
        RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 1 SECOND PRECEDING)
