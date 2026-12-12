# SimpleEquityScreener

A modular, deterministic **4-layer, 20-archetype, multi-playbook institutional stock screener** and **AI agent skill** built entirely on **100% free open public data** (`yfinance`, `SEC EDGAR`, `FDIC BankFind API`, and `FRED`).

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
│ LAYER 4 (Backbone): 20 Detailed Sub-Sector Archetypes                │
│ • Splits Financials into 5 archetypes (Banks ≠ Visa/Exchanges!)      │
│ • Splits Materials (Specialty vs Mining) & Biotech (Clinical vs Comm)│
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

Run a built-in preset across the included 24-stock global cross-archetype sample universe:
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

---

## Using `equity-screener` as an AI Agent Skill

This repository packages the screener as a portable Agent Skill at [`.agents/skills/equity-screener/`](.agents/skills/equity-screener/SKILL.md) with progressive-disclosure reference docs (`references/playbooks.md`, `references/sector-adapters.md`, `references/forensic-gates.md`).

### Installation for Agents (Antigravity / Skill-Compatible Coding Agents)
- **Project-level:** Keep or copy `.agents/skills/equity-screener/` into your workspace's `.agents/skills/` folder.
- **Global (machine-wide):** Copy `.agents/skills/equity-screener/` into your global skills directory (e.g., `~/.gemini/config/skills/equity-screener/`).

### Example Prompts in Chat
- *"Use `equity-screener` on `examples/sample_universe.json` with the `secular_compounder_growth` preset and cap at 1 stock per archetype."*
- *"Screen `AAPL,MSFT,NVDA,KLAC,V,MA,JPM,PGR,LLY,COST,XOM,LIN` using `deep_value` as a filter, then rank jointly on `deep_value`, `compounder`, and `timing_catalyst` with `rrf`."*
- *"Run `forensic_short_hunt` on this ticker list and highlight any Beneish, Montier, SBC dilution, or 10-K Lazy Prices red flags."*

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

## Detailed 20-Archetype Sector Router (Layer 4)

Generic ratios (`EV/EBITDA`, `Net Debt/EBITDA`, `Altman Z-Score`, `Beneish M-Score`, trailing `P/E`) break across specialized industries. Layer 4 routes every stock into one of **20 detailed archetypes** governing both its forensic exemptions and its scoring formulas:

| Parent GICS Sector | Detailed `archetype_id` Buckets | Key Sector-Specific Adjustments |
| :--- | :--- | :--- |
| **Financials (5)** | `banks_depository`, `consumer_finance`, `insurance`, `capital_markets_brokers`, **`fintech_exchanges_info`** | Banks/Insurers use `P/TBV vs ROTCE` / `P/B vs ROE` OLS + FDIC `CET1/NIM/NPLs` & exempt industrial leverage; **Payments/Exchanges/Ratings (`V`, `MA`, `CME`, `SPGI`, `0388.HK`) are NOT leverage-exempt** and score as asset-light compounders. |
| **Technology (3)** | `saas_cloud_software`, `semis_wfe`, `tech_hardware_it` | SaaS enforces `SBC/Rev` + `True FCF ex-SBC` & `Rule of X`; Semis/WFE use **Mid-Cycle `EBIT/EV`**, `3Y CAGR`, `DSI` inventory inflection & peak-margin alerts; Hardware flags inorganic M&A asset spikes. |
| **Comm. Services (2)** | `digital_platforms_media`, `telecom_cable` | Platforms score on `True FCF ex-SBC`, `GP/A`, `Rule of X`; Telecom allows `ND/EBITDA <= 4.5x` and checks FCF dividend coverage. |
| **Health Care (2)** | `biotech_clinical`, `pharma_medtech_hc` | Pre-profit / heavy-R&D clinical biotech switches to **Cash Runway >= 6Q** hard kill & `Net Cash / MCap`; profitable biotech/pharma/medtech run full corporate ROIC & forensic checks. |
| **Materials (2)** | `materials_specialty`, `materials_mining_cyclical` | Industrial gases/coatings (`LIN`, `SHW`) score as compounders; miners (`FCX`, `NEM`) use mid-cycle `EV/EBITDA`, `P/TBV`, and cost-curve gross margin. |
| **Real Estate (1)** | `reits` | `FFO/AFFO` proxy, Implied Cap Rate, `ND/EBITDA <= 6.5x`, exempt from GAAP `P/E` & `Altman Z`. |
| **Energy (1)** | `energy_oil_gas` | Mid-cycle `EV/CFO` (DACF proxy) & `EV/EBITDA`, 3-pillar Shareholder Yield, CapEx discipline. |
| **Industrials (1)** | `industrials_aero_transport` | Full forensic suite (`Beneish M`, `Dechow F`, `Montier C`, `Altman Z`, `NOA`, `CHS`) + `ROIC/ROIIC`. |
| **Consumer (2)** | `consumer_disc_retail_auto`, `consumer_staples` | Inventory/DIO bloat alerts vs sales; negative-WC / buyback-negative-equity exemptions for franchisors & club retailers. |
| **Utilities (1)** | `utilities_power` | Exempt from `FCF > 0` during grid CapEx cycles; allows `ND/EBITDA <= 6.5x`, scores `Fwd P/E vs ROE` & low-vol stability. |

