# Layer 2 Reference: Forensic Accounting, Distress Cutoffs & Open-Data Provenance

Implemented in [scripts/forensic_engine.py](../scripts/forensic_engine.py) and Pass-2 enrichment in [scripts/data_fetcher.py](../scripts/data_fetcher.py).

## 1. Hard Binary Kill-Switches (`FAIL_HARD`)
Any single trigger rejects a ticker from long-only screening:
1. **Hard Eligibility Filters (Optional, Fail-Closed when set):** `excluded_ticker`, `excluded_sector`, `below_min_market_cap`, `below_min_liquidity` (60d median ADV USD), `missing_beta` or `beta > max_beta`, archetype-adjusted `ND/EBITDA` breach, `ICR < min_icr` on debt-carrying non-exempt issuers *(debt-free firms receive explicit `debt_free_pass`)*.
2. **Biotech Cash-Runway Cliff:** `biotech_clinical` with `cash_runway_quarters < 6.0`.
3. **12-Month Debt Liquidity Wall:** Non-exempt firm where `Current Debt > 1.5× Cash & STI` **AND** `ICR < 1.5x`.
4. **Confirmed Severe Distress:** `Bharath-Shumway Naive Merton DD < 1.0` **AND** `CHS 12M Failure Hazard > 2.5%`.

## 2. Triangulated Forensic Red Flags (`FAIL_TRIANGULATED` vs. `WARN`)
Single forensic metrics produce false positives during M&A years or business-model transitions. Default policy (`--forensic-strictness balanced`): **`≥ 3` flags = `FAIL_TRIANGULATED`**, **`1–2` flags = `WARN`** (`strict` fails at `≥ 2`; `lenient` at `≥ 4`):

| Signal | Red-Flag Cutoff | Archetype Exemptions |
| :--- | :--- | :--- |
| **Beneish M-Score** (8-var / 5-var) | `M > -1.78` | Balance-Sheet Financials, mREITs, Equity REITs, SaaS/Platforms/E-Commerce/Streaming, Fintech/Exchanges, Managed Care, Clinical Biotech |
| **Dechow F-Score** (Model 1 AAER Logit) | `F > 1.85` | Balance-Sheet Financials, mREITs, Equity REITs, Clinical Biotech |
| **Montier C-Score** (6 flags, 2% deadband) | `C ≥ 5` | Balance-Sheet Financials, mREITs, Equity REITs, SaaS/Platforms/E-Commerce/Streaming, Fintech/Exchanges, IT Services, Managed Care, Clinical Biotech |
| **Hirshleifer NOA Bloat** (`NOA / Lagged TA`) | `> 0.85` | Balance-Sheet Financials, mREITs, Equity REITs, Clinical Biotech |
| **Sloan Cash-Flow Accruals** (`(NI−CFO)/AvgTA`) | `> 0.10` | Balance-Sheet Financials, mREITs, Equity REITs, Clinical Biotech |
| **3Y Operating Cash Conversion** (`CFO / NI`) | `< 0.70x` | Balance-Sheet Financials, mREITs, Equity REITs, Regulated Utilities, Clinical Biotech |
| **Phantom FCF / SBC Trap** | `SBC/Rev > 15%` AND `FCF − SBC < 0` | None *(critical Tech/SaaS/Platform gate)* |
| **Annual Share Dilution** | `Diluted Share Growth > 5%/yr` | Clinical Biotech |
| **Serial Acquirer Roll-Up** | `Asset Growth > 30%` AND `GW+Intang / Equity > 1.0x` | None |
| **Altman Z / Z''** | `Z < 1.81` (mfg) / `Z'' < 1.10` (non-mfg) | Balance-Sheet Financials, REITs, Utilities, Midstream, SaaS/Platforms/E-Commerce, Managed Care/Providers, Grocery Clubs, Negative-WC & Buyback Franchisors |
| **Ohlson O-Score** (FRED `GNPDEF` 1968=100) | `P > 50%` | Balance-Sheet Financials, REITs, Regulated Utilities, Negative-Book Buyback Franchisors |
| **Bharath-Shumway Naive Merton DD** | `DD < 1.5` | Banks, Consumer Finance, Insurance, Capital Markets/Asset Managers, Mortgage REITs |
| **CHS 12M Hybrid Failure Hazard** | `P > 1.5%` | Balance-Sheet Financials, Mortgage REITs, Clinical Biotech |
| **Pass-2 EDGAR `Lazy Prices` 10-K Diff** | Item 1A Cosine Similarity `< 0.75` | Non-US issuers (`edgar_applicable: false`) |
| **Pass-2 EDGAR Audit / Filing Alerts** | `8-K Item 4.01` auditor change or `NT 10-K/10-Q` late filing | Non-US issuers |

## 3. Non-Blocking Data-Quality Warnings (Always Surfaced in `forensic_report.md`)
- `YAHOO_FCF_MISMATCH`: Yahoo summary `freeCashflow` diverges `> 20%` from statement `CFO − CapEx` (engine automatically uses statement FCF).
- `EDGAR_FCF_DIVERGENCE`: Audited SEC 10-K FCF diverges `> 25%` from Yahoo statement FCF.
- `FX_ALIGNED`: Reporting currency differs from trading currency (e.g., `2020.HK` `CNY` vs `HKD`, `0005.HK` `USD` vs `HKD`) — automatically converted to USD.
- `ANNUAL_FY_BASIS`: Quarterly cashflow rows unavailable (`< 4Q`, standard for HKEX semi-annual reporters) — evaluated on latest annual FY.
- `PEAK_CYCLE_MARGIN` / `INVENTORY_BLOAT` / `INORGANIC_GROWTH_CHECK`: Cyclical or M&A distortion flags requiring analyst normalization in deep-dive models.
