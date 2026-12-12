# SimpleEquityScreener

A modular, deterministic **4-layer, 51-archetype, multi-playbook institutional stock screener** and **AI agent skill** built entirely on **100% free open public data** (`yfinance`, `SEC EDGAR`, `FDIC BankFind API`, and `FRED`).

Instead of ranking every stock with a single generic formula, `SimpleEquityScreener` implements Wall Street's multi-stage funnel: routing each ticker to its proper sub-sector economics first, applying archetype-aware forensic accounting and distress kill-switches, and combining multiple institutional screening playbooks to **filter and rank jointly**.

---

## Architecture Overview

```text
Universe (--tickers / --universe)
        │
        ▼
┌──────────────────────────────────────────────────────────────────────┐
│ LAYER 1: Data Hygiene, Multi-Currency FX & Statement-Derived FCF     │
│ • Live FX normalization (USD / HKD / CNY), HKEX annual FY fallback   │
│ • Statement FCF (CFO − CapEx) & True FCF ex-SBC (flags Yahoo drift)  │
│ • Optional fail-closed hard filters (MCap, ADV, Beta, Leverage, ICR) │
└─────────────────────────────────┬────────────────────────────────────┘
                                  ▼
┌──────────────────────────────────────────────────────────────────────┐
│ LAYER 4 (Backbone): 51 Exhaustive Sub-Sector Archetypes              │
│ • Covers all 11 GICS sectors, 25 industry groups & ~145 industries   │
│ • 11 data-driven sector families (Banks ≠ Visa ≠ mREITs ≠ Equity REIT│
│   ≠ Midstream ≠ Managed Care ≠ Clinical Biotech ≠ Regulated Utils)   │
│ • Hierarchical peer neutralization: Archetype → GICS → Universe      │
└──────────────────┬───────────────────────────────┬───────────────────┘
                   ▼                               ▼
┌────────────────────────────────────┐  ┌──────────────────────────────┐
│ LAYER 2: Forensic & Distress Gate  │  │ LAYER 3: 7 Playbooks +       │
│ • Hard Kills: Liquidity Wall,      │  │   Multi-Playbook Fusion      │
│   Biotech Runway <6Q, Severe DD/CHS│─►│ • Filter Playbooks (ALL /    │
│ • Triangulated Flags (≥3 fail):    │  │   M-of-N Quorum)             │
│   Beneish M, Dechow F, Montier C,  │  │ • 4 Joint Fusion Modes:      │
│   Sloan/NOA, Altman, Ohlson, DD,   │  │   gated_ensemble | rrf |     │
│   CHS 12M, SBC Trap, Lazy Prices   │  │   integrated_cdf | weighted_z│
└────────────────────────────────────┘  └──────────────┬───────────────┘
                                                       ▼
┌──────────────────────────────────────────────────────────────────────┐
│ PASS 2 (Top-K Contenders): Primary SEC EDGAR + FDIC BankFind Sync    │
│ • 10–16Y XBRL FCF/SBC/Mid-Cycle EBIT, Form 4 Cluster Buys, SC 13D,   │
│   Form 10 Spin-Offs, 8-K Item 4.01, 10-K Item 1A "Lazy Prices" Diff  │
│ • US Bank Call Report CET1, NIM, Efficiency Ratio, NPL % (FDIC)      │
│ • Re-runs Layers 2–4 & applies diversity caps → 4 Clean Reports      │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Quick Start (CLI Tool)

### 1. Install Dependencies (Python >= 3.10)

Using [`uv`](https://docs.astral.sh/uv/) *(recommended)*:
```bash
git clone https://github.com/ShengXunSun/SimpleEquityScreener.git
cd SimpleEquityScreener
uv sync
```

Or with standard `pip`:
```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install requests yfinance pandas numpy pyyaml beautifulsoup4 lxml
```

*(Optional — recommended for SEC EDGAR requests)* Set your own SEC-compliant User-Agent header:
```bash
# Linux/macOS
export SEC_EDGAR_USER_AGENT="MyResearchApp/1.0 (contact@example.com)"
# Windows PowerShell
$env:SEC_EDGAR_USER_AGENT = "MyResearchApp/1.0 (contact@example.com)"
```

### 2. Run Your First Screen

Run a built-in preset across the included 40-stock global cross-archetype sample universe:
```bash
uv run python .agents/skills/equity-screener/scripts/run_screen.py \
  --universe examples/sample_universe.json \
  --preset all_weather_quantamental \
  --top-n 10 --max-per-archetype 1 --edgar-top-k 12
