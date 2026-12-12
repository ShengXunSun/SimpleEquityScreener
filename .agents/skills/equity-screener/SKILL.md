---
name: equity-screener
description: >-
  Run a deterministic 4-layer, 51-archetype, multi-playbook institutional stock screen on
  100% free open public data (yfinance, SEC EDGAR, FDIC BankFind, FRED). Use when screening
  stocks for investment research, combining multiple screening playbooks to filter and rank
  together, auditing candidates for forensic/distress red flags, or building a short/avoid watchlist.
---

# Institutional Multi-Playbook Equity Screener

Standalone 4-layer screening pipeline located in [scripts/](./scripts/):
- **Layer 1:** Multi-currency FX alignment, statement-derived FCF (`CFO − CapEx`), `True FCF ex-SBC`, optional fail-closed hard filters, and Pass-2 SEC EDGAR + FDIC BankFind reconciliation.
- **Layer 4 (Schema Backbone):** 51 detailed GICS sub-sector archetypes across all 11 GICS sectors / ~145 Yahoo Finance industries (grouped into 11 data-driven `sector_family` adapters) governing both forensic exemptions and sector-adapted scoring.
- **Layer 2:** Hard solvency/audit kill-switches + triangulated forensic accounting flags (`Beneish M`, `Dechow F`, `Montier C`, `Sloan/NOA`, `Altman Z/Z''`, `Ohlson O`, `Bharath-Shumway Naive DD`, `CHS 12M`, `Lazy Prices` 10-K diff).
- **Layer 3:** 7 pluggable playbooks combined via 4 joint filter-and-rank fusion modes (`gated_ensemble`, `integrated_cdf`, `rrf`, `weighted_z`).

## References (Load Only for Relevant Branch)

- **Choosing or customizing Layer 3 playbooks, presets, or fusion modes:** read [references/playbooks.md](./references/playbooks.md).
- **Checking Layer 4 archetype routing, exemptions, or sector-specific metrics:** read [references/sector-adapters.md](./references/sector-adapters.md).
- **Investigating or explaining Layer 2 forensic scores, `WARN` flags, rejections, or data warnings:** read [references/forensic-gates.md](./references/forensic-gates.md).

## Execution Steps

### Step 1: Lock Universe, Playbooks & Filter Parameters
1. Collect from the user prompt (never assume hidden workspace mandate files):
   - Ticker universe (`--universe <json|txt>` or `--tickers AAPL,MSFT,...`)
   - Active preset (`--preset`, default `all_weather_quantamental`) **or** custom `--filter-playbooks` + `--min-filter-passes` + `--rank-playbooks` + `--fusion-mode`
   - Optional Layer 1 hard filters (`--min-market-cap-m`, `--min-adv-m`, `--max-beta`, `--max-nd-ebitda`, `--min-icr`, `--require-positive-fcf`, `--exclude-tickers`, `--exclude-sectors`, or `--config <file>`)
   - Diversity guardrails (`--top-n`, `--max-per-archetype`, `--max-per-gics-sector`, `--region-quota`) and forensic strictness (`--forensic-strictness strict|balanced|lenient`).

**Done when:** Universe, active filter/rank playbooks, fusion mode, optional hard filters, and diversity caps are explicitly chosen.

### Step 2: Run the Two-Pass Deterministic Screen
Execute [scripts/run_screen.py](./scripts/run_screen.py) via `uv run python`:

```powershell
# Preset run with explicit hard filters + Pass-2 SEC EDGAR & FDIC enrichment
uv run python .agents/skills/equity-screener/scripts/run_screen.py `
  --tickers "AAPL,MSFT,V,JPM,KLAC,LLY,COST,XOM,LIN,CAT,PLD,NEE,2020.HK,0700.HK" `
  --preset secular_compounder_growth `
  --min-market-cap-m 5000 --min-adv-m 25 --max-nd-ebitda 3.5 --require-positive-fcf `
  --top-n 10 --max-per-archetype 2 --edgar-top-k 25 `
  --output-dir screener_output

