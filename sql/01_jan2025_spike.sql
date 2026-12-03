-- Hypothesis test: did the January 2025 complaint spike follow CFPB enforcement actions?
USE cfpb;

-- Query 1: daily complaints for four companies, Dec 15 2024 to Feb 15 2025
SELECT
    date_received,
    SUM(company = 'Block, Inc.')                       AS block,
    SUM(company = 'Early Warning Services, LLC')       AS zelle_ews,
    SUM(company = 'CAPITAL ONE FINANCIAL CORPORATION') AS capital_one,
    SUM(company = 'NAVY FEDERAL CREDIT UNION')         AS navy_federal
FROM complaints
WHERE date_received BETWEEN '2024-12-15' AND '2025-02-15'
GROUP BY date_received
ORDER BY date_received;

-- Query 2: channel and issue mix, spike week vs December 2024 baseline
SELECT
    CASE WHEN date_received BETWEEN '2025-01-14' AND '2025-01-20'
         THEN 'spike week' ELSE 'Dec 2024 baseline' END AS period,
    company,
    submitted_via,
    issue,
    COUNT(*) AS complaints
FROM complaints
WHERE company IN ('Block, Inc.', 'Early Warning Services, LLC', 'NAVY FEDERAL CREDIT UNION')
  AND (date_received BETWEEN '2025-01-14' AND '2025-01-20'
       OR date_received BETWEEN '2024-12-01' AND '2024-12-31')
GROUP BY period, company, submitted_via, issue
ORDER BY company, period, complaints DESC;
