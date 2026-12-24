-- 거래마다 "그 거래 직전까지" 알 수 있는 정보만으로 피처를 만든다.
-- 모든 윈도의 끝이 1초 전이라 현재 거래와 미래 거래는 들어가지 않는다.
-- 학습과 API가 이 파일을 함께 쓴다. 두 곳의 계산이 달라지는 문제를 막기 위해서다.
SELECT
    tx_id,
    card_id,
    ts,
    amount,
    category,
    hour(ts)                                                    AS hour,
    isodow(ts)                                                  AS weekday,
    amount / avg(amount) OVER card_30d                          AS amount_vs_card,
    amount / avg(amount) OVER card_category_90d                 AS amount_vs_category,
    count(*) OVER card_1h                                       AS tx_count_1h,
    count(*) OVER card_24h                                      AS tx_count_24h,
    coalesce(sum(amount) OVER card_24h, 0)                      AS amount_sum_24h,
    date_diff('second', max(ts) OVER card_all, ts) / 60.0       AS minutes_since_prev,
    -- 하버사인 거리(km)
    2 * 6371 * asin(least(1, sqrt(
        pow(sin(radians(merch_lat - home_lat) / 2), 2)
        + cos(radians(home_lat)) * cos(radians(merch_lat))
          * pow(sin(radians(merch_long - home_long) / 2), 2)
    )))                                                         AS home_distance_km,
    is_fraud
FROM transactions
WINDOW
    card_1h AS (
        PARTITION BY card_id ORDER BY ts
        RANGE BETWEEN INTERVAL 1 HOUR PRECEDING AND INTERVAL 1 SECOND PRECEDING
    ),
    card_24h AS (
        PARTITION BY card_id ORDER BY ts
        RANGE BETWEEN INTERVAL 24 HOUR PRECEDING AND INTERVAL 1 SECOND PRECEDING
    ),
    card_30d AS (
        PARTITION BY card_id ORDER BY ts
        RANGE BETWEEN INTERVAL 30 DAY PRECEDING AND INTERVAL 1 SECOND PRECEDING
    ),
    card_category_90d AS (
        PARTITION BY card_id, category ORDER BY ts
        RANGE BETWEEN INTERVAL 90 DAY PRECEDING AND INTERVAL 1 SECOND PRECEDING
    ),
    card_all AS (
        PARTITION BY card_id ORDER BY ts
        RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 1 SECOND PRECEDING
    )