# Custom multi-playbook filter + joint rank (M-of-N filter quorum + RRF fusion)
uv run python .agents/skills/equity-screener/scripts/run_screen.py `
  --universe watchlist.json `
  --filter-playbooks compounder,timing_catalyst --min-filter-passes 2 `
  --rank-playbooks compounder:0.40,deep_value:0.30,garp_growth:0.30 `
  --fusion-mode rrf --top-n 10 --edgar-top-k 25 `
  --output-dir screener_output
```

**Done when:** Exit code is `0` and all four outputs exist in `--output-dir`: `screening_results.json`, `screening_funnel.md`, `playbook_matrix.md`, and `forensic_report.md`.

### Step 3: Audit Data Integrity, Archetypes & Forensic Warnings
1. Read `forensic_report.md` (including its `Detailed Forensic & Audit Notes` section) and `screening_funnel.md`.
2. For every finalist or notable rejected stock carrying a `WARN`, forensic flag, or substantive warning (`YAHOO_FCF_MISMATCH`, `EDGAR_FCF_DIVERGENCE`, `PEAK_CYCLE_MARGIN`, `INVENTORY_BLOAT`, `INORGANIC_GROWTH_CHECK`, `GOODWILL_BLOAT`, `EDGAR_8K_401`, or any Layer-2 accounting/distress score), extract three items using `forensic_report.md` and [references/forensic-gates.md](./references/forensic-gates.md):
   - **Observed score vs. normal baseline & cutoff** (e.g., `Dechow F = 2.12` vs. `1.00` average-firm baseline and `> 1.85` risk cutoff)
   - **Plain-English implication** (what economic, accounting, cyclical, dilution, or solvency risk the number signals)
   - **Concrete filing check & benign causes** (exact footnote/line item to inspect and legitimate non-fraud explanations such as M&A years, backlog build, or IFRS/HKFRS accounting quirks).
3. Verify each finalist's assigned Layer-4 `archetype_id` matches its actual business model (add an override in `TICKER_ARCHETYPE_OVERRIDES` if a multi-business conglomerate is misclassified).

**Done when:** Every finalist warning and rejected-contender flag has a plain-English implication and specific verification step, with zero unexplained codes or silent proxies.

### Step 4: Primary-Source Spot Check for Non-US & Flagged Finalists
1. For any non-US finalist (`edgar_applicable: false`, e.g., `*.HK` tickers where Yahoo returns annual FY data only) or US finalist flagged with `EDGAR_FCF_DIVERGENCE` / `EDGAR_8K_401`, verify latest primary filing numbers before advancing it to deep-dive coverage.
2. For equity REIT (`reits_infra_digital`, `reits_residential_healthcare`, `reits_retail_office_specialty`) or `saas_cloud_software` finalists, note explicitly in your summary that `P/AFFO` and `Rule of X` used statement proxies and list the primary-filing KPIs (`Nareit AFFO`, `Same-Store NOI`, `ARR`, `NRR`) to confirm in deep-dive research.

**Done when:** Every finalist promoted to research has reconciled primary metrics and explicit proxy caveats.

### Step 5: Present the Multi-Playbook Decision Brief
Deliver a clear summary linking to the generated artifacts (`screening_funnel.md`, `playbook_matrix.md`, `forensic_report.md`) covering:
- Funnel attrition across Layers 1–4
- Finalists' per-playbook ranks, consensus top-25% count, and detailed archetype coverage
- **Dedicated `Forensic & Audit Breakdown` (Plain English):** Explain every `WARN`, forensic score, cyclical/inventory alert, and notable rejection cited in the brief in plain language—always stating **(1) what the metric measures and its normal baseline vs. cutoff, (2) what the observed number implies for an investor, and (3) what specific footnote or filing line to verify next**. Keep table cells scannable and unpack all forensic/audit meanings in prose bullets right below the table.
- Any rejected high-scoring contenders (diversity skips, CapEx/FCF hard-kills, or peer-pool blind spots).

**Done when:** Every finalist and highlighted risk carries a plain-English forensic/audit explanation tying observed numbers to baselines, real-world implications, and concrete filing checks.
