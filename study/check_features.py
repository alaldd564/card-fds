import duckdb
import pandas as pd

from data import add_features

con = duckdb.connect("fds.duckdb", read_only=True)
rows = con.execute("SELECT * FROM transactions WHERE card_id = 'C0005' ORDER BY ts").df()

def features(rows):
    memory = duckdb.connect()
    memory.register("transactions", rows)
    return add_features(memory)

before = features(rows.head(200))
after = features(rows).head(200)
pd.testing.assert_frame_equal(before, after)
print("미래 거래를 넣어도 과거 피처가 그대로예요.")
