import os
import pandas as pd
from sqlalchemy import create_engine, text

PWD = os.environ["MYSQL_PWD"]
engine = create_engine(f"mysql+pymysql://root:{PWD}@localhost:3306/cfpb")

df = pd.read_csv("data/clean/complaints_final.csv", dtype=str)

with engine.begin() as conn:
    conn.execute(text("DROP TABLE IF EXISTS complaints"))
    conn.execute(text("""
        CREATE TABLE complaints (
            complaint_id                 INT PRIMARY KEY,
            date_received                DATE NOT NULL,
            product                      VARCHAR(100) NOT NULL,
            sub_product                  VARCHAR(150),
            issue                        VARCHAR(150),
            sub_issue                    VARCHAR(200),
            company                      VARCHAR(255) NOT NULL,
            state                        VARCHAR(50),
            submitted_via                VARCHAR(50),
            date_sent_to_company         DATE,
            company_response_to_consumer VARCHAR(100),
            timely_response              VARCHAR(5),
            is_credit_bureau             TINYINT NOT NULL,
            relief_flag                  TINYINT
        )
    """))

df.to_sql("complaints", engine, if_exists="append", index=False, chunksize=10_000, method="multi")

with engine.connect() as conn:
    n = conn.execute(text("SELECT COUNT(*) FROM complaints")).scalar()
print(f"Rows in MySQL: {n:,}")
assert n == len(df) == 1_246_470