# Layer 3 Reference: Institutional Playbooks, Multi-Playbook Fusion Modes & Presets

All 7 playbooks run on 100% free open public data (`yfinance 1.8.0` + `SEC EDGAR` + `FDIC BankFind` + `FRED`) and compute peer-neutralized scores (`archetype → GICS sector → universe`) mapped via Normal CDF $\Phi(Z) \in [0.01, 0.99]$.

## 1. The 7 Pluggable Playbooks

| Playbook ID | Core Institutional Signals (Archetype-Adapted) | Default Filter Gate (When Used in `--filter-playbooks`) | Best Regime / Mandate |
| :--- | :--- | :--- | :--- |
| `compounder` | Operating `ROIC`, `3Y ROIIC`, Gross Margin & 5Y stability, `FCF/NI` cash conversion, `Novy-Marx GP/A`, **`Reverse-DCF Expectations Gap`** *(Banks use `ROTCE`, `-Efficiency`, `Damodaran P/TBV~ROTCE`; REITs use `AFFO Yield` & `Implied Cap Rate`)* | `ROIC ≥ 12%` (or `ROTCE/ROE ≥ 11%`), `Cash Conv ≥ 0.65x`, `Reverse-DCF Hurdle ≤ 35%` | 5–10Y secular compounding, late-cycle quality defense |
| `deep_value` | `Acquirer's Multiple (EBIT/EV)` *(Mid-Cycle `EBIT/EV` & `CFO/EV` for Cyclicals; `TBV/P` for Banks; `AFFO Yield` for REITs; `Net Cash/MCap` for Clinical Biotech)*, `Fwd E/P`, `Timely B/P`, **`3-Pillar Shareholder Yield`** (`Div + Net Buyback + Net Debt Paydown`), **`Piotroski F-Score (0–9)`** | `Piotroski F-Score ≥ 6` (where applicable) AND Value CDF `≥ 0.45` | Post-selloff mean reversion, HKEX/cyclical deep value |
| `garp_growth` | Blended `3Y Rev CAGR + Fwd FY1 Rev Growth`, **`Mohanram G-Score (0–8)`** *(7 GAAP signals auto-normalized to 0–8)*, `-EVEG`, **`Total Return Hurdle`** (`True FCF Yield + Growth`), **`BVP Rule of X`** (`2.5×Growth + True FCF ex-SBC%`) for SaaS/Platforms, `-DSI Inventory Bloat` for Semis | Blended growth `≥ 8%`, `Mohanram G-Score ≥ 4.0`, positive `True FCF ex-SBC` (SaaS/Platforms) | Mid-cycle secular growth with valuation discipline |
| `multifactor_rich_cheap` | Integrated Value (`CFO/EV` + `Fwd E/P`) + Quality (`GP/A` + `-Sloan Accruals`) + **`Residual Momentum (12-1)`** + **`Frog-in-the-Pan Negative ID`** + **`Damodaran Cross-Sectional OLS Residual`** (`P/TBV~ROTCE` Financials; `EV/IC~ROIC+Growth+Margin+Beta` Corporates) | Multi-Factor CDF `≥ 0.45` | Broad all-weather systematic idea generation |
| `timing_catalyst` | **`Minervini Stage 2 (0–8)`**, `52W High Proximity`, `FIP Smoothness`, **`30d FY1/FY2 Estimate Revision Breadth`**, **`90d Revision Magnitude`**, **`4Q EPS Surprise`**, `Orphan Stock` bonus (`≤ 3` analysts), Pass-2 **`Form 4` Opportunistic Cluster Buys**, **`SC 13D`**, **`Form 10` Spin-Offs**, `Net Buyback ≥ 3%` | `Stage 2 ≥ 5/8` OR (`P > SMA200` & `52W Prox ≥ 75%`) OR `30d Revision Breadth ≥ +15%` | Entry timing overlay avoiding dead-money bases & falling knives |
| `defensive_income` | Safe `Dividend Yield` (**excludes top-25% sucker-yield traps** where `FCF Payout > 80%` or `12M Ret < -10%`), `Dividend Streak`, `FCF Dividend Coverage`, **`Vasicek-Shrunk Low Beta (BAB)`**, `-252d Vol`, `5Y Max Drawdown` resilience | Not flagged as sucker-yield AND `BAB Beta ≤ 1.15` | Bear markets, defensive income, low-drawdown mandates |
| `short_avoid` | Chanos `Melting Ice Cube` + `Forensic Cracks + P/S > 2x` + `Serial Acquirer Roll-Up` + `Cash Burn/Dilution` + `Mohanram G ≤ 2` + `Lazy Prices 10-K Churn` *(plus US `SI % Float` & `DTC` squeeze warnings)* | `≥ 2` short archetypes triggered | Standalone short / "Do-Not-Touch" red-flag watchlist |

---

## 2. Multi-Playbook Joint Filter & Rank Fusion Modes (`--fusion-mode`)

1. **`gated_ensemble` (Default):** Enforces `--filter-playbooks` (requiring ALL filters or `--min-filter-passes M` of `N` quorum), then jointly ranks survivors via multiplicative Normal CDF:
   $$\text{Score}_i = \prod_{k} \left(S_{i,k}\right)^{w_k} + \text{conviction\_boost}$$
   *Strength:* Eliminates cross-factor cancellation (a stock scoring `0.80` on Value and `0.80` on Quality beats a `0.99 / 0.15` single-factor extreme).
2. **`integrated_cdf`:** Same multiplicative Normal CDF fusion without requiring strict pre-gating unless `--filter-playbooks` is explicitly supplied.
3. **`rrf` (Reciprocal Rank Fusion):** Combines intra-survivor playbook ranks $r_{i,k}$ via $\sum_k \frac{w_k}{20 + r_{i,k}}$ (rescaled to `[0, 1]`).
   *Strength:* Outlier-proof consensus ranking when mixing discrete/skewed playbooks (e.g., `deep_value` + `timing_catalyst`).
4. **`weighted_z`:** Linear weighted Z-score $\sum_k w_k Z_{i,k}$ plus `+conviction_bonus` for each ranking playbook placing the stock in the top 25%.

---

## 3. Built-In Named Presets (`--preset`)

| Preset | Filter Playbooks (Quorum) | Ranking Weights | Fusion Mode | Best Used For |
| :--- | :--- | :--- | :--- | :--- |
| `secular_compounder_growth` | `compounder, garp_growth` (`quorum=1`) | `40% compounder, 35% garp_growth, 15% multifactor, 10% timing` | `gated_ensemble` | Long-term secular quality compounders & growth |
| `deep_value_catalyst` | `deep_value` (`1/1`) | `45% deep_value, 25% compounder, 30% timing` | `gated_ensemble` | Contrarian deep value + catalysts / turnarounds |
| `all_weather_quantamental` | *(none — default preset)* | `30% compounder, 25% deep_value, 25% multifactor, 20% timing` | `rrf` | Balanced all-weather cross-style consensus |
| `defensive_quality_income` | `defensive_income` (`1/1`) | `45% defensive_income, 40% compounder, 15% deep_value` | `integrated_cdf` | Capital preservation, low-vol & sustainable income |
| `breakout_growth_leaders` | `garp_growth, timing_catalyst` (`quorum=2`) | `45% garp_growth, 35% timing, 20% compounder` | `gated_ensemble` | High-momentum Stage-2 / estimate-revision leaders |
| `forensic_short_hunt` | *(none — keeps forensic failures)* | `100% short_avoid` | `weighted_z` | Short-idea generation / "Do-Not-Touch" red-flag watchlist |
