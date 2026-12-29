import duckdb

con = duckdb.connect("fds.duckdb")
con.execute("""
    CREATE OR REPLACE TABLE transactions AS
    WITH raw AS (
        SELECT * FROM read_csv('raw/tx_*.csv', delim='|', header=true,
                               all_varchar=true, union_by_name=true)
    ),
    cards AS (
        SELECT cc_num, 'C' || lpad(row_number() OVER (ORDER BY cc_num)::VARCHAR, 4, '0') AS card_id
        FROM (SELECT DISTINCT cc_num FROM raw)
    )
    SELECT trans_num AS tx_id,
           card_id,
           (trans_date || ' ' || trans_time)::TIMESTAMP AS ts,
           amt::DOUBLE AS amount,
           category,
           is_fraud::INTEGER AS is_fraud
    FROM raw JOIN cards USING (cc_num)
    WHERE trans_date < '2026-01-01'
    ORDER BY ts, tx_id
""")

bad = con.execute("""
    SELECT count(*) FROM transactions
    WHERE amount IS NULL OR amount <= 0 OR ts IS NULL OR is_fraud NOT IN (0, 1)
""").fetchall()[0][0]
assert bad == 0, f"이상한 줄이 {bad}개 있어요"

con.sql("SELECT count(*) AS tx, sum(is_fraud) AS fraud, count(DISTINCT card_id) AS cards FROM transactions").show()
con.sql("""
    SELECT hour(ts) AS hour, count(*) AS tx, round(100 * avg(is_fraud), 2) AS fraud_percent
    FROM transactions GROUP BY hour ORDER BY hour
""").show()
