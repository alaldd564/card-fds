-- 원본 CSV를 분석용 테이블로 옮긴다.
-- 합성 개인정보(이름, 주소, 생년월일, 성별, SSN, 카드번호)는 가져오지 않는다.
CREATE OR REPLACE TABLE transactions AS
WITH raw AS (
    SELECT *
    FROM read_csv(
        $raw_glob,
        delim = '|', header = true, all_varchar = true, union_by_name = true
    )
),
cards AS (
    SELECT cc_num, 'C' || lpad(CAST(row_number() OVER (ORDER BY cc_num) AS VARCHAR), 4, '0') AS card_id
    FROM (SELECT DISTINCT cc_num FROM raw)
)
SELECT
    raw.trans_num                                                  AS tx_id,
    cards.card_id,
    CAST(raw.trans_date || ' ' || raw.trans_time AS TIMESTAMP)     AS ts,
    CAST(raw.amt AS DOUBLE)                                        AS amount,
    raw.category,
    -- 생성기는 정상 가맹점을 포함한 모든 이름 앞에 'fraud_'를 붙인다. 정답으로 오해하지 않게 지운다
    regexp_replace(raw.merchant, '^fraud_', '')                    AS merchant,
    CAST(raw.lat AS DOUBLE)                                        AS home_lat,
    CAST(raw.long AS DOUBLE)                                       AS home_long,
    CAST(raw.merch_lat AS DOUBLE)                                  AS merch_lat,
    CAST(raw.merch_long AS DOUBLE)                                 AS merch_long,
    CAST(raw.is_fraud AS TINYINT)                                  AS is_fraud
FROM raw
JOIN cards USING (cc_num)
WHERE CAST(raw.trans_date AS DATE) < DATE '2026-01-01'
ORDER BY ts, tx_id;
