import duckdb

duckdb.sql("""
    SELECT is_fraud, count(*) AS tx, round(avg(amount), 1) AS avg_amount
    FROM 'toy.csv'
    GROUP BY is_fraud
    ORDER BY is_fraud
""").show()

duckdb.sql("""
    SELECT card, count(*) AS tx, max(amount) AS biggest
    FROM 'toy.csv'
    WHERE hour >= 22 OR hour < 4
    GROUP BY card
    ORDER BY biggest DESC
    LIMIT 5
""").show()
