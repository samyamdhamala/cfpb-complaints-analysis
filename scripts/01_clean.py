import pandas as pd

RAW_PATH = "data/raw/complaints.csv"

KEEP_COLS = [ 
    "Date received", "Product", "Sub-product", "Issue", "Sub-issue",
    "Company","State", "Submitted via", "Date sent to company", 
    "Company response to consumer","Timely response?","Complaint ID"  
]


PRODUCTS = [
    "Debt collection",
    "Credit card",
    "Checking or savings account",
    "Money transfer, virtual currency, or money service",
    "Mortgage",
    "Payday loan, title loan, or personal loan",
    "Payday loan, title loan, personal loan, or advance loan",
    "Prepaid card",
    "Debt or credit management",
    "Vehicle loan or lease",
    "Student loan",
    "Credit card or prepaid card",
]

START = "2023-01-01"
END = "2025-12-31"

total_rows = 0
kept= []

for chunk in pd.read_csv(RAW_PATH, usecols=KEEP_COLS, dtype=str, chunksize=200_000):
    total_rows += len(chunk)

    mask = (
        (chunk["Date received"]>= START) & 
        (chunk["Date received"]<= END) & 
        (chunk["Product"].isin(PRODUCTS))
    )


    kept.append(chunk[mask])

df = pd.concat(kept, ignore_index=True)

print(f"Total rows read : {total_rows:,}")
print(f"Rows kept:        {len(df):,}")


# 1. Fail loudly if the numbers ever drift
assert total_rows == 19_556_230, f"Expected 19,556,230 rows read, got {total_rows:,}"
assert len(df) == 1_246_475, f"Expected 1,246,475 rows kept, got {len(df):,}"

# 2. Rename columns to snake_case for MySQL
df.columns = (
    df.columns.str.lower()
    .str.replace("?", "", regex=False)
    .str.replace(" ", "_", regex=False)
    .str.replace("-", "_", regex=False)
)

# 3. Save the filtered data
df.to_csv("data/clean/complaints_2023_2025.csv", index=False)

# 4. Write the log
with open("logs/clean_log.txt", "w") as log:
    log.write(f"Source rows read: {total_rows:,} (expected 19,556,230)\n")
    log.write(f"Rows kept after filter: {len(df):,} (expected 1,246,475, CFPB site count)\n")
    log.write(f"Columns: {list(df.columns)}\n")

print(df.columns.tolist())