```

Run with explicit Layer 1 hard filters (or `--config examples/sample_config.yaml`):
```bash
uv run python .agents/skills/equity-screener/scripts/run_screen.py \
  --universe examples/sample_universe.json \
  --preset secular_compounder_growth \
  --min-market-cap-m 5000 --min-adv-m 25 --max-nd-ebitda 3.5 --max-beta 1.75 --require-positive-fcf \
  --top-n 8 --max-per-archetype 2 --edgar-top-k 15 \
  --output-dir screener_output
```

Run a **custom multi-playbook filter + joint ranking** (filter on `compounder` OR `garp_growth`, jointly rank across 4 playbooks using Reciprocal Rank Fusion):
```bash
uv run python .agents/skills/equity-screener/scripts/run_screen.py \
  --tickers "AAPL,MSFT,V,JPM,KLAC,LLY,COST,XOM,LIN,CAT,PLD,NEE,2020.HK,0700.HK" \
  --filter-playbooks compounder,garp_growth --min-filter-passes 1 \
  --rank-playbooks compounder:0.35,deep_value:0.25,garp_growth:0.25,timing_catalyst:0.15 \
  --fusion-mode rrf --top-n 8 --max-per-archetype 1 --edgar-top-k 8
```

Run a standalone **Short / Avoid Red-Flag Audit** on a watchlist:
```bash
uv run python .agents/skills/equity-screener/scripts/run_screen.py \
  --universe examples/sample_universe.json \
  --preset forensic_short_hunt --top-n 10
```

Audit a **single target ticker across all 7 playbooks** inside a peer universe (e.g., HKEX stocks benchmarked against Hang Seng `^HSI`):
```bash
uv run python .agents/skills/equity-screener/scripts/run_screen.py \
  --universe examples/sample_universe.json --benchmark "^HSI" \
  --rank-playbooks "compounder:0.20,deep_value:0.16,garp_growth:0.20,multifactor_rich_cheap:0.16,timing_catalyst:0.16,defensive_income:0.12" \
  --fusion-mode integrated_cdf --top-n 40 --max-per-archetype 40 --edgar-top-k 0
