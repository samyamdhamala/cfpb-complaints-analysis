# CFPB Consumer Complaints: Root Cause and Response Quality Analysis

An end-to-end analytics project on public Consumer Financial Protection Bureau (CFPB) complaint data, built as Python (cleaning and validation) to MySQL (modeling and queries) to Tableau (dashboard).

**Live dashboard:** [Tableau Public](https://public.tableau.com/app/profile/samyam.dhamala/viz/CFPBConsumerComplaints2023to2025RootCausesandReliefRates/CFPBComplaints)

**Status:** complete. Cleaning, validation, MySQL load, SQL analysis and Tableau dashboard are done.

## Business questions

1. **Root cause:** Which issues drive complaint volume within each financial product, and how did that change from 2023 to 2025?
2. **Response quality:** Which companies close complaints on time but rarely provide the consumer any relief?

## Data source

- **Source:** CFPB Consumer Complaint Database, full CSV export (`complaints.csv`, 5.9 GB, 19,556,230 complaints).
- **Downloaded:** December 1, 2026. The database updates daily, so counts pulled on a later date may differ slightly.
- **Scope:** complaints received January 1, 2023 to December 31, 2025, across 12 products.
- **Excluded:** the two credit reporting products ("Credit reporting or other personal consumer reports" and "Credit reporting, credit repair services, or other personal consumer reports"). Together they account for about 8.2 million complaints in this date range, roughly 87% of the total, and would drown out every other product.
- **Filter used on the CFPB site (for reproducibility):**
  https://www.consumerfinance.gov/data-research/consumer-complaints/search/?date_received_max=2025-12-31&date_received_min=2023-01-01&page=1&product=Debt%20collection&product=Credit%20card&product=Checking%20or%20savings%20account&product=Money%20transfer%2C%20virtual%20currency%2C%20or%20money%20service&product=Mortgage&product=Payday%20loan%2C%20title%20loan%2C%20or%20personal%20loan&product=Prepaid%20card&product=Debt%20or%20credit%20management&product=Payday%20loan%2C%20title%20loan%2C%20personal%20loan%2C%20or%20advance%20loan&product=Vehicle%20loan%20or%20lease&product=Student%20loan&product=Credit%20card%20or%20prepaid%20card&searchField=all&size=25&sort=created_date_desc

The CFPB site's filtered export is capped at 100,000 complaints, so the full file was downloaded and filtered in Python.

## Pipeline

| Script | What it does | Output |
|---|---|---|
| `scripts/01_clean.py` | Reads the 5.9 GB file in 200,000-row chunks, keeps 12 columns, filters by date and product, renames columns to snake_case | `data/clean/complaints_2023_2025.csv`, `logs/clean_log.txt` |
| `scripts/02_quality_checks.py` | Duplicate, blank, date range, lag and value checks; monthly counts per product name; investigation queries | `logs/quality_log.txt`, `logs/monthly_by_product.csv` |
| `scripts/03_transform.py` | Drops incomplete rows, maps renamed products, adds `is_credit_bureau` and `relief_flag` | `data/clean/complaints_final.csv`, `logs/transform_log.txt` |
| `scripts/04_load_mysql.py` | Creates a typed MySQL table and loads the final data | MySQL table `cfpb.complaints` |

Run every script from the project root, for example `python scripts/01_clean.py`. The raw file in `data/raw/` is never modified.

## Reconciliation

Each step is checked against the previous one, and the scripts use `assert` so a mismatch stops the run.

| Stage | Rows | Check |
|---|---|---|
| Raw file read | 19,556,230 | Matches the CFPB site total |
| After date and product filter | 1,246,475 | Matches the CFPB site's count for the same filter exactly |
| After cleaning | 1,246,470 | 5 rows dropped (blank sub-product and issue) |
| Loaded into MySQL | 1,246,470 | Matches the cleaned file exactly |

Product mapping reconciliation:

- Credit card: 187,839 (current name) + 32,541 (mapped from old combined product) = 220,380
- Prepaid card: 15,087 + 2,769 = 17,856
- The old combined product had 35,310 complaints, and 32,541 + 2,769 = 35,310, so every row was mapped
- Payday loans: 24,732 + 4,684 (old name) = 29,416

## Data quality findings

- **No duplicate complaint IDs**, all dates inside the filter range, and no complaint sent to a company before it was received.
- **Columns differ from the documentation.** The CFPB field reference lists consumer narrative, consent and "consumer disputed" fields. The downloaded file has 15 columns and none of those three.
- **Product categories were renamed in August 2023.** "Credit card or prepaid card" split into "Credit card" and "Prepaid card", and "Payday loan, title loan, or personal loan" became "Payday loan, title loan, personal loan, or advance loan". August 2023 is the only month where old and new names overlap. Left as-is, trend charts would show false drops and spikes at the switch.
- **"Debt or credit management" first appears in August 2023.** It is a new category, not a rename, so its trend starts there.
- **Blank sub_issue is by design, not an error.** Money transfer and Debt or credit management have no sub-issues (100% blank), and payday loans are about 88% blank.
- **Blank state:** 6,844 rows (0.5%). Excluded from any map view.
- **Non-standard state values:** the state field is meant to hold 2-letter codes, but 121 complaints contain the full text "UNITED STATES MINOR OUTLYING ISLANDS". pandas loaded these silently; the MySQL schema (`state VARCHAR(10)`) rejected them on the first load attempt, which is how they were found. The column was widened to `VARCHAR(50)` and the values kept as-is.
- **Timely response is 97.7% "Yes"** (1,217,895 of 1,246,475), so it barely separates companies and is not used as a headline KPI.
- **Long routing lags exist but are rare.** Median lag from received to sent-to-company is 0 days; the maximum is 544 days.
- **Credit bureaus reappear under other products.** Equifax, Experian and TransUnion account for 181,101 complaints even after excluding the credit reporting products, and they are the top three companies in Debt collection in both 2024 and 2025.

## Cleaning and modeling decisions

- **Product mapping:** "General-purpose credit card or charge card" and "Store credit card" map to Credit card. "General-purpose prepaid card", "Government benefit card", "Gift card", "Payroll card" and "Student prepaid card" map to Prepaid card. The old payday loan name maps to the new one.
- **Dropped rows:** 5 Checking or savings account complaints with both sub-product and issue blank.
- **`relief_flag`:** 1 = closed with monetary or non-monetary relief; 0 = closed with explanation or untimely response (no relief reached the consumer); blank = in progress or no response recorded (215 rows), excluded from the denominator because the outcome is unknown.
- **Overall relief rate:** 21.51% across all companies, but only 16.7% (177,986 of 1,065,157) when the three credit bureaus are excluded. The bureaus close 49.7% of their complaints with relief (90,026 of 181,098), and almost all of it is non-monetary (only 28 complaints got monetary relief). Including them would inflate the headline number, so the dashboard KPI uses 16.7% with bureaus excluded by default, and a filter lets the viewer add them back.
- **`is_credit_bureau`:** 1 for the three national credit bureaus, so Debt collection can be analyzed with and without them.
- **Company comparisons** will use rates with a minimum complaint threshold, not raw counts. The CFPB notes that complaint volume should be read in light of company size and market share.

## Early findings (to be confirmed)

- **January 2025 spike: hypothesis tested, partly rejected.** Money transfer complaints reached 49,743 that month, against about 1,500 in a typical month; Block, Inc. (30,466) and Early Warning Services, the operator of Zelle (16,521), account for 94% of them. Queries are in `sql/01_jan2025_spike.sql`.
  - *Hypothesis:* each company's spike followed a CFPB enforcement action against it.
  - *Test 1, daily counts:* Block went from 5 to 20 complaints a day to 1,448 on January 16, 2025 (the day of the CFPB order against it) and 12,787 on January 17, so its timing matches. Early Warning Services did **not** spike after the December 20, 2024 lawsuit (15 complaints that day); its spike started January 14 to 15, 2025. Navy Federal, with no matching action identified, spiked the same week. Four companies spiking together on January 14 to 18 points to a shared driver rather than four separate events.
  - *Test 2, issue and channel mix:* in the spike week, one issue dominates each company far beyond its December 2024 baseline: "Other transaction problem" is 92% of Block complaints (4% in December) and 86% of Early Warning Services complaints (8% in December); "Problem caused by your funds being low" is 92% of Navy Federal complaints (18% in December). Spike-week complaints came almost entirely through the web form, while December also had phone, referral and mail.
  - *Conclusion:* the uniformity is consistent with coordinated or template-driven filing. Press coverage from 2025 describes social media influencers distributing complaint templates for Cash App and Zelle, but nothing found ties a specific campaign to these dates, so the cause is **not confirmed**.
- **Debt collection grew about 4x**, from 68,106 complaints in 2023 to 283,194 in 2025. The three credit bureaus explain only about 30% of that growth (6,382 to 70,641 complaints). Complaints about all other companies still grew about 3.4x (61,724 to 212,553), so the trend is real and not just credit reporting complaints leaking into another category. Bureau share of debt collection complaints: 9.4% in 2023, 30.2% in 2024, 24.9% in 2025.

- **Response quality (question 2).** Excluding the three credit bureaus, 137 companies received at least 1,000 complaints in 2023 to 2025. 36 of them (26%) closed **every** complaint without relief, almost all while responding on time (most 98% to 100% timely). Examples: Early Warning Services (22,099 complaints, 0% relief, 100% timely), National Credit Systems (7,850, 0%), Affirm Holdings (5,272, 0%). At the other end, a few debt collectors report relief on nearly every complaint (Kriya Capital 100%, Capio Partners 99.7%). Caveat: response categories are reported by the companies themselves, and "closed with explanation" can be the correct outcome when nothing was owed, so a 0% relief rate is a pattern worth reviewing, not proof of wrongdoing.

## Next steps

- [x] Load into MySQL and confirm the row count
- [x] SQL analysis of the January 2025 spike (`sql/01_jan2025_spike.sql`)
- [x] Test the January 2025 hypothesis with daily counts and issue mix
- [x] Tableau Public dashboard: KPIs, annotated monthly trend, issue heat map by product, company relief ranking (LOD expression for company volume, parameter-controlled minimum threshold, company type filter applied to all sheets)
- [x] Publish and link the dashboard here
- [ ] Test whether the 2025 jump in "threatened legal action" debt collection complaints shows the same template pattern as the January 2025 spike

## Tools

Python (pandas), MySQL, SQLAlchemy, Tableau Public