---

## Generated Output Artifacts

Every run writes 4 clean files into `--output-dir` (default `./screener_output/`):

1. **`screening_funnel.md`** — Layer 1 → Layer 2 → Layer 3 attrition counts, hard-kill breakdown, approved finalist table, and diversity skips.
2. **`playbook_matrix.md`** — Top 25 contenders side-by-side showing every active playbook's pass/fail badge (`✓`/`✗`), CDF score, intra-universe rank, top-25% consensus count, and Pass-2 EDGAR/FDIC signals (`rDCF`, `Piotroski F`, `Mohanram G`, `Rev30d`, `Form4`, `CET1`, `10KSim`).
3. **`forensic_report.md`** — Full Layer 2 scorecard (`Beneish M`, `Dechow F`, `Montier C`, `NOA/TA`, `Merton DD`, `CHS 12M`, `SBC/Rev`, `10-K Sim`), hard kills, triangulated exclusions, and non-blocking data-quality warnings (`YAHOO_FCF_MISMATCH`, `FX_ALIGNED`, `PEAK_CYCLE_MARGIN`, `INVENTORY_BLOAT`, `INORGANIC_GROWTH_CHECK`).
4. **`screening_results.json`** — Complete machine-readable payload for downstream pipelines.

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

Everything works out of the box at **\$0 cost**. Where free public feeds lack proprietary non-GAAP or footnote tables, the engine computes transparent proxies and tags them in JSON/Markdown outputs:

- **REITs:** Statement-derived `FFO Proxy (NI + D&A)` & `AFFO Proxy (FFO − CapEx)` instead of proprietary Nareit AFFO / Same-Store NOI / Private NAV.
- **SaaS:** Total Revenue Growth + `True FCF ex-SBC` for Rule of 40 / Rule of X (non-GAAP `ARR` & `NRR %` must be checked in filings).
- **Non-US Semi-Annual Reporters (e.g., HKEX):** Automatic `FY_annual` statement fallback + live `CNY`/`USD`/`HKD` FX conversion; non-US banks use `P/TBV vs ROTCE`, `ROE`, and `Efficiency Ratio` (FDIC Call Reports cover US banks).
- **Mohanram G-Score:** Auto-normalized from 7 GAAP signals to `0–8` when `AdvertisingExpense` is unreported.
- **Short Squeeze Overlay:** Uses delayed US `shortPercentOfFloat` & `Days to Cover` (live `CTB` and `Utilization %` require a securities-lending feed).

To upgrade later without changing any forensic, sector, or playbook logic, subclass `DataProvider` in [`.agents/skills/equity-screener/scripts/data_fetcher.py`](.agents/skills/equity-screener/scripts/data_fetcher.py) (compatible with retail-accessible APIs such as EODHD, Financial Modeling Prep, Sharadar/Nasdaq Data Link, Fiscal.ai, or ORTEX).

---

## Running Tests & Research Reference

Run the deterministic offline unit test suite (`13` tests covering all 20 archetypes, forensic cutoffs, Reverse-DCF bisection, Piotroski/Mohanram scoring, and all 4 fusion modes):
```bash
uv run python -m unittest discover -s ".agents/skills/equity-screener/scripts/tests" -v
```

For the complete 78-source academic and Wall Street methodology reference behind every equation in this repository, see [`docs/research/institutional-stock-screening-methods.md`](docs/research/institutional-stock-screening-methods.md).

---

## Disclaimer & License

This software is provided for **educational and quantitative investment research purposes only** and does not constitute financial advice or a recommendation to buy or sell any security. Always verify screened finalists against primary regulatory filings (`10-K`/`10-Q`/`20-F`/local exchange reports) before making investment decisions.

Licensed under the [MIT License](LICENSE).