```

---

## Using `equity-screener` as an AI Agent Skill

This repository packages the screener as a portable Agent Skill at [`.agents/skills/equity-screener/`](.agents/skills/equity-screener/SKILL.md) with progressive-disclosure reference docs (`references/playbooks.md`, `references/sector-adapters.md`, `references/forensic-gates.md`).

### Installation for Agents (Antigravity / Skill-Compatible Coding Agents)
- **Project-level:** Keep or copy `.agents/skills/equity-screener/` into your workspace's `.agents/skills/` folder.
- **Global (machine-wide):** Copy `.agents/skills/equity-screener/` into your global skills directory (e.g., `~/.gemini/config/skills/equity-screener/`).

### Example Prompts in Chat
- *"Use `/equity-screener` on `examples/sample_universe.json` with the `secular_compounder_growth` preset and cap at 1 stock per archetype."*
- *"Screen HKEX large-caps against `^HSI` for cheap bargains that aren't value traps (`deep_value_catalyst`) plus fast-growing GARP compounders (`garp_growth`), and explain every forensic warning in plain English."*
- *"Test whether `1810.HK` (or `NVDA`) triggers any `WARN` flags or fails any of the 7 playbooks, and explain what each triggered score implies."*
- *"Run `forensic_short_hunt` on this watchlist and unpack any Beneish, Dechow, Montier, SBC dilution, or 10-K Lazy Prices red flags."*

---

## How to Choose Playbooks & Fusion Modes

### 1. Start with a Preset Matching Your Goal & Market Regime

| Your Goal / Market Regime | Preset (`--preset`) | Filter Playbooks (Quorum) | Joint Ranking Blend | Fusion Mode |
| :--- | :--- | :--- | :--- | :--- |
| **Long-term 3–5Y quality compounders without bubble prices** | `secular_compounder_growth` | `compounder, garp_growth` (`1 of 2`) | `40% compounder, 35% garp_growth, 15% multifactor, 10% timing` | `gated_ensemble` |
| **Post-selloff deep value bargains (avoiding value traps)** | `deep_value_catalyst` | `deep_value` (`1 of 1`) | `45% deep_value, 25% compounder, 30% timing` | `gated_ensemble` |
| **Unsure / mixed market — all-around consensus winners** *(default)* | `all_weather_quantamental` | *(none)* | `30% compounder, 25% deep_value, 25% multifactor, 20% timing` | `rrf` |
| **Frothy / late-cycle defense + safe sustainable income** | `defensive_quality_income` | `defensive_income` (`1 of 1`) | `45% defensive_income, 40% compounder, 15% deep_value` | `integrated_cdf` |
| **Bull uptrend — growth leaders with upgrades & breakouts** | `breakout_growth_leaders` | `garp_growth, timing_catalyst` (`2 of 2`) | `45% garp_growth, 35% timing, 20% compounder` | `gated_ensemble` |
| **Audit watchlist for blowups / build short ideas** | `forensic_short_hunt` | *(keeps forensic failures)* | `100% short_avoid` | `weighted_z` |

### 2. Custom Pairing: The 3-Axis Rule
To build custom multi-playbook combos without stacking redundant signals, pick **1 playbook per axis**:
1. **Business Engine:** `compounder` *(ROIC, 3Y ROIIC, Gross Margin stability, FCF/NI, GP/A, Reverse-DCF Expectations Gap)* **or** `garp_growth` *(3Y+Fwd growth, Mohanram G-Score, EVEG, Total Return Hurdle, SaaS Rule of X)*
2. **Valuation / Mispricing:** `deep_value` *(Acquirer's Multiple / Mid-Cycle EBIT/EV, VC2, Piotroski F-Score, 3-Pillar Shareholder Yield)* **or** `multifactor_rich_cheap` *(Value + Quality + Residual Momentum + Frog-in-the-Pan ID + Damodaran Cross-Sectional OLS Residual)*
3. **Timing / Risk Profile:** `timing_catalyst` *(Minervini Stage 2, 52W High, 30d/90d FY1/FY2 Estimate Revisions, 4Q EPS Surprise, Form 4 Cluster Buys, SC 13D, Form 10 Spin-Offs)* **or** `defensive_income` *(Dividend Streak + Top-25% Sucker-Yield Exclusion + FCF Coverage + Vasicek BAB Beta / Low-Vol)*

### 3. Choosing a Fusion Mode (`--fusion-mode`)
- **`gated_ensemble`** *(recommended default)* — Applies `--filter-playbooks` (`ALL` or `--min-filter-passes M`), then multiplies Normal-CDF scores ($\prod S_k^{w_k}$). Penalizes one-trick extremes and rewards cross-playbook balance.
- **`integrated_cdf`** — Same multiplicative balance math without hard cliffs (great for small 10–30 ticker watchlists).
- **`rrf` (Reciprocal Rank Fusion)** — Blends ranks ($\sum w_k / (20 + r_k)$); completely immune to outlier score distributions when mixing diverse styles.
- **`weighted_z`** — Linear weighted Z-scores + top-25% conviction bonus; lets an extraordinary score on one playbook offset mediocrity on another.

---

## Exhaustive 51-Archetype Sector Router (Layer 4)

Generic ratios (`EV/EBITDA`, `Net Debt/EBITDA`, `Altman Z-Score`, `Beneish M-Score`, trailing `P/E`) break across specialized industries. Layer 4 maps every global stock across **all 11 GICS sectors, 25 GICS industry groups, and ~145 Yahoo Finance industries** into **51 mutually exclusive, collectively exhaustive `archetype_id` buckets** powered by 11 data-driven `sector_family` adapters (full per-archetype spec in [`references/sector-adapters.md`](.agents/skills/equity-screener/references/sector-adapters.md)):

| Parent GICS Sector | Detailed `archetype_id` Buckets (51 Total) | Key Sector-Specific Adjustments |
| :--- | :--- | :--- |
| **Financials (7)** | `banks_depository`, `consumer_finance`, `insurance_pc_re`, `insurance_life_health`, `capital_markets_ib_brokers`, `asset_wealth_managers`, **`fintech_exchanges_info`** | Banks/Lenders use `P/TBV vs ROTCE` OLS + FDIC `CET1/NIM/NPLs`; P&C vs Life Insurance split on `P/B vs ROE` & BVPS growth; Investment Banks/Brokers split from Asset/Wealth Managers; **Payments/Exchanges/Ratings/Insurance Brokers (`V`, `MA`, `CME`, `SPGI`, `0388.HK`, `MMC`) are NOT leverage-exempt** and score as asset-light compounders. |
| **Real Estate (5)** | `reits_infra_digital`, `reits_residential_healthcare`, `reits_retail_office_specialty`, **`reits_mortgage`**, **`real_estate_services_dev`** | Equity REITs split into Digital/Logistics (`≤6.5x`), Residential/Healthcare (`≤6.5x`), and Retail/Office/Specialty (`≤7.0x`) on `FFO/AFFO` proxy & Implied Cap Rate; **mREITs (`NLY`, `AGNC`) route as levered spread lenders** (`P/TBV vs ROTCE`, bank exemptions); Brokerage/Developers (`CBRE`, `1109.HK`) run full corporate forensics (`≤4.5x`). |
| **Information Technology (6)** | `saas_cloud_software`, `semis_design_fabless`, `semis_equipment_wfe`, `tech_hardware_components`, `it_services_consulting`, `cleantech_solar_energy_tech` | SaaS enforces `SBC/Rev` + `True FCF ex-SBC` & `Rule of X`; Fabless/Foundry/Memory Semis, WFE Equipment, and Solar/CleanTech use **Mid-Cycle `EBIT/EV`**, `DSI` inventory inflection (`>10%` glut alert) & peak-margin guards; IT Services exempts inventory-driven `Montier C`; Hardware flags M&A asset spikes. |
| **Comm. Services (3)** | `digital_platforms_ads`, `streaming_gaming_media`, `telecom_cable` | Ad/Social Platforms & Streaming/Gaming enforce `True FCF ex-SBC`, `GP/A`, and `Rule of X` with negative-WC exemptions; Telecom/Cable raises `ND/EBITDA` ceiling to **`4.5x`** (`ICR ≥ 2.5x`) and checks FCF dividend coverage. |
| **Health Care (5)** | `biotech_clinical`, `pharma_large_commercial`, `medtech_life_science_tools`, **`managed_care_health_insurers`**, `healthcare_providers_dist` | Pre-profit / `R&D/Sales > 35%` clinical biotech switches to **Cash Runway ≥ 6Q** hard kill & `Net Cash/MCap`; Commercial Pharma & MedTech/Tools run full ROIC + goodwill checks; **Managed Care (`UNH`, `ELV`, `CVS`) gets a dedicated high-turnover/thin-margin ROE & FCF compounder branch** (preventing false rejections on 3–6% op margins); Hospitals/Distributors allow `ND/EBITDA ≤ 4.5x`. |
| **Energy (4)** | `energy_integrated_ep`, **`energy_midstream_pipelines`**, `energy_refining_downstream`, `energy_services_equipment` | Integrated/E&P uses Mid-Cycle `EV/CFO` (DACF proxy) & `≤3.5x`; **Fee-based Midstream/LNG (`EPD`, `WMB`, `LNG`) scores on `EV/EBITDA` & FCF yield with `ND/EBITDA ≤ 5.0x`**; Refining & Oilfield Services use mid-cycle valuation + peak-cycle guards. |
| **Materials (4)** | `materials_specialty_gases`, `materials_metals_mining`, `materials_precious_metals`, `materials_aggregates_packaging` | Industrial Gases/Coatings (`LIN`, `SHW`) score as quality compounders; Base Metals/Steel/Miners, Gold/Silver/Royalties (`NEM`, `WPM`), and Aggregates/Packaging/Ag Inputs (`VMC`, `PKG`, `NTR`) use mid-cycle `EV/EBITDA`/`EV/CFO` & peer-relative cost-curve gross margins. |
| **Industrials (6)** | `industrials_aero_defense`, `industrials_machinery_electrical`, `industrials_rail_truck_logistics`, `industrials_airlines_shipping`, `industrials_b2b_services_dist`, `industrials_engineering_const` | Splits long-cycle Aero/Defense, Heavy Machinery/Grid, Railroads/Freight (`≤4.0x`), cyclical Airlines/Shipping (`Mid-Cycle EBIT/EV`, `≤4.5x`), route-density B2B Services (`ADP`, `CTAS`, `WM`), and EPC Contracting (`PWR`, strict receivables/accrual checks). |
| **Consumer Disc. (6)** | `ecommerce_travel_mobility`, `retail_specialty_offprice`, `apparel_luxury_brands`, `restaurants_hospitality_leisure`, `autos_ev_components`, `homebuilders_durables` | Marketplaces/OTAs (`AMZN`, `MELI`, `BKNG`, `UBER`, `9988.HK`) score on `True FCF ex-SBC` & `Rule of X`; Specialty Retail, Apparel/Luxury (`NKE`, `2020.HK`), and Franchisors/Hotels/Cruises (`MCD`, `MAR`, `RCL`) apply `DIO` inventory alerts & buyback negative-equity exemptions; Autos/EV & Homebuilders use mid-cycle valuation + inventory checks. |
| **Consumer Staples (3)** | `staples_branded_cpg`, **`staples_grocery_club_retail`**, `staples_agribusiness_dist` | Branded CPG (`PG`, `KO`, `9633.HK`) scores on GM stability, `FCF/NI ≥ 90%`, and dividend growth; Warehouse Clubs/Grocers (`COST`, `WMT`) and Food Distributors/Ag (`SYY`, `ADM`) use `thin_margin_high_turnover` & negative-WC adapters. |
| **Utilities (2)** | `utilities_regulated`, **`utilities_ipp_nuclear_renewables`** | Regulated Utilities (`NEE`, `SO`, `DUK`) exempt `FCF > 0` & allow `ND/EBITDA ≤ 6.5x` (`ICR ≥ 2.0x`); **Merchant IPPs / Nuclear / Renewables (`CEG`, `VST`, `NRG`) retain `FCF > 0`, tighten leverage to `≤ 5.0x` (`ICR ≥ 2.5x`), and score on `EV/EBITDA` & FCF yield**. |

*Small watchlist? No problem:* Hierarchical peer neutralization falls back cleanly (`archetype` if `≥ 8` peers → `gics_sector` if `≥ 5` peers → `universe`), while Layer 2 forensic exemptions and Layer 3 formulas remain 100% archetype-specific at any universe size.

---

## Plain-English Forensic & Audit Interpretation (Layer 2)

Every run automatically translates triggered hard kills, triangulated forensic flags, and data/cyclical warnings into plain English inside **`forensic_report.md`** (`Detailed Forensic & Audit Notes`) and **`screening_results.json`** (`forensic_audit_explanations`), linking each observed score to its baseline, real-world risk, benign false positives, and primary-filing verification step (full specification in [`references/forensic-gates.md`](.agents/skills/equity-screener/references/forensic-gates.md)):

| Signal / Warning | Normal Baseline | Alert Cutoff | What Exceeding It Implies |
| :--- | :--- | :--- | :--- |
| **Beneish M-Score** | Clean mean `≈ -2.22` | `> -1.78` | Potential earnings manipulation via receivables spikes, margin compression, soft-asset bloat, or high accruals. |
| **Dechow F-Score** | Average firm `= 1.00` | `> 1.85` (`> 2.45` high) | Relative odds (`X×` average firm) of an SEC-style material misstatement (e.g., `2.12` ≈ `2.12×` average risk). |
| **Montier C-Score** | `0–2 / 6` | `≥ 5 / 6` | Multiple simultaneous "cooking the books" signals (NI > CFO, rising DSO/DIO, rising other current assets, slower depreciation). |
| **Hirshleifer NOA/TA** | `< 0.65` | `> 0.85` | Cumulative non-cash accounting profits piled onto the balance sheet (check for capital-intensive or HKFRS JV structures). |
| **Altman Z / Z''** | Safe `> 2.99` (mfg) / `> 2.60` | `< 1.81` / `< 1.10` | Balance-sheet solvency distress zone across working capital, retained earnings, EBIT/Assets, and equity cushion. |
| **Merton DD / CHS 12M** | Healthy `> 4.0σ` / `< 0.1%` | `< 1.5σ` / `> 1.5%` | Market-volatility & hybrid failure models flag elevated 12-month default risk (`< 1.0σ` & `> 2.5%` triggers hard kill). |
| **10-K Lazy Prices Sim** | Unchanged `= 1.00` | `< 0.75` | Management rewrote `> 25%` of SEC 10-K Item 1A Risk Factors YoY—often preceding operational or legal shocks. |
| **`PEAK_CYCLE_MARGIN`** | Within `1.35×` median | `OpM > 1.35×` median | Trailing multiples look artificially cheap near cyclical peak margins; value on normalized mid-cycle earnings. |
| **`INVENTORY_BLOAT`** | Inv ≤ Rev growth | `ΔInv − ΔRev > 5%` (`10%` Semis) | Inventory outpacing sales—verify firm-order backlog vs. slowing end-demand or markdown risk. |

*Triangulation policy (`--forensic-strictness balanced`):* **`≥ 3`** independent flags = `FAIL_TRIANGULATED`; **`1–2`** flags = `WARN` (surfaced with full plain-English context rather than silently dropped).

---

## Generated Output Artifacts

Every run writes 4 clean files into `--output-dir` (default `./screener_output/`):

1. **`screening_funnel.md`** — Layer 1 → Layer 2 → Layer 3 attrition counts, hard-kill breakdown, approved finalist table, and diversity skips.
2. **`playbook_matrix.md`** — Top 25 contenders side-by-side showing every active playbook's pass/fail badge (`✓`/`✗`), CDF score, intra-universe rank, top-25% consensus count, and Pass-2 EDGAR/FDIC signals (`rDCF`, `Piotroski F`, `Mohanram G`, `Rev30d`, `Form4`, `CET1`, `10KSim`).
3. **`forensic_report.md`** — Full Layer 2 scorecard (`Beneish M`, `Dechow F`, `Montier C`, `NOA/TA`, `Merton DD`, `CHS 12M`, `SBC/Rev`, `10-K Sim`), hard kills, triangulated exclusions, and a **`Detailed Forensic & Audit Notes` plain-English explanation section** translating every triggered score, warning, and rejection into what it implies relative to baselines/cutoffs and what to verify in filings.
4. **`screening_results.json`** — Complete machine-readable payload (including `playbook_diagnostics` and `forensic_audit_explanations`) for downstream pipelines.

---

## CLI Reference

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--universe <path>` | `None` | JSON list (`["AAPL", ...]`) or newline TXT ticker file |
| `--tickers <csv>` | `None` | Comma-separated inline tickers |
| `--config <path>` | `None` | Optional YAML/JSON config file (see `examples/sample_config.yaml`) |
| `--benchmark <sym>` | `SPY` | Benchmark for 5Y/1Y beta, Vasicek BAB beta, and Residual Momentum |
| `--preset <id>` | `all_weather_quantamental` | One of the 6 built-in presets |
| `--filter-playbooks <csv>` | *(from preset)* | Playbooks acting as gatekeepers |
| `--min-filter-passes <int>` | `ALL` | M-of-N quorum across `--filter-playbooks` |
| `--rank-playbooks <spec>` | *(from preset)* | Weighted ranking playbooks (e.g., `compounder:0.4,deep_value:0.3,timing_catalyst:0.3`) |
| `--fusion-mode <mode>` | *(from preset)* | `gated_ensemble` \| `integrated_cdf` \| `rrf` \| `weighted_z` |
| `--forensic-strictness` | `balanced` | `strict` (fail `≥2` flags) \| `balanced` (`≥3`) \| `lenient` (`≥4`) |
| `--min-market-cap-m`, `--min-adv-m`, `--max-beta`, `--max-nd-ebitda`, `--min-icr`, `--require-positive-fcf`, `--exclude-tickers`, `--exclude-sectors` | `None` | Optional Layer 1 fail-closed hard filters |
| `--top-n`, `--max-per-archetype`, `--max-per-gics-sector`, `--region-quota` | `10`, `2`, `None`, `None` | Final shortlist size & concentration guardrails |
| `--edgar-top-k <int>` | `25` | Run Pass-2 SEC EDGAR + FDIC enrichment on top K Pass-1 contenders (`0` to skip) |
| `--cache-dir`, `--no-cache`, `--output-dir` | `.cache/equity-screener`, `False`, `screener_output` | Cache and output locations |

---

## Open-Data Scope, Documented Proxies & Extending to Paid APIs

Everything works out of the box at **$0 cost**. Where free public feeds lack proprietary non-GAAP or footnote tables, the engine computes transparent proxies and tags them in JSON/Markdown outputs:

- **REITs:** Statement-derived `FFO Proxy (NI + D&A)` & `AFFO Proxy (FFO − CapEx)` instead of proprietary Nareit AFFO / Same-Store NOI / Private NAV.
- **SaaS:** Total Revenue Growth + `True FCF ex-SBC` for Rule of 40 / Rule of X (non-GAAP `ARR` & `NRR %` must be checked in filings).
- **Non-US Semi-Annual Reporters (e.g., HKEX):** Automatic `FY_annual` statement fallback + live `CNY`/`USD`/`HKD` FX conversion; non-US banks use `P/TBV vs ROTCE`, `ROE`, and `Efficiency Ratio` (FDIC Call Reports cover US banks).
- **Mohanram G-Score:** Auto-normalized from 7 GAAP signals to `0–8` when `AdvertisingExpense` is unreported.
- **Short Squeeze Overlay:** Uses delayed US `shortPercentOfFloat` & `Days to Cover` (live `CTB` and `Utilization %` require a securities-lending feed).

To upgrade later without changing any forensic, sector, or playbook logic, subclass `DataProvider` in [`.agents/skills/equity-screener/scripts/data_fetcher.py`](.agents/skills/equity-screener/scripts/data_fetcher.py) (compatible with retail-accessible APIs such as EODHD, Financial Modeling Prep, Sharadar/Nasdaq Data Link, Fiscal.ai, or ORTEX).

---

## Running Tests & Research Reference

Run the deterministic offline unit test suite (`16` tests covering exhaustive routing of all 51 archetypes, sector-specific overrides, forensic cutoffs, plain-English forensic explainers, Reverse-DCF bisection, Piotroski/Mohanram scoring, and all 4 fusion modes):
```bash
uv run python -m unittest discover -s ".agents/skills/equity-screener/scripts/tests" -v
```

For the complete 78-source academic and Wall Street methodology reference behind every equation in this repository, see [`docs/research/institutional-stock-screening-methods.md`](docs/research/institutional-stock-screening-methods.md).

---

## Disclaimer & License

This software is provided for **educational and quantitative investment research purposes only** and does not constitute financial advice or a recommendation to buy or sell any security. Always verify screened finalists against primary regulatory filings (`10-K`/`10-Q`/`20-F`/local exchange reports) before making investment decisions.

Licensed under the [MIT License](LICENSE).
