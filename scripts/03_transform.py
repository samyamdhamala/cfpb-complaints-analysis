import pandas as pd

df = pd.read_csv("data/clean/complaints_2023_2025.csv", dtype=str)
start_rows = len(df)

with open("logs/transform_log.txt", "w") as log:
    def out(line=""):
        print(line)
        log.write(str(line) + "\n")

    # 1. Drop rows missing both sub_product and issue
    blank = df["sub_product"].isna() | df["issue"].isna()
    dropped = blank.sum()
    df = df[~blank]
    out(f"Dropped rows with blank sub_product/issue: {dropped}")

    # 2. Map renamed products onto current names
    CREDIT_SUBS = ["General-purpose credit card or charge card", "Store credit card"]
    old_card = df["product"] == "Credit card or prepaid card"
    df.loc[old_card & df["sub_product"].isin(CREDIT_SUBS), "product"] = "Credit card"
    df.loc[old_card & ~df["sub_product"].isin(CREDIT_SUBS), "product"] = "Prepaid card"

    df["product"] = df["product"].replace({
        "Payday loan, title loan, or personal loan":
            "Payday loan, title loan, personal loan, or advance loan"
    })

    # 3. Flag the three credit bureaus
    BUREAUS = [
        "EQUIFAX, INC.",
        "Experian Information Solutions Inc.",
        "TRANSUNION INTERMEDIATE HOLDINGS, INC.",
    ]
    df["is_credit_bureau"] = df["company"].isin(BUREAUS).astype(int)

    # 4. Relief flag: 1 = relief, 0 = no relief, blank = outcome unknown
    RELIEF_MAP = {
        "Closed with monetary relief": 1,
        "Closed with non-monetary relief": 1,
        "Closed with explanation": 0,
        "Untimely response": 0,
    }
    df["relief_flag"] = df["company_response_to_consumer"].map(RELIEF_MAP).astype("Int64")

    # 5. Prove the transforms did what we intended
    assert len(df) == start_rows - dropped
    assert "Credit card or prepaid card" not in df["product"].values
    assert "Payday loan, title loan, or personal loan" not in df["product"].values
    assert df["product"].nunique() == 10, df["product"].unique()

    out(f"Final rows: {len(df):,}")
    out("\nProducts after mapping:")
    out(df["product"].value_counts())
    out(f"\nCredit bureau rows: {df['is_credit_bureau'].sum():,}")
    out(f"Relief flag unknown (in progress / blank): {df['relief_flag'].isna().sum()}")
    out(f"Overall relief rate: {df['relief_flag'].mean():.2%}")

    df.to_csv("data/clean/complaints_final.csv", index=False)