import pandas as pd

df = pd.read_csv("data/clean/complaints_2023_2025.csv", dtype=str)

# Convert the date columns from text to real dates
df["date_received"] = pd.to_datetime(df["date_received"])
df["date_sent_to_company"] = pd.to_datetime(df["date_sent_to_company"])

with open("logs/quality_log.txt", "w") as log:
    def out(line=""):
        print(line)
        log.write(str(line) + "\n")

    out(f"Rows: {len(df):,}")
    out(f"Duplicate complaint IDs: {df['complaint_id'].duplicated().sum():,}")
    out(f"Date range: {df['date_received'].min().date()} to {df['date_received'].max().date()}")

    lag = (df["date_sent_to_company"] - df["date_received"]).dt.days
    out(f"Sent to company BEFORE received: {(lag < 0).sum():,}")
    out(f"Lag days: median {lag.median()}, max {lag.max()}")

    out("\nBlanks per column:")
    out(df.isna().sum())

    out("\nTimely response values:")
    out(df["timely_response"].value_counts(dropna=False))

    out("\nCompany response values:")
    out(df["company_response_to_consumer"].value_counts(dropna=False))

    # Monthly complaint counts per product name, to find where renamed products switch over
    monthly = (
        df.groupby([df["date_received"].dt.to_period("M"), "product"])
        .size()
        .unstack(fill_value=0)
    )
    monthly.to_csv("logs/monthly_by_product.csv")
    out("\nRows where sub_product or issue is blank:")
    out(df[df["sub_product"].isna() | df["issue"].isna()][["complaint_id", "product", "sub_product", "issue"]])

    out("\nTop 10 longest lags:")
    df["lag_days"] = lag
    out(df.nlargest(10, "lag_days")[["complaint_id", "product", "company", "date_received", "date_sent_to_company", "lag_days"]])

    out("\nBlank sub_issue share by product:")
    out(df.groupby("product")["sub_issue"].apply(lambda s: s.isna().mean()).sort_values(ascending=False).round(3))

    # How should "Credit card or prepaid card" be split?
    out("\nSub-products under the old combined card product:")
    out(df[df["product"] == "Credit card or prepaid card"]["sub_product"].value_counts())

    # What caused the January 2025 spike?
    jan25 = df[df["date_received"].dt.to_period("M") == "2025-01"]
    for p in ["Money transfer, virtual currency, or money service", "Checking or savings account"]:
        sub = jan25[jan25["product"] == p]
        out(f"\nJan 2025 | {p} | top companies:")
        out(sub["company"].value_counts().head(5))
        out(f"Jan 2025 | {p} | top issues:")
        out(sub["issue"].value_counts().head(5))

    # Is debt collection growth spread out, or driven by a few companies?
    dc = df[df["product"] == "Debt collection"]
    out("\nDebt collection | top companies by year:")
    out(dc.groupby([dc["date_received"].dt.year, "company"]).size().groupby(level=0).nlargest(3))