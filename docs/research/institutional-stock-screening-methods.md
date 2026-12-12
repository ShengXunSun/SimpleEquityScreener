# Institutional & Wall Street Equity Screening Methodologies: Comprehensive Primary-Source Reference

**Purpose:** Exhaustive, primary-source-verified reference of equity screening methodologies actively deployed across Wall Street—spanning long-only fundamental managers, quantitative factor funds, index providers, multi-manager long/short pods, credit/forensic desks, event-driven hedge funds, and sector-specialist teams. Designed to guide the architecture of a modular equity screening skill.

**Verification Standard:** Every formula, cutoff threshold, index rule, and empirical finding is grounded in its primary source (peer-reviewed academic publications in *JF*, *JFE*, *RFS*, *JAR*, *TAR*, *FAJ*, *QJE*, *JAE*, *RAST*, *CAR*; official MSCI, S&P Dow Jones Indices, FTSE Russell, Nareit, and BVP methodology documents; SEC/PCAOB/BIS rules; and foundational practitioner texts).

---

## Executive Taxonomy & Master Decision Matrix

Institutional investors do not rely on a single "magic" screen. Street screening methodologies organize into **seven major families** plus **five sector-specific engines** that replace broken universal metrics.

| Family | Representative Methods | Primary Alpha / Risk Engine | Best Market Regime / Horizon | Primary Failure Mode / Trap | Free/EDGAR/Yahoo Data Feasibility |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **1. Fundamental Value & Economic Return** | Graham NCAV, Magic Formula, Acquirer's Multiple, Piotroski F-Score, Mohanram G-Score, GARP/PEG, ROIC/ROIIC Compounders, HOLT CFROI, EVA Momentum, Reverse-DCF, Dividend Growth, SOTP/Owner-Operator | Buying intrinsic value or compounding economics below market-implied expectations | 2–5+ yr horizon; high valuation dispersion; post-recession recoveries (Value) or mid/late-cycle compounding (Quality) | Value traps (melting ice cubes), peak-cycle multiple traps, Nifty-Fifty duration blowups, stale GAAP intangibles | **High** *(except full proprietary HOLT/ISS adjustments)* |
| **2. Systematic & Factor Quant** | Fama-French 5F / Carhart / HXZ $q$-Factor, MSCI Enhanced Value, O'Shaughnessy VC2, AQR HML Devil & QMJ, Novy-Marx GP/A, Shareholder Yield, Low-Vol/BAB, Asset Growth, Damodaran Rich/Cheap Regressions, Integrated Multi-Factor | Capturing persistent cross-sectional risk premia and behavioral mispricings with strict statistical hygiene | 3–10+ yr horizon; broad liquid universes; diversified across negatively correlated factors (Value + Momentum + Quality) | Multi-year factor droughts, quant crowding/deleveraging cascades (Aug 2007), rate-sensitive unconstrained Low-Vol | **High** *(fully computable from price + financial statements)* |
| **3. Forensic, Distress, Short & Governance Gates** | Beneish M-Score, Dechow F-Score, Sloan/RSST Accruals, Hirshleifer NOA, Montier C-Score, Altman Z/Z'', Ohlson O-Score, Merton DD, CHS Failure Hazard, Refinancing Wall / BIS Zombie, SBC & Non-GAAP Spread, Short Archetypes, SOX 404 / ESG | Eliminating left-tail blowups, paper profits, dilution, and insolvency before capital is committed; generating alpha shorts | **Always-on defensive gate**; short alpha peaks in tightening credit / late-cycle / post-bubble unwinds | Sector false positives (Banks/REITs/SaaS/negative-WC champions), short squeezes, lagging audit/ESG flags | **High** *(except prime-broker CTB/Utilization & paid ESG ratings)* |
| **4. Momentum, Revisions & Technical Timing** | SUE / PEAD, Estimate Revision Breadth, Beat-and-Raise, 12-1 Momentum, Residual Momentum, Frog-in-the-Pan (FIP ID), 52-Wk High, CAN SLIM, Minervini Stage 2 / VCP | Behavioral underreaction to gradual fundamental drift, analyst anchoring, and institutional accumulation footprints | Trending expansions, high earnings dispersion, 1–12 mo holding periods; timing overlay for fundamental screens | Violent V-shaped bear-market rebound "momentum crashes," peak-cycle analyst lag, choppy-market breakout whipsaws | **Medium–High** *(price/technical/SUE free; real-time revision breadth needs consensus feed)* |
| **5. Event-Driven, Positioning & Alt-Data/NLP** | Spin-Offs, Reorg Equities, Merger Arb, Rights Offerings, S&P/Russell Reconstitution, Activist 13D, Buybacks, Opportunistic Form 4 Cluster Buys, Curated 13F, Orphan Stocks, Options Skew, Supply-Chain Links, Alt-Data Nowcasts, "Lazy Prices" 10-K Diffs | Forced non-economic selling, hard catalysts eliminating dead-money time decay, insider/options information asymmetry, limited analyst attention | Event-driven windows (3–24 mos); low beta to broad indices; post-selloff troughs (Form 4); short-side risk flags (Lazy Prices) | Merger-arb crash correlation (short-put payoff), garbage-barge spin-offs, 45-day 13F lag, alt-data whisper crowding & MNPI risk | **Medium** *(SEC Form 4, 13D, 13F, Form 10, 10-K NLP are free via EDGAR; alt-data & Revere paid)* |
| **6. Top-Down Macro & Sector Rotation** | Fidelity 4-Phase Business Cycle Scorecard, Rolling Multivariate Macro-Beta Regressions (Rates, Inflation, USD, Commodities) | Aligning sector/factor exposures with macroeconomic cycle phase and interest-rate/inflation sensitivities | Regime transitions (early-cycle recovery, late-cycle inflation, recession defense) | Macro forecasting error; non-stationary stock-bond/rate betas flipping sign across inflation regimes | **High** *(FRED/Treasury/FX/commodity series + equity returns free)* |
| **7. Sector-Specific Engines** | Banks (P/TBV vs ROTCE, CET1, NIM), REITs (FFO/AFFO, EBITDAre, NAV), SaaS (Rule of X, NRR, Magic #, FCF ex-SBC), Cyclicals (Normalized Mid-Cycle, EV/DACF, Book-to-Bill/DSI), Biotech (Cash Runway, Neg EV, Catalyst) | Replacing structurally broken universal metrics (`EV/EBITDA`, `Altman Z`, `FCF`, `P/E`) with true industry unit economics | Mandatory whenever screening across mixed sectors (always segregate specialized GICS sectors) | Late-cycle credit losses hiding behind high bank ROTCE; secular disruption disguised as a normal cycle; binary biotech trial risk | **Medium–High** *(Banks/REITs/Cyclicals/Biotech mostly via filings; SaaS NRR/ARR requires filing parsing)* |

---

# Part I: Fundamental Value, Quality, GARP & Economic-Return Screening

## 1. Benjamin Graham Classical Deep-Value Screens

### 1.1 Institutional Origin & Primary Sources
- Benjamin Graham & David L. Dodd (1934), *Security Analysis* (McGraw-Hill) — origin of Net Current Asset Value (NCAV) liquidation-floor investing.
- Benjamin Graham (1949; 4th rev. ed. 1973), *The Intelligent Investor* (Harper & Row) — Ch. 14 (*Defensive Investor*) and Ch. 15 (*Enterprising Investor*).
- Empirical validation: Henry R. Oppenheimer (1986), *"Ben Graham's Net Current Asset Values: A Performance Update,"* *Financial Analysts Journal*, 42(6), 40–47 — [DOI: 10.2469/faj.v42.n6.40](https://doi.org/10.2469/faj.v42.n6.40).

### 1.2 How It Works (Exact Formulas & Canonical Thresholds)

#### A. Net-Net / NCAV Liquidation Screen
Strips out all fixed assets (PP&E), goodwill, and intangibles (valued at zero) and deducts all senior claims from current assets:
$$\text{NCAV} = \text{Current Assets} - \text{Total Liabilities} - \text{Preferred Stock}$$
- **Purchase Rule (Two-Thirds Margin of Safety):** $\text{Market Cap} \le \frac{2}{3} \times \text{NCAV}$ ($\text{P/NCAV} \le 0.667$).
- **Practitioner Haircut Variant (Net-Net Working Capital — NNWC):**
  $$\text{NNWC} = \text{Cash \& STI} + 0.75(\text{Accounts Receivable}) + 0.50(\text{Inventory}) - \text{Total Liabilities}$$
- **Portfolio Discipline:** Requires wide diversification (30–100 names in Graham-Newman Corp.) to absorb individual business failures; exit on convergence to $100\%$ of NCAV or after 2–3 years.

#### B. Defensive Investor 7 Criteria (*Intelligent Investor*, Ch. 14)
1. **Adequate Size:** $\ge \$100\text{M}$ sales (industrials) in 1973 dollars ($\approx \$700\text{M}\text{–}\$1\text{B}+$ today).
2. **Strong Financial Condition:** $\text{Current Ratio} \ge 2.0$ **and** $\text{Long-Term Debt} \le \text{Net Current Assets}$ (for utilities: $\text{Debt} \le 2\times \text{Book Equity}$).
3. **Earnings Stability:** Positive GAAP earnings in each of the past **10 consecutive years**.
4. **Dividend Record:** Uninterrupted dividends for **20 consecutive years**.
5. **Earnings Growth:** Minimum **33.3% cumulative EPS growth** over 10 years (comparing 3-year averages at start and end).
6. **Moderate P/E:** $\text{Price} \le 15 \times \text{3-Year Average EPS}$.
7. **Moderate P/B & Graham Number:** $\text{P/B} \le 1.5\text{x}$, or combined cap:
   $$\text{P/E} \times \text{P/B} \le 22.5 \quad \Longleftrightarrow \quad \text{Graham Number} = \sqrt{22.5 \times \text{EPS} \times \text{BVPS}}$$

#### C. Enterprising Investor 5 Quantitative Criteria (*Intelligent Investor*, Ch. 15)
Starting from low-P/E secondary industrials (e.g., $\text{P/E} \le 9\text{x}$ or bottom decile): (1) $\text{Current Ratio} \ge 1.5$ and $\text{LT Debt} \le 110\%$ of Net Current Assets; (2) no deficits in past **5 years**; (3) pays **some current dividend**; (4) current EPS $>$ EPS 5 years prior; (5) $\text{Price} \le 1.2\times \text{Net Tangible Assets}$.

### 1.3 Why Professionals Use It
Provides an asymmetric **hard asset liquidation floor** while receiving operating assets and turnaround optionality for free. Exploits forced institutional selling and neglect in micro-cap and distressed industrial markets.

### 1.4 When It Works Best & When It Breaks
- **Best:** Deep bear-market troughs (1974, 2002, March 2009, March 2020) and balance-sheet-conservative markets (**Japan, South Korea, Hong Kong**, European small-caps).
- **Breaks:** Almost zero institutional capacity in normal U.S. markets (modern U.S. net-nets are disproportionately cash-burning clinical biotechs or fraud-risk micro-caps); "melting ice cube" operating losses rapidly erode NCAV; Defensive $\text{P/B} \le 1.5\text{x}$ and 20Y dividend streaks structurally blind the screen to modern intangible-heavy, buyback-driven compounders.

---

## 2. Joel Greenblatt's Magic Formula & Tobias Carlisle's Acquirer's Multiple

### 2.1 Institutional Origin & Primary Sources
- Joel Greenblatt (2005; rev. 2010), *The Little Book That Still Beats the Market* (Wiley) & [magicformulainvesting.com](https://www.magicformulainvesting.com).
- Wesley R. Gray & Tobias E. Carlisle (2012), *Quantitative Value* (Wiley); Tobias E. Carlisle (2014), *Deep Value* (Wiley); Tobias E. Carlisle (2017), *The Acquirer's Multiple* (Ballymena Press) & [acquirersmultiple.com](https://acquirersmultiple.com).

### 2.2 How It Works (Exact Mechanics & Formulas)

#### A. Magic Formula (Excludes Financials, Utilities & Foreign ADRs)
Ranks all eligible stocks above a market-cap floor independently from $1$ (best) to $N$ (worst) on two metrics and buys the **20–30 lowest combined-rank ($\text{Rank}_{\text{EY}} + \text{Rank}_{\text{ROC}}$)** stocks for 1 year:
1. **Earnings Yield (Valuation):**
   $$\text{Earnings Yield} = \frac{\text{EBIT}}{\text{Enterprise Value}} \qquad \left(\text{EV} = \text{MCap} + \text{Debt} + \text{Pref} + \text{Minority Int.} - \text{Excess Cash}\right)$$
2. **Return on Tangible Capital (Quality):**
   $$\text{ROC} = \frac{\text{EBIT}}{\text{Net Working Capital (floored at 0)} + \text{Net Fixed Assets (Net PP\&E)}}$$
   *(Goodwill and acquired intangibles are intentionally excluded to measure incremental physical operating economics.)*

#### B. Carlisle's Acquirer's Multiple (Pure Deep-Value Strip-Out)
Strips out ROC entirely and ranks purely from lowest positive multiple upward (selecting the **cheapest decile / top 30 names**):
$$\text{Acquirer's Multiple} = \frac{\text{Enterprise Value}}{\text{Operating Earnings (EBIT)}}$$
- **Empirical Evidence (Gray & Carlisle 2012; Carlisle 2014, 2017):** Across 1973–2017 U.S. data, pure Acquirer's Multiple decile portfolios delivered ~**17%+ CAGR**, outperforming the combined Magic Formula (~**12.8%–13.9%**) and S&P 500 (~**10.4%–10.5%**).

### 2.3 Why Professionals Use It
- **Capital-Structure Neutrality:** Unlike P/E, EV/EBIT penalizes debt and credits cash—mirroring the exact pre-tax takeover multiple private equity and activists evaluate.
- **Carlisle's Mean-Reversion Insight:** Extreme trailing ROC often marks *peak-cycle* margins about to revert downward, while dual-ranking dilutes deep value by excluding temporarily depressed turnarounds whose ROC is artificially low precisely because earnings are at a trough.

### 2.4 When It Works Best & When It Breaks
- **Best:** Post-recession recoveries, M&A/LBO waves, value expansions, and small/mid-cap arenas.
- **Breaks:** Peak-cycle commodity/cyclical earnings traps (low trailing EV/EBIT right before EBIT collapses); capital-intensive industries where Maintenance CapEx vastly exceeds Depreciation (many desks swap to `EV / (EBITDA - Maint. CapEx)` or `EV / Unlevered FCF`); multi-year underperformance stretches vs. growth benchmarks (e.g., 2015–2020) that test investor conviction.

---

## 3. Piotroski F-Score (Value-Trap Filter)

### 3.1 Institutional Origin & Primary Source
- Joseph D. Piotroski (2000), *"Value Investing: The Use of Historical Financial Statement Information to Separate Winners from Losers,"* *Journal of Accounting Research*, 38 (Supplement), 1–41 — [DOI: 10.2307/2672906](https://doi.org/10.2307/2672906).

### 3.2 How It Works (Exact 9 Binary Signals)
**Mandatory Universe Pre-Condition:** Strictly designed to operate **inside the highest Book-to-Market (cheapest 20%) value universe**, using beginning total assets ($A_{t-1}$) or average total assets ($\bar{A}_t$) to prevent look-ahead bias:

| Category | Signal | Exact Condition for `+1` Point |
| :--- | :--- | :--- |
| **Profitability (4)** | 1. $F\_\text{ROA}$ | $\text{ROA}_t = \text{NI before Extra.}_t / A_{t-1} > 0$ |
| | 2. $F\_\text{CFO}$ | $\text{CFO}_t = \text{Cash Flow from Operations}_t / A_{t-1} > 0$ |
| | 3. $F\_\Delta\text{ROA}$ | $\text{ROA}_t - \text{ROA}_{t-1} > 0$ |
| | 4. $F\_\text{ACCRUAL}$ | $\text{CFO}_t > \text{ROA}_t$ *(negative accruals / cash-backed profits)* |
| **Leverage, Liquidity & Funding (3)** | 5. $F\_\Delta\text{LEVER}$ | $\Delta(\text{Long-Term Debt}_t / \bar{A}_t) < 0$ *(de-leveraging)* |
| | 6. $F\_\Delta\text{LIQUID}$ | $\Delta(\text{Current Assets}_t / \text{Current Liabilities}_t) > 0$ |
| | 7. $F\_\text{EQ\_OFFER}$ | No common equity issued in year $t$ *(no dilution)* |
| **Operating Efficiency (2)** | 8. $F\_\Delta\text{MARGIN}$ | $\Delta(\text{Gross Profit}_t / \text{Revenue}_t) > 0$ |
| | 9. $F\_\Delta\text{TURN}$ | $\Delta(\text{Revenue}_t / A_{t-1}) > 0$ |

- **Cutoffs:** **$\text{F-Score} \ge 7$** (or strict **8–9**) for quality value winners; **$\le 2$** (0–1) for distressed value traps/shorts.
- **Empirical Result (1976–1996):** Selecting high F-Score firms inside the top B/M quintile boosted mean annual return by **$\ge +7.5\%$/yr**; long 8–9 / short 0–1 earned **23% annually**.

### 3.3 Why Professionals Use It
Over **55% of cheap high-B/M stocks underperform** because they are genuinely deteriorating. F-Score strips out the bleeding left tail of value indexes and spots DuPont-driven operational inflections (rising margin + rising turnover + cash backing) before neglected stocks get sell-side upgrades.

### 3.4 When It Works Best & When It Breaks
- **Best:** Overlay filter on deep-value, low-P/B, NCAV, or Acquirer's Multiple small/mid-cap pools.
- **Breaks:** Fails on low-B/M **growth/glamour** stocks (healthy growers dilute modestly via SBC or invest working capital); undefined for **Financials & REITs** (no current ratio/gross margin); binary cliffs treat $+1\text{ bp}$ identically to $+500\text{ bps}$ and lag intra-year macro shocks.

---

## 4. Mohanram G-Score (Growth-Trap Filter)

### 4.1 Institutional Origin & Primary Source
- Partha S. Mohanram (2005), *"Separating Winners from Losers among Low Book-to-Market Stocks Using Financial Statement Analysis,"* *Review of Accounting Studies*, 10(2–3), 133–170 — [DOI: 10.1007/s11142-005-1526-4](https://doi.org/10.1007/s11142-005-1526-4).

### 4.2 How It Works (Exact 8 Signals Inside Lowest Book-to-Market Quintile)
Applied strictly inside the **cheapest-B/M = most expensive 20% ("growth/glamour") universe**. Unlike Piotroski, **7 of 8 signals benchmark the firm against its 2-digit SIC industry median** (scaling flows by $A_{t-1}$):

| Category | Signal | Exact Condition for `+1` Point |
| :--- | :--- | :--- |
| **Profitability & CF (3)** | $G_1$ Relative ROA | $\text{ROA}_t > \text{Industry Median ROA}$ |
| | $G_2$ Relative CFROA | $\text{CFO}_t / A_{t-1} > \text{Industry Median CFROA}$ |
| | $G_3$ Accruals (Absolute) | $\text{CFO}_t > \text{Net Income}_t$ |
| **Anti-Extrapolation Stability (2)** | $G_4$ Earnings Stability | Trailing 3–5Y $\text{Var}(\text{ROA}) < \text{Industry Median}$ |
| | $G_5$ Sales Growth Stability | Trailing 3–5Y $\text{Var}(\text{YoY Sales Growth}) < \text{Industry Median}$ |
| **Accounting Conservatism (3)** | $G_6$ R&D Intensity | $\text{R\&D}_t / A_{t-1} > \text{Industry Median}$ |
| | $G_7$ CapEx Intensity | $\text{CapEx}_t / A_{t-1} > \text{Industry Median}$ |
| | $G_8$ Advertising Intensity | $\text{Advertising}_t / A_{t-1} > \text{Industry Median}$ |

- **Cutoffs:** **$\text{G-Score} \ge 6$** (durable growth longs); **$\le 1$** (fragile glamour traps / high-alpha shorts).

### 4.3 Why Professionals Use It
Solves Piotroski's blind spot on growth stocks. Growth blowups rarely come from near-term insolvency—they come from **naive investor extrapolation** of erratic growth ($G_4, G_5$) and hollow narratives lacking real intangible reinvestment. GAAP forces immediate expensing of R&D and advertising, depressing reported book value and current earnings while building real economic moats ($G_6\text{–}G_8$). Mohanram showed a large share of the ~20%+ long-short spread originates on the **short side** (flagging low-G-Score story stocks).

### 4.4 When It Works Best & When It Breaks
- **Best:** Growth-equity risk control and L/S hedge fund short books during late-cycle speculative growth booms.
- **Breaks:** Modern U.S. GAAP often buries advertising inside SG&A (collapsing $G_8$ to zero across B2B SaaS/industrials); asset-light software firms have low physical CapEx ($G_7$); not calibrated for distressed value turnarounds or pre-profit hyper-growth companies intentionally running negative ROA.

---

## 5. GARP (Growth at a Reasonable Price), PEG / PEGY & Modern Institutional Refinements

### 5.1 Institutional Origin & Primary Sources
- Peter Lynch & John Rothchild (1989; rev. 2000), *One Up on Wall Street* (Simon & Schuster).
- Mathematical Critique: Aswath Damodaran (NYU Stern), *"PEG Ratios"* — [pages.stern.nyu.edu/~adamodar/pdfiles/peg.pdf](https://pages.stern.nyu.edu/~adamodar/pdfiles/peg.pdf).
- Cloud/SaaS GARP: Bessemer Venture Partners (2023–2024), *"The Rule of X"* — [bvp.com/atlas/the-rule-of-x](https://www.bvp.com/atlas/the-rule-of-x).

### 5.2 How It Works (Exact Formulas & Institutional Upgrades)
1. **Classic PEG & PEGY (Lynch):**
   $$\text{PEG} = \frac{\text{Forward P/E}}{\text{Expected 3–5Y EPS CAGR (\%)}}, \qquad \text{PEGY} = \frac{\text{Forward P/E}}{\text{Expected 3–5Y EPS CAGR (\%)} + \text{Dividend Yield (\%)}}$$
   - *Canonical Thresholds:* $< 1.0$ (sweet spot $0.5\text{–}0.8$); cap assumed growth at $20\%\text{–}25\%$ to prevent unsustainable hyper-growth extrapolation.
2. **EV/EBITDA-to-EBITDA Growth (EVEG):** $\frac{\text{Fwd EV/EBITDA}}{\text{3Y EBITDA CAGR (\%)}}$ (target $< 0.8\text{–}1.0$, capital-structure neutral).
3. **Total Return Hurdle ("Yield + Growth"):**
   $$\text{Implied Total Return} = \text{Fwd FCF Yield (\%)} + \text{Expected 3–5Y FCF/Share CAGR (\%)} \ge 15\%\text{–}20\%$$
4. **Rule of 40 & Bessemer Rule of X (Cloud/Software GARP):**
   $$\text{Rule of X} = (\text{YoY ARR/Revenue Growth (\%)} \times M) + \text{FCF Margin (\%)} \quad (M \approx 2.0\text{x–}3.0\text{x})$$

### 5.3 Why Professionals Use It
Bridges the false dichotomy between deep value (which misses 20%+ secular compounders at 22x P/E) and unrestrained momentum growth; PEGY prevents mature dividend-paying stalwarts from looking artificially expensive.

### 5.4 When It Works Best & When It Breaks
- **Best:** Mid-cycle expansions, stable rate environments, and mid-cap organic growers.
- **Breaks (Damodaran's Critique):** Two-stage DDM proves fair PEG is **non-linear** with respect to risk (beta), interest rates, and payout ratio—naive $\text{PEG} < 1$ screens systematically tilt toward **high-risk, low-ROIC** companies. Also highly vulnerable to optimistic sell-side EPS growth forecasts and ignores whether growth is capital-light or debt-funded M&A.

---

## 6. Quality Compounder / Economic Moat / ROIC-Reinvestment Screening

### 6.1 Institutional Origin & Primary Sources
- Warren E. Buffett, Berkshire Hathaway Shareholder Letters ([1983 Economic Goodwill](https://www.berkshirehathaway.com/letters/1983.html), [1986 Owner Earnings](https://www.berkshirehathaway.com/letters/1986.html), [1992](https://www.berkshirehathaway.com/letters/1992.html), [2007 Great/Good/Gruesome](https://www.berkshirehathaway.com/letters/2007.html)).
- Terry Smith / Fundsmith LLP (*Owner's Manual*, [fundsmith.co.uk](https://www.fundsmith.co.uk/)); Chuck Akre (*Three-Legged Stool*, [akrecapital.com](https://www.akrecapital.com/)).
- Michael J. Mauboussin & Dan Callahan (Morgan Stanley Counterpoint Global), *"Return on Invested Capital"* (Oct 2022, [morganstanley.com](https://www.morganstanley.com/im/en-us/individual-investor/insights/consilient-observer/return-on-invested-capital.html)) & *"Measuring the Moat"* (Oct 2024, [morganstanley.com](https://www.morganstanley.com/im/en-us/individual-investor/insights/consilient-observer/measuring-the-moat.html)).
- Tim Koller, Marc Goedhart & David Wessels (McKinsey & Co.), *Valuation* (7th/8th ed., Wiley); Aswath Damodaran, *"Return Measures"* ([returnmeasures.pdf](https://pages.stern.nyu.edu/~adamodar/pdfiles/returnmeasures.pdf)).

### 6.2 How It Works (Exact Equations & Thresholds)
1. **ROIC (Mauboussin Operating Approach — immune to negative buyback equity):**
   $$\text{ROIC} = \frac{\text{NOPAT}}{\text{Invested Capital}} = \frac{\text{EBITA}(1 - t_{\text{cash}})}{\text{Op. Cash }(\approx 2\%\text{ Sales}) + \text{NWC} + \text{Net PP\&E} + \text{Goodwill \& Intangibles} + \text{Other Op. Assets}}$$
   *(Institutional desks compute **both** ROIC ex-Goodwill for organic unit economics and ROIC incl-Goodwill for M&A capital-allocation discipline.)*
2. **Return on Incremental Invested Capital (ROIIC) & Reinvestment Compounding:**
   $$\text{ROIIC}_{t-n \to t} = \frac{\text{NOPAT}_t - \text{NOPAT}_{t-n}}{\text{IC}_t - \text{IC}_{t-n}}, \qquad \text{Reinvestment Rate (RR)} = \frac{\text{CapEx} - \text{D\&A} + \Delta\text{NWC}}{\text{NOPAT}}$$
   $$\text{Intrinsic Operating Profit Growth } (g) = \text{ROIIC} \times \text{RR}$$
3. **McKinsey Key Value Driver Identity:** $V_0 = \frac{\text{NOPAT}_1 (1 - g/\text{ROIC})}{\text{WACC} - g}$ (proves growth creates value *iff* $\text{ROIC} > \text{WACC}$).
4. **Canonical Compounder Screen:** Sustained 5–10Y $\text{ROIC} > 15\%\text{–}20\%$ ($\text{ROIC} - \text{WACC} > +500\text{ bps}$); 3–5Y $\text{ROIIC} > 15\%$ with $\text{RR} > 30\%\text{–}50\%$; Gross Margin $> 40\%\text{–}60\%$ with 5Y $\sigma < 200\text{ bps}$; Cash Conversion $\text{FCF}/\text{NI} \ge 85\%\text{–}90\%$; Interest Coverage $> 10\text{x}$ & $\text{Net Debt/EBITDA} < 2.0\text{x}$; Capital Intensity $\text{CapEx}/\text{Sales} < 5\%\text{–}8\%$.

### 6.3 Why Professionals Use It
Over multi-decade horizons, shareholder returns converge toward underlying ROIC, enabling low turnover (5%–15%/yr), tax-deferred compounding, and strong downside protection ($< 80\%$ down-market capture).

### 6.4 When It Works Best & When It Breaks
- **Best:** Late-cycle slowdowns, recessions, moderate-rate compounding regimes, multi-decade horizons.
- **Breaks:** **"Nifty Fifty" Duration Trap** (paying 40x–50x FCF when rates spike causes 30%–50% de-ratings); **Legacy-ROIC Melting Moat** (obsolete incumbents look high-ROIC because they stopped investing in fully depreciated assets); **GAAP R&D Distortion** (expensed R&D understates IC unless capitalized per Mauboussin 2022).

---

## 7. Economic Profit Screening: HOLT CFROI® & Stern Stewart EVA® / EVA Momentum

### 7.1 Institutional Origin & Primary Sources
- **CFROI®:** Bartley J. Madden (1999), *CFROI Valuation* (Butterworth-Heinemann); Credit Suisse / UBS HOLT ([ubs.com HOLT](https://www.ubs.com/global/en/investment-bank/insights-and-data/global-research/holt.html)).
- **EVA® & EVA Momentum:** G. Bennett Stewart III (1991), *The Quest for Value* (HarperBusiness); (2009), *"EVA Momentum: The One Ratio That Tells the Whole Story,"* *Journal of Applied Corporate Finance*, 21(2), 74–86 — [DOI: 10.1111/j.1745-6622.2009.00228.x](https://doi.org/10.1111/j.1745-6622.2009.00228.x); (2013), *Best-Practice EVA* (Wiley).

### 7.2 How It Works (Exact Mechanics)
1. **HOLT CFROI® (Real Inflation-Adjusted IRR):** Restates Gross PP&E to current-dollar replacement cost (plus NWC, capitalized leases & R&D = **Gross Investment [GI]**), computes inflation-adjusted **Gross Cash Flow (GCF)** over estimated asset life $n$ with non-depreciating salvage release ($\text{SV}$), and solves for real IRR $r$:
   $$\text{GI} = \sum_{t=1}^{n} \frac{\text{GCF}}{(1 + r)^t} + \frac{\text{SV}}{(1 + r)^n}$$
   Paired with a forward-looking **Market-Implied Discount Rate** and an empirical **Competitive Fade Equation** decaying excess returns toward the ~**6% real** economy norm.
   - *Screens:* **"eCap" Wealth Creators** (sustained $\text{CFROI} > \text{DR}$, low volatility, priced below warranted fade) and **Restructuring Turnarounds** ($\text{CFROI} < \text{DR}$ shrinking real asset growth + upward CFROI revisions).
2. **Stern Stewart / ISS EVA® & PRVit:**
   $$\text{EVA} = \text{NOPAT} - (\text{WACC} \times \text{IC}), \qquad \text{EVA Momentum} = \frac{\Delta \text{EVA}}{\text{Sales}_{t-1}}$$
   $$\text{MVA} = \text{EV} - \text{IC}, \qquad \text{Future Growth Reliance (FGR)} = \frac{\text{MVA} - (\text{Current EVA}/\text{WACC})}{\text{EV}}$$
   - *Screen:* Positive/accelerating **EVA Momentum ($> +1\%\text{ to }+2\%$)** + **low/negative FGR** (market pricing in economic-profit shrinkage while economic profit is expanding).

### 7.3 Why Professionals Use It
Eliminates cross-border GAAP/IFRS, asset-age, inflation, and depreciation distortions. **EVA Momentum** is uniquely resistant to gaming: unlike EPS growth (gameable via sub-WACC overinvestment) or ROIC (gameable by starving growth), EVA Momentum rises *if and only if* NPV increases.

### 7.4 When It Works Best & When It Breaks
- **Best:** Global multi-sector comparisons and capital-intensive industrials/materials/energy where asset age and inflation corrupt GAAP ROIC.
- **Breaks:** Heavy data/adjustment friction (naive DIY approximations lose precision); standardized 6%-real fade models systematically under-value enduring digital network monopolies; requires a separate CFROE model for Financials.

---

## 8. Expectations Investing / Reverse-DCF & Market-Implied Growth Screening

### 8.1 Institutional Origin & Primary Sources
- Alfred Rappaport & Michael J. Mauboussin (2001; rev. ed. 2021), *Expectations Investing: Reading Stock Prices for Better Returns* (Columbia Business School Publishing) & [expectationsinvesting.com](https://www.expectationsinvesting.com/).

### 8.2 How It Works (Exact Mechanics & Thresholds)
Inverts the DCF to solve for **Price-Implied Expectations (PIE)**—the exact revenue CAGR ($g^*$), terminal operating margin ($m^*$), or **Market-Implied Competitive Advantage Period (MICAP, $T^*$)** already baked into today's Enterprise Value:
$$\text{Market EV}_0 = \sum_{t=1}^{T} \frac{\text{Sales}_t(g^*) \cdot m^* \cdot (1 - \tau) - \Delta\text{IC}_t}{(1 + \text{WACC})^t} + \frac{\text{NOPAT}_{T+1}}{\text{WACC}(1 + \text{WACC})^T}$$
1. Compare PIE ($g^*, m^*, T^*$) against **Empirical Base Rates** (historical 5Y/10Y real sales growth & margin distributions for firms in the same revenue-size decile and sector).
2. **Expectations Gap Screen:** $\text{Gap} = g_{\text{Base-Rate/Fundamental}} - g^*_{\text{Market-Implied}}$.
   - *Long candidates:* High-moat businesses with $\text{MICAP} < 5\text{–}7\text{ years}$ or negative/sub-GDP market-implied growth.
   - *Short / Avoid candidates:* Market implying top-1%–5% historical tail growth (e.g., $> 25\%\text{–}30\%$ 10Y CAGR on a $\$10\text{B}+$ revenue base).

### 8.3 Why Professionals Use It
Stocks move on **revisions to expectations**, not absolute business quality. Eliminates forward-DCF confirmation bias by forcing analysts to state explicitly *what must be true* to justify today's price before underwriting a position.

### 8.4 When It Works Best & When It Breaks
- **Best:** Post-earnings overreactions, business-model transitions (license $\to$ SaaS), and fundamental L/S idea generation.
- **Breaks:** Multi-variable indeterminacy (different $(g^*, m^*, \text{WACC})$ combos explain the same price); fails on pre-revenue binary real-options (biotech/deep-tech); relying purely on historical base rates misses genuine forward structural disruption (e.g., AI disruption or patent cliffs).

---

## 9. Dividend Growth / Aristocrat / Income Quality Screening

### 9.1 Institutional Origin & Primary Sources
- S&P Dow Jones Indices: *S&P Dividend Aristocrats Indices Methodology* ([methodology PDF](https://www.spglobal.com/spdji/en/documents/methodologies/methodology-sp-dividend-aristocrats-indices.pdf)) & *S&P U.S. Dividend Growers Index Methodology* (VIG benchmark, [spglobal.com/spdji](https://www.spglobal.com/spdji/)).
- Hartford Funds & Ned Davis Research, *"The Power of Dividends"* (S&P 500 cohort studies since 1973); CFA Institute *Equity Valuation* (FCFE Dividend Coverage).

### 9.2 How It Works
- **S&P 500 Dividend Aristocrats:** S&P 500 member + **25 consecutive years** of dividend increases + Float MCap $\ge \$3\text{B}$, ADTV $\ge \$5\text{M}$, 30% max sector cap, equal-weighted.
- **S&P U.S. Dividend Growers (Anti-Sucker-Yield Standard):** **10+ consecutive years** of increases, excludes REITs, and **explicitly excludes the top 25% highest-yielding candidates** (15% retention buffer) to eliminate distressed yield traps.
- **Active Institutional Income-Quality Overlay:**
  - $\text{FCF Payout Ratio} = \frac{\text{Cash Dividends}}{\text{FCF}} < 60\%\text{–}70\%$ (ideal $30\%\text{–}55\%$, i.e., $\text{FCF Coverage} \ge 1.5\text{x}$).
  - $\text{Dividend Yield} + \text{5Y Dividend CAGR} \ge 10\%\text{–}12\%$ (with 5Y CAGR $\ge 5\%\text{–}7\%$).
  - Investment-grade balance sheet ($\text{Net Debt/EBITDA} < 2.5\text{x–}3.0\text{x}$, $\text{ICR} > 6\text{x–}8\text{x}$) + exclusion of top-decile nominal yields with deteriorating momentum.

### 9.3 Why Professionals Use It
Cash dividends cannot be fabricated with accounting accruals; 10–25Y growth streaks enforce capital discipline. Ned Davis Research (1973–present) confirms **Dividend Growers & Initiators** deliver top risk-adjusted returns with lower beta (~0.80–0.88), while **Decile 10 (highest nominal yield)** underperforms due to dividend cuts ("sucker yields").

### 9.4 When It Works Best & When It Breaks
- **Best:** Bear markets, recessions, high-volatility regimes, and stagflation.
- **Breaks:** **"Zombie Aristocrats"** issuing debt for token 1%–2% hikes right before catastrophic cuts (e.g., Walgreens, 3M, VF Corp); misses tax-efficient buyback compounders (solved by **Shareholder Yield**); suffers bond-proxy repricing during sharp real-rate surges.

---

## 10. Sum-of-the-Parts (SOTP), Hidden Asset & Owner-Operator Screening

### 10.1 Institutional Origin & Primary Sources
- Philip G. Berger & Eli Ofek (1995), *"Diversification's Effect on Firm Value,"* *Journal of Financial Economics*, 37(1), 39–65 — [DOI: 10.1016/0304-405X(94)00798-6](https://doi.org/10.1016/0304-405X(94)00798-6) (documented average **13%–15% conglomerate discount**).
- Patrick J. Cusatis, James A. Miles & J. Randall Woolridge (1993), *"Restructuring through Spinoffs: The Stock Market Evidence,"* *Journal of Financial Economics*, 33(3), 293–311 — [DOI: 10.1016/0304-405X(93)90009-Z](https://doi.org/10.1016/0304-405X(93)90009-Z).
- Joel Greenblatt (1997), *You Can Be a Stock Market Genius* (Simon & Schuster).
- Chris Zook & James Allen / Bain & Co. (2016), *The Founder's Mentality* (HBR Press — S&P 500 founder-led firms outperformed 3.1x over 1990–2014); Credit Suisse Research Institute, *The CS Family 1000* recurring global study.

### 10.2 How It Works
- **SOTP Discount:** $\text{Discount} = 1 - \frac{\text{MCap}}{\sum(\text{Segment Metric}_i \times \text{Peer Mult}_i) + \text{After-Tax Equity Stakes} + \text{Hidden Assets} - \text{Net Debt} - \text{Cap. Overhead}}$. Target **$\ge 30\%\text{–}40\%$ discount** *paired with an explicit unlock catalyst* (spinoff, 13D activist, buybacks).
- **Hidden Asset Sub-Screens:**
  1. **Net Cash / MCap ("Cash Box"):** $(\text{Cash \& STI} - \text{Debt}) / \text{MCap} > 50\%\text{–}100\%$ (requires non-burning FCF + governance reform catalyst, e.g., Japan TSE P/B $< 1\text{x}$ push).
  2. **Negative / Discounted Stub:** $\text{Implied Stub EV} = \text{Parent EV} - \text{After-Tax Listed Equity Stakes}$; screen for $\text{Stub EV/Core EBITDA} < 3\text{x–}5\text{x}$ or negative (e.g., Naspers/Tencent, Yahoo/Alibaba).
  3. **Historical-Cost Real Estate:** Owned land/buildings carried at decades-old GAAP historical cost exceeding $50\%\text{–}100\%$ of EV.
- **Owner-Operator Screen:** Founder/CEO/family owns $\ge 10\%\text{–}20\%$ economic equity (or $\ge 10\text{x–}20\text{x}$ annual salary), active stewardship, open-market insider cluster buying, low SBC dilution ($< 1\%\text{–}2\%$/yr), conservative leverage.

### 10.3 Why Professionals Use It & When It Breaks
- **Edge:** Exploits siloed sell-side coverage (analysts ignore multi-segment conglomerates), GAAP historical-cost blind spots, and principal-agent alignment (owner-operators compound on 10-year horizons).
- **Breaks:** Perpetual holding-company value traps with no unlock catalyst; underestimated capital-gains tax leakage & stranded overhead; **bad owner-operators** with dual-class voting control expropriating minority shareholders via related-party tunneling or take-under buyouts.

---
# Part II: Systematic, Factor-Based & Quantitative Index Screening

## 11. Classic Multi-Factor: Fama-French 5-Factor, Carhart, HXZ $q$-Factor & Dimensional Live Execution

### 11.1 Institutional Origin & Primary Sources
- Eugene F. Fama & Kenneth R. French (1992), *"The Cross-Section of Expected Stock Returns,"* *The Journal of Finance*, 47(2), 427–465 — [DOI: 10.1111/j.1540-6261.1992.tb04398.x](https://doi.org/10.1111/j.1540-6261.1992.tb04398.x); (1993), *JFE*, 33(1), 3–56 — [DOI: 10.1016/0304-405X(93)90023-5](https://doi.org/10.1016/0304-405X(93)90023-5); (2015), *"A Five-Factor Asset Pricing Model,"* *JFE*, 116(1), 1–22 — [DOI: 10.1016/j.jfineco.2014.10.010](https://doi.org/10.1016/j.jfineco.2014.10.010).
- Mark M. Carhart (1997), *"On Persistence in Mutual Fund Performance,"* *JF*, 52(1), 57–82.
- Kewei Hou, Chen Xue & Lu Zhang (2015), *"Digesting Anomalies: An Investment Approach,"* *The Review of Financial Studies*, 28(3), 650–705 ($q$-Factor Model: Size, Investment $I/A$, Profitability ROE).
- Official Breakpoints & Data: [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html); Dimensional Fund Advisors (*Expected Profitability*, O'Reilly & Rizova 2013).

### 11.2 How It Works (Exact Mechanics & Street Operationalization)
- **Six-Factor Asset Pricing Regression:**
  $$R_{it} - R_{Ft} = \alpha_i + b_i(R_{Mt} - R_{Ft}) + s_i \text{SMB}_t + h_i \text{HML}_t + r_i \text{RMW}_t + c_i \text{CMA}_t + m_i \text{UMD}_t + e_{it}$$
- **Academic Factor Construction:** Uses **NYSE-only breakpoints** (median market cap for Size; **30th/70th NYSE percentiles** for $B/M$, Operating Profitability $\text{OP} = (\text{Rev} - \text{COGS} - \text{SG\&A} - \text{Interest})/\text{BE}$, Investment $\text{Inv} = \Delta\text{Total Assets}/\text{Total Assets}_{t-2}$, and 12-2 Momentum) so micro-cap NASDAQ stocks do not distort cutoffs. Fundamental factors rebalance annually in **June** (6-month accounting lag); Momentum rebalances **monthly** over months $t-12$ to $t-2$.
- **Live Street Adaptation (Dimensional / Institutional Core Quant):**
  1. **Direct Profitability:** $\text{OP}_{\text{DFA}} = (\text{Operating Income before D\&A} - \text{Interest}) / \text{Book Equity}$ (removes depreciation distortions across industries).
  2. **Continuous Multi-Dimensional Tilts:** Replaces cliff cutoffs with smooth continuous market-cap tilts across Size, Relative Price, and Profitability while excluding small-cap, low-profitability, high-investment "lottery" stocks.
  3. **Daily Flexible Rebalancing & Momentum Trading Delay:** Uses daily cash flows and price bands instead of rigid June reconstitution (avoiding front-running) and deploys Momentum + high securities-lending fees as an *execution delay screen* (delaying buys of sharp losers and delaying sells of strong winners) without paying >100% standalone momentum turnover costs.

### 11.3 Why Professionals Use It & When It Breaks
- **Rationale:** Grounded in the clean-surplus valuation identity and neoclassical $q$-theory (low relative price, high profitability, and disciplined asset growth imply higher expected returns). Jointly targeting Value ($HML$) + Profitability ($RMW$) hedges value's negative quality tilt.
- **Breaks:** Prolonged low-rate growth regimes (2017–2020) crush raw $B/M$ value; naive $SMB$ without a profitability floor buys bleeding micro-cap junk; rigid June $HML$ embeds 6–18 months of stale price lag (negative momentum).

---

## 12. Deep & Composite Value: MSCI Enhanced Value, O'Shaughnessy VC2, AQR Timely Value & Intangible Value

### 12.1 Institutional Origin & Primary Sources
- MSCI Inc., *MSCI Enhanced Value Indexes Methodology* ([msci.com/index-methodology](https://www.msci.com/index-methodology)).
- Clifford S. Asness & Andrea Frazzini (2013), *"The Devil in HML's Details,"* *The Journal of Portfolio Management*, 39(4), 49–68 ([aqr.com/Insights/Datasets](https://www.aqr.com/Insights/Datasets)).
- James P. O'Shaughnessy (2011), *What Works on Wall Street* (4th ed., McGraw-Hill — Value Composite Two).
- David Blitz & Matthias X. Hanauer (2021), *"Resurrecting the Value Premium,"* *JPM*, 47(2), 63–81 (Robeco); Rob Arnott, Campbell Harvey, Vitali Kalesnik & Juhani Linnainmaa (2021), *"Reports of Value's Death May Be Greatly Exaggerated,"* *FAJ*, 77(1), 44–67; Andrea Eisfeldt, Edward Kim & Dimitris Papanikolaou (2022), *"Intangible Value,"* *Critical Finance Review*, 11(2), 299–332.

### 12.2 How It Works (Exact Formulas)
1. **MSCI Enhanced Value Index (Official Sector-Neutral Standard):**
   - Inverts three multiples to yield form: **Forward E/P**, **B/P**, and **CFO/EV** (*excluding CFO/EV for GICS Sector 40 Financials*).
   - Computes parent-universe z-scores, averages them, **re-standardizes within each GICS sector**, winsorizes at **$\pm 3\sigma$**, and maps to a strictly positive **Final Value Score**:
     $$\text{FVS}_i = \begin{cases} 1 + Z_{\text{rel},i}^{\text{win}} & Z \ge 0 \\ (1 - Z_{\text{rel},i}^{\text{win}})^{-1} & Z < 0 \end{cases}$$
   - Weights by $\text{MCap} \times \text{FVS}$ and **rescales sector weights to match Parent Index exactly** (semi-annual rebalance: May & November).
2. **O'Shaughnessy Value Composite Two (VC2):** Equal-weighted average of 0–100 cross-sectional percentile ranks across **6 metrics**: $P/B$, $P/E$, $P/S$, $P/CF$, $\text{EV/EBITDA}$, and **Shareholder Yield** (selects cheapest decile).
3. **AQR Timely Value ("HML Devil", Asness & Frazzini 2013):** Keeps lagged fiscal-year Book Equity (no look-ahead bias) but updates Market Equity to **contemporaneous monthly price** ($\text{BE}_{t-1}/\text{ME}_t$), stripping out accidental negative momentum and adding **$> 300\text{ bps/yr}$** incremental 5-factor alpha.
4. **Intangible-Adjusted Book Equity ($iB/P$, Arnott et al. 2021; Eisfeldt et al. 2022):** Capitalizes expensed R&D (knowledge capital, ~15%–20% annual amortization) and ~30% of SG&A (organization capital) onto GAAP Book Equity so asset-light innovators are no longer misclassified as expensive growth stocks.

### 12.3 Why Professionals Use It & When It Breaks
- **Edge:** Multi-metric composites neutralize single-ratio accounting noise; strict sector neutrality eliminates macro/sector concentration bets (pure $P/B$ concentrates in Financials/Energy/Utilities).
- **Breaks:** Structural value traps (mitigated by Robeco/AQR via distress + earnings-revision + momentum overlays); extended growth bubble melt-ups (1998–2000, 2018–2020).

---

## 13. Systematic Quality: AQR QMJ, Novy-Marx GP/A, MSCI Quality & S&P 500 Quality

### 13.1 Institutional Origin & Primary Sources
- Clifford S. Asness, Andrea Frazzini & Lasse H. Pedersen (2019), *"Quality Minus Junk,"* *Review of Accounting Studies*, 24(1), 34–112.
- Robert Novy-Marx (2013), *"The Other Side of Value: The Gross Profitability Premium,"* *JFE*, 108(1), 1–28 — [DOI: 10.1016/j.jfineco.2013.01.003](https://doi.org/10.1016/j.jfineco.2013.01.003).
- MSCI Inc., *MSCI Quality Indexes Methodology* ([msci.com/index-methodology](https://www.msci.com/index-methodology)); S&P Dow Jones Indices, *S&P Quality Indices Methodology* ([spglobal.com/spdji](https://www.spglobal.com/spdji/en/methodology/article/sp-quality-indices-methodology/)).

### 13.2 How It Works
1. **AQR Quality Minus Junk (QMJ):** Uses cross-sectional **rank-standardized z-scores** $z(x) = (\text{rank}(x) - \mu)/\sigma$ across **16 metrics in 3 pillars**:
   - *Profitability (6):* Gross Profit/Assets (GPOA), ROE, ROA, Cash Flow/Assets (CFOA), Gross Margin, Negative Accruals.
   - *Growth (5):* 5-year prior growth in residual GPOA, ROE, ROA, CFOA, Gross Margin per share.
   - *Safety (5):* Low Beta, Low Debt/Assets, Low Ohlson O-Score, High Altman Z-Score, Low 5Y ROE volatility.
   - Composite: $\text{Quality}_i = z(\text{Profitability}_i + \text{Growth}_i + \text{Safety}_i)$, rebalanced monthly in $2\times 3$ Size/Quality portfolios.
2. **Novy-Marx Gross Profitability ($\text{GP/A}$):**
   $$\text{GP/A} = \frac{\text{Revenues} - \text{COGS}}{\text{Total Assets}}$$
   Top-of-income-statement profitability uncontaminated by expensed R&D/advertising and leverage-invariant via Total Assets denominator. Carries return power rivaling $B/M$ while being **negatively correlated with Value**.
3. **MSCI Quality Index:** Equal-weighted z-score of **ROE**, **$-$(Debt/Equity)**, and **$-$(5Y YoY EPS Growth Std. Dev.)** winsorized at **5th/95th percentiles**, mapped via $(1+Q)$ / $(1-Q)^{-1}$, weighted by $\text{MCap}\times \text{Quality Score}$, 5% issuer cap, 20% turnover buffer (rebalanced May/Nov).
4. **S&P 500 Quality Index:** Equal-weighted z-score of **ROE**, **$-$(Balance-Sheet NOA Accruals Ratio)** (excluded for Financials & Real Estate), and **$-$(Financial Leverage = Debt/Book Equity)**, winsorized at **2.5th/97.5th percentiles** and composite capped at $\pm 4\sigma$; selects top **100** S&P 500 names (80/120 buffer), 5% stock cap, 40% sector cap (rebalanced June/Dec).

### 13.3 Why Professionals Use It & When It Breaks
- **Edge:** Markets systematically underprice profitability persistence and exhibit **flight-to-quality negative beta** in crises, making Quality an ideal positive-carry stabilizer paired with Value.
- **Breaks:** **"Dash-for-Trash" Recoveries** (early post-crash rebounds like 2009 or late 2020 where levered junk surges); **"Quality at Any Price"** (MSCI/S&P Quality contain *zero valuation input*, risking heavy tech/staples valuation crowding and duration drawdowns).

---

## 14. Shareholder Yield & Net Payout Yield Screening

### 14.1 Institutional Origin & Primary Sources
- Jacob Boudoukh, Roni Michaely, Matthew Richardson & Michael R. Roberts (2007), *"On the Importance of Measuring Payout Yield: Implications for Empirical Asset Pricing,"* *JF*, 62(2), 877–915.
- William W. Priest & Lindsay H. McClelland (2007), *Free Cash Flow and Shareholder Yield* (Wiley — Epoch Investment Partners); Meb T. Faber (2013), *Shareholder Yield* (Cambria `SYLD` methodology).

### 14.2 How It Works (Exact 3-Pillar Formula)
$$\text{Shareholder Yield} = \underbrace{\frac{\text{TTM Cash Dividends}}{\text{Market Cap}}}_{\text{Dividend Yield}} + \underbrace{\frac{\text{Share Repurchases} - \text{Equity Issuances}}{\text{Market Cap}}}_{\text{Net Buyback Yield}} + \underbrace{\frac{-\Delta(\text{Short-Term Debt} + \text{Long-Term Debt})}{\text{Market Cap}}}_{\text{Net Debt Paydown Yield}}$$
- **Why All Three Terms Matter:** Subtracting equity issuances eliminates companies whose buybacks merely offset SBC dilution; adding **Net Debt Paydown** defeats debt-financed buyback gaming.
- **Live Institutional Pipeline (e.g., Cambria `SYLD`):** Universe $> \$200\text{M}$ MCap $\to$ isolate **top 20%** Shareholder Yield $\to$ overlay Valuation ($P/CF, P/B, \text{EV/EBITDA}$), FCF Coverage/Leverage caps, and Positive Trend $\to$ ~100 equal-weighted names, rebalanced quarterly.

### 14.3 Why Professionals Use It & When It Breaks
- **Edge:** Post-1982 (SEC Rule 10b-18), buybacks eclipsed cash dividends as the dominant U.S. payout channel; Boudoukh et al. (2007) showed **Net Payout Yield** restores strong predictability lost by raw Dividend Yield and enforces strict FCF agency-cost discipline.
- **Breaks:** Pro-cyclical corporate buyback timing (firms buy heavily at peaks and pause at crisis troughs); misses high-ROIC reinvestment compounders that retain 100% of FCF internally.

---

## 15. Low-Volatility, Betting Against Beta (BAB), IVOL & Minimum-Variance Screening

### 15.1 Institutional Origin & Primary Sources
- Andrea Frazzini & Lasse H. Pedersen (2014), *"Betting against beta,"* *JFE*, 111(1), 1–25.
- Malcolm Baker, Brendan Bradley & Jeffrey Wurgler (2011), *"Benchmarks as Limits to Arbitrage: Understanding the Low-Volatility Anomaly,"* *FAJ*, 67(1), 40–54.
- Andrew Ang, Robert J. Hodrick, Yuhang Xing & Xiaoyan Zhang (2006), *"The Cross-Section of Volatility and Expected Returns,"* *JF*, 61(1), 259–299.
- MSCI Inc., *MSCI Minimum Volatility Indexes Methodology* ([msci.com/index-methodology](https://www.msci.com/index-methodology)); S&P DJI, *S&P Low Volatility Indices Methodology* ([spglobal.com/spdji](https://www.spglobal.com/spdji/en/methodology/article/sp-low-volatility-indices-methodology/)).

### 15.2 How It Works
1. **AQR Betting Against Beta (BAB):** Splits estimation horizons—1Y daily volatility $\hat{\sigma}$ and 5Y overlapping 3-day correlation $\hat{\rho}$—then applies Vasicek Bayesian shrinkage ($\beta_i = 0.6\,\hat{\beta}_i^{TS} + 0.4$). Constructs beta-neutral portfolio levering Low-Beta longs and delevering High-Beta shorts ($r^{\text{BAB}} = \frac{1}{\beta^L}(r^L - r_f) - \frac{1}{\beta^H}(r^H - r_f)$).
2. **Idiosyncratic Volatility (IVOL, Ang et al. 2006):** Std. dev. of trailing 1-month daily FF3 regression residuals; top IVOL quintile severely underperforms (~$-1.06\%$/month spread).
3. **MSCI Minimum Volatility (Covariance Optimization):** Solves $\min_{\mathbf{w}} \mathbf{w}^\top \mathbf{\Sigma} \mathbf{w}$ via Barra Open Optimizer with strict constraints ($0.05\% \le w_i \le 1.5\%$, $\pm 5\%$ GICS sector/country bands, $\pm 0.25\sigma$ non-vol Barra style bounds, 10% one-way turnover cap, semi-annual May/Nov).
4. **S&P 500 Low Volatility (Heuristic Ranking):** Trailing **252-day** daily return volatility $\sigma_i$; selects 100 lowest-vol S&P 500 names weighted by $1/\sigma_i$ with **no sector caps**, rebalanced **quarterly** (Feb/May/Aug/Nov).

### 15.3 Why Professionals Use It & When It Breaks
- **Edge:** Leverage-constrained investors bid up high-beta stocks ("embedded leverage"), flattening the Security Market Line; benchmark tracking-error career risk prevents institutions from arbitraging away retail lottery demand; lower variance drag ($\approx \frac{1}{2}\sigma^2$) boosts geometric compounding.
- **Breaks:** Unconstrained heuristics (S&P Low Vol) drift heavily into Utilities/Staples/REITs, creating **interest-rate duration shocks** (2013, 2022); leveraged BAB suffers during systemic margin/funding squeezes (2008, Mar 2020); lags speculative bull melt-ups. Leading quant shops (e.g., Robeco Conservative Equity) add **Value + Momentum** overlays to avoid crowded expensive defensives.

---

## 16. Asset Growth & Capital Discipline Screening

### 16.1 Institutional Origin & Primary Sources
- Michael J. Cooper, Huseyin Gulen & Michael J. Schill (2008), *"Asset Growth and the Cross-Section of Stock Returns,"* *JF*, 63(4), 1609–1651.
- Sheridan Titman, K. C. John Wei & Feixue Xie (2004), *"Capital Investments and Stock Returns,"* *JFQA*, 39(4), 677–700.
- Fama & French (2015) CMA; Hou, Xue & Zhang (2015) $q$-factor Investment ($I/A$).

### 16.2 How It Works
- **Total Asset Growth ($\text{AG}$):** $\text{AG}_t = (\text{Total Assets}_t / \text{Total Assets}_{t-1}) - 1$. Captures all balance-sheet expansion simultaneously (M&A goodwill, equity/debt issuance, CapEx, WC bloat)—yielding ~13% value-weighted / ~19.5% equal-weighted low-minus-high annual spread (1968–2003).
- **Abnormal Capital Investment ($CI$, Titman et al. 2004):** $CI_t = \frac{\text{CapEx}_t/\text{Sales}_t}{\text{Avg}_{t-3:t-1}(\text{CapEx}/\text{Sales})} - 1$. Highest negative alpha occurs among high-$CI$ firms with abundant cash flow and low debt (peak managerial empire-building).
- **Street Usage:** Deployed primarily as a **mandatory red-flag exclusion filter** (eliminating top-decile serial M&A/asset expanders) or jointly sorted with ROE/ROIC ($q$-theory: *Low Investment + High Profitability*).

### 16.3 Why Professionals Use It & When It Breaks
- **Edge:** Neoclassical $q$-theory (aggressive investment signals low implied cost of capital) + corporate market timing / empire-building agency conflicts.
- **Breaks:** Blindly penalizes genuine high-ROIC secular infrastructure/AI/cloud reinvestment cycles unless conditioned on ROIC; extreme *negative* asset growth ($\text{AG} \ll 0$) can reflect forced fire-sales/distress, requiring a profitability floor.

---

## 17. Statistical Valuation-Regression ("Rich/Cheap" Residual) Screening

### 17.1 Institutional Origin & Primary Sources
- Aswath Damodaran, *Investment Valuation* (3rd ed., Wiley) & [NYU Stern Annual Market Regressions Archive](https://pages.stern.nyu.edu/~adamodar/).
- Jarrod W. Wilcox (1984), *"The P/B-ROE Valuation Model,"* *FAJ*, 40(1), 58–66.
- Matthew Rhodes-Kropf, David T. Robinson & S. Viswanathan (2005), *"Valuation Waves and Merger Activity,"* *JFE*, 77(3), 561–603.
- Söhnke M. Bartram & Mark Grinblatt (2018), *"Agnostic Fundamental Analysis Works,"* *JFE*, 128(1), 125–147.

### 17.2 How It Works
Fits monthly or quarterly cross-sectional OLS / robust WLS regressions (often log-transformed with GICS sector dummies) predicting fair valuation multiples from theoretical DCF drivers:
$$\left(\frac{P}{B}\right)_i = \alpha + \beta_1\,g_i + \beta_2\,\text{Beta}_i + \beta_3\,\text{ROE}_i + \beta_4\,\text{Payout}_i + \varepsilon_i$$
$$\left(\frac{\text{EV}}{\text{Invested Capital}}\right)_i = \alpha + \beta_1\,g_i + \beta_2\,\text{ROIC}_i - \beta_3\,\text{Debt/Cap}_i + \varepsilon_i$$
- **Rich/Cheap Signal:** $\text{Relative Mispricing}_i = (\widehat{M}_i - M_i^{\text{actual}}) / M_i^{\text{actual}}$. Negative residual ($M_i < \widehat{M}_i$) = **Cheap controlling for fundamentals**.
- **Bartram & Grinblatt (2018) "Agnostic" Extension:** Regresses Market Cap on **28 raw accounting statement items** point-in-time each month; sorting on $(\widehat{V}_i - P_i)/P_i$ produced up to ~**10%/yr** global risk-adjusted convergence alpha.

### 17.3 Why Professionals Use It & When It Breaks
- **Edge:** Orthogonalizes Value against Quality, Growth, and Risk—separating "cheap for a reason" (low ROE) from genuinely mispriced QARP outliers while dynamically adapting to current market pricing slopes.
- **Breaks:** **Omitted-Variable Traps** (huge negative residuals often reflect unmodeled patent cliffs, litigation, or fraud); **Multicollinearity** across ROE/growth/margins; **Bubble Blindness** (measures *relative* cheapness against peers—still crashes if the whole sector is in a bubble).

---

## 18. Multi-Factor Integration & Institutional Quantitative Hygiene

### 18.1 Primary Sources
- Shaun Fitzgibbons, Jacques Friedman, Lukasz Pomorski & Laura Serban (2017), *"Long-Only Style Investing: Don't Just Mix, Integrate,"* *The Journal of Investing*, 26(4), 153–164 (AQR).
- Clifford S. Asness, Tobias J. Moskowitz & Lasse H. Pedersen (2013), *"Value and Momentum Everywhere,"* *JF*, 68(3), 929–985.
- MSCI *Diversified Multiple-Factor Indexes Methodology*; FTSE Russell *Global Factor Index Series Ground Rules* ([lseg.com](https://www.lseg.com/en/ftse-russell/indices/factor)).
- Robert Novy-Marx & Mihail Velikov (2016), *"A Taxonomy of Anomalies and Their Trading Costs,"* *RFS*, 29(1), 104–147; Andrea Frazzini, Ronen Israel & Tobias J. Moskowitz (2018), *"Trading Costs,"* AQR Working Paper ($1.7T+ live trade audit).

### 18.2 Signal-Combination Architectures & Production Hygiene Rules
1. **Integrated Scoring vs. Sleeve Mixing:** Fitzgibbons et al. (2017) proved that **integrating factors at the stock level** beats mixing standalone factor sleeves by **~100 bps/yr** and lifts Information Ratio by **~40%** by preventing cross-factor cancellation (Value buying negative-momentum knives while Momentum buys expensive glamour) and netting trades internally.
2. **Three Proven Stock-Level Combination Mechanics:**
   - *Sequential Quantamental Funnel* — e.g., **O'Shaughnessy "Trending Value"**: keep cheapest 10% on VC2 $\to$ rank strictly by **6-Month Momentum** $\to$ equal-weight top 25 annually (simple, transparent, but order-dependent with cutoff cliffs).
   - *Multiplicative Tilt-Tilt (FTSE Russell)*: map each factor z-score via Normal CDF to $S_{i,f} = \Phi(Z_{i,f}) \in (0,1)$, then weight by $W_{F,i} \propto S_{i,V}^n \times S_{i,Q}^p \times S_{i,M}^q \times W_{M,i}$ (order-independent, rewards multi-factor consensus smoothly).
   - *Risk-Model Optimization (MSCI DMF / Hedge Funds)*: $\max_{\mathbf{w}}\; \mathbf{w}^\top \boldsymbol{\alpha} - \frac{\lambda}{2}\mathbf{w}^\top \mathbf{\Sigma}\mathbf{w} - \text{TC}(\Delta\mathbf{w})$ subject to $\pm 5\%$ sector/country bounds, $\pm 0.25\sigma$ non-target style neutrality, and 20% turnover cap.
3. **Mandatory Quantitative Hygiene Checklist:**
   - **Outlier Control:** Winsorize raw ratios at 1st/99th, 2.5th/97.5th, or 5th/95th percentiles, cap composite z-scores at $\pm 3\sigma$, or use **rank-normalization** (AQR QMJ) for fat-tailed distributions.
   - **Neutralization:** Use **GICS sector-neutral** (or 50% sector-neutral / 50% cross-sector hybrid) and **region/country-neutral** z-scores across multi-market universes (e.g., US + HKEX).
   - **Liquidity & Execution Realism:** Enforce 60-day median ADV floors (e.g., $\$5\text{M}\text{–}\$25\text{M}+$), trade-band buffers (MSCI 20% / S&P 80–120), and transaction-cost netting (Value + Momentum correlation of $-0.35$ to $-0.60$ creates massive natural turnover savings).

---

# Part III: Forensic Accounting, Financial Distress, Short-Selling & Governance/ESG Gates

## 19. Earnings Manipulation & Accounting Misstatement Models: Beneish M-Score & Dechow F-Score

### 19.1 Institutional Origin & Primary Sources
- **Beneish M-Score:** Messod D. Beneish (1999), *"The Detection of Earnings Manipulation,"* *FAJ*, 55(5), 24–36 — [DOI: 10.2469/faj.v55.n5.2296](https://doi.org/10.2469/faj.v55.n5.2296); Out-of-sample alpha proof: Beneish, Charles M. C. Lee & D. Craig Nichols (2013), *FAJ*, 69(2), 57–82 — [DOI: 10.2469/faj.v69.n2.1](https://doi.org/10.2469/faj.v69.n2.1).
- **Dechow F-Score:** Patricia M. Dechow, Weili Ge, Chad R. Larson & Richard G. Sloan (2011), *"Predicting Material Accounting Misstatements,"* *Contemporary Accounting Research*, 28(1), 17–82 — [DOI: 10.1111/j.1911-3846.2010.01041.x](https://doi.org/10.1111/j.1911-3846.2010.01041.x) (calibrated on 2,190 SEC AAERs / 676 misstating firms).

### 19.2 How They Work (Exact Equations & Cutoffs)

#### A. Beneish M-Score (8-Variable & 5-Variable Specifications)
$$M = -4.84 + 0.920(\text{DSRI}) + 0.528(\text{GMI}) + 0.404(\text{AQI}) + 0.892(\text{SGI}) + 0.115(\text{DEPI}) - 0.172(\text{SGAI}) + 4.679(\text{TATA}) - 0.327(\text{LVGI})$$
$$M_5 = -6.065 + 0.823(\text{DSRI}) + 0.906(\text{GMI}) + 0.593(\text{AQI}) + 0.717(\text{SGI}) + 0.107(\text{DEPI})$$
- **8 Indices:** $\text{DSRI} = \frac{\text{AR}_t/\text{Sales}_t}{\text{AR}_{t-1}/\text{Sales}_{t-1}}$ (receivables inflation); $\text{GMI} = \frac{\text{GM}_{t-1}}{\text{GM}_t}$ (margin decay); $\text{AQI} = \frac{1-(\text{CA}_t+\text{PP\&E}_t+\text{Sec}_t)/\text{TA}_t}{1-(\text{CA}_{t-1}+\text{PP\&E}_{t-1}+\text{Sec}_{t-1})/\text{TA}_{t-1}}$ (cost capitalization into soft assets); $\text{SGI} = \text{Sales}_t/\text{Sales}_{t-1}$; $\text{DEPI} = \frac{\text{DepRate}_{t-1}}{\text{DepRate}_t}$ (slowing depreciation); $\text{SGAI} = \frac{\text{SG\&A}_t/\text{Sales}_t}{\text{SG\&A}_{t-1}/\text{Sales}_{t-1}}$; $\text{LVGI} = \frac{\text{Leverage}_t}{\text{Leverage}_{t-1}}$; $\text{TATA} = \frac{\text{Income from Cont. Ops}_t - \text{CFO}_t}{\text{TA}_t}$.
- **Cutoffs:** **$M > -1.78$** (standard institutional flag; caught 76% of manipulators at 17.5% FP rate, including Enron in 1998); **$M > -2.22$** (conservative high-recall gate).

#### B. Dechow F-Score (Model 1 — Core Financial Statement Logit)
$$\text{Logit} = -7.893 + 0.790(\text{RSST\_accr}) + 2.518(\Delta\text{REC}) + 1.191(\Delta\text{INV}) + 1.979(\%{\text{Soft Assets}}) + 0.171(\Delta\text{Cash Sales}) - 0.932(\Delta\text{ROA}) + 1.029(\text{Issue})$$
$$P = \frac{e^{\text{Logit}}}{1 + e^{\text{Logit}}}, \qquad \text{F-Score} = \frac{P}{0.0037}$$
where $\%{\text{Soft Assets}} = (\text{TA} - \text{Net PP\&E} - \text{Cash}) / \text{TA}$, $\Delta\text{REC}$ and $\Delta\text{INV}$ are scaled by Average Total Assets, $\Delta\text{Cash Sales}$ is YoY growth in $(\text{Sales} - \Delta\text{AR})$, and $\text{Issue} = 1$ if debt or equity was issued in year $t$.
- **Cutoffs:** **$F > 1.00$** (above-normal risk: 68.6% recall / 36.3% FP); **$F > 1.85$** (substantial risk: 32.6% recall / 10.0% FP); **$F > 2.45$** (high-risk forensic alert: 18.8% recall / 5.0% FP).

### 19.3 Why Professionals Use Them & Where They Break
- **Edge:** Separates direct accounting *footprints* (channel stuffing, soft-asset capitalization, paper accruals) from *incentives* (margin fade, capital issuance, covenant pressure). Beneish, Lee & Nichols (2013) proved flagged stocks underperform out-of-sample even without SEC charges.
- **Breaks:** **Excluded for Financials**; high false positives in **asset-light SaaS / Biotech** (tiny PP&E destabilizes DEPI/AQI and drives `%Soft Assets` to 80%+ alongside frequent equity raises) and in **M&A years** (goodwill/comparability distortion).

---

## 20. Accruals Quality, Balance-Sheet Bloat (NOA) & Cash Conversion

### 20.1 Primary Sources
- Richard G. Sloan (1996), *"Do Stock Prices Fully Reflect Information in Accruals and Cash Flows about Future Earnings?"* *The Accounting Review*, 71(3), 289–316 — [JSTOR 248290](https://www.jstor.org/stable/248290).
- Scott A. Richardson, Richard G. Sloan, Mark T. Soliman & İrem Tuna (2005), *"Accrual reliability, earnings persistence and stock prices,"* *JAE*, 39(3), 437–485 — [DOI: 10.1016/j.jacceco.2005.04.005](https://doi.org/10.1016/j.jacceco.2005.04.005).
- David Hirshleifer, Kewei Hou, Siew Hong Teoh & Yinglei Zhang (2004), *"Do investors overvalue firms with bloated balance sheets?"* *JAE*, 38(1–3), 297–331 — [DOI: 10.1016/j.jacceco.2004.10.002](https://doi.org/10.1016/j.jacceco.2004.10.002).
- CFA Institute Level II Curriculum (*Evaluating Quality of Financial Reports*).

### 20.2 How It Works (Exact Metrics & Cutoffs)
1. **Sloan Working-Capital Accruals:** $\frac{(\Delta\text{CA} - \Delta\text{Cash}) - (\Delta\text{CL} - \Delta\text{STD} - \Delta\text{TP}) - \text{Dep}}{\text{Avg Total Assets}}$ (CF-statement check avoiding M&A distortion: $(\text{NI} - \text{CFO}) / \text{Avg TA}$).
2. **RSST Comprehensive Accruals:** $(\Delta\text{WC} + \Delta\text{NCO} + \Delta\text{FIN}) / \text{Avg TA}$ — flags unreliable non-current operating accruals ($\Delta\text{NCO}$) alongside working capital.
3. **Hirshleifer Net Operating Assets (NOA) Bloat:**
   $$\text{NOA} = (\text{TA} - \text{Cash \& STI}) - (\text{TL} - \text{Total Debt}), \qquad \text{Scaled NOA}_t = \frac{\text{NOA}_t}{\text{Total Assets}_{t-1}}$$
   - Measures the **multi-year cumulative gap** between accounting profits and free cash flows. Cutoff: top decile cross-sectionally (typically $> 0.85\text{–}1.00+$ and rising over 3+ years).
4. **CFA Accruals & Cash Conversion:**
   $$\text{CFA Accruals}_{\text{CF}} = \frac{\text{NI} - (\text{CFO} + \text{CFI})}{\text{Avg NOA}} \quad (\text{Red flag } > +10\%\text{–}15\%)$$
   $$\text{Operating Cash Conversion} = \frac{\text{CFO}}{\text{NI}} \ge 1.0\text{x}, \qquad \text{FCF Conversion} = \frac{\text{FCF}}{\text{NI}} \ge 0.80\text{x}$$
   *(Red flag: persistent 3–5Y $\text{CFO}/\text{NI} < 0.70\text{x–}0.80\text{x}$.)*

### 20.3 Why Professionals Use It & Where It Breaks
- **Edge:** Cash earnings persist while accrual earnings mean-revert; NOA accumulates multi-year aggressive capitalization and overpriced M&A into one inescapable bloat metric.
- **Breaks:** **Excluded for Financials & REITs**; **Negative-NOA champions** (SaaS with deferred revenue, Walmart/Amazon) blow up the CFA `Avg NOA` denominator—always swap to `Total Assets` denominator; **CFO manipulation loopholes** (receivable factoring, stretching payables, massive SBC add-backs) must be audited by checking `FCF - SBC` alongside `CFO`.

---

## 21. Montier C-Score & Howard Schilit's *Financial Shenanigans* Mapping

### 21.1 Primary Sources
- James Montier (June 2008), *"Cooking the Books, or, More Sailing Under the Black Flag,"* Société Générale Cross Asset Research; reprinted in *Value Investing* (Wiley, 2009).
- Howard M. Schilit, Jeremy Perler & Yoni Engelhart (2018), *Financial Shenanigans* (4th ed., McGraw-Hill).

### 21.2 How It Works (Montier's 6 Binary Flags)
Awards `+1` per triggered flag (0–6 scale):
1. Growing divergence between Net Income and CFO ($\text{NI} - \text{CFO}$ widening)
2. Rising Days Sales Outstanding ($\text{DSO}_t > \text{DSO}_{t-1}$)
3. Rising Days Inventory Outstanding ($\text{DIO}_t > \text{DIO}_{t-1}$)
4. Rising **Other Current Assets / Revenues** (catches CFOs hiding bad receivables/costs in catch-all prepaid lines)
5. Falling **Depreciation / Gross PP&E** (stretching asset useful lives)
6. **Total Asset Growth $> 10\%$** (serial M&A / balance-sheet bloat)

- **Cutoffs & Alpha (Montier 1993–2007):** Standalone **`C-Score ≥ 5`** underperformed the market by ~8%/yr (US) and ~5%/yr (Europe); paired with **`Price/Sales > 2.0x`**, it produced **$-4\%$/yr absolute returns**—a classic transparent short screen.
- **Schilit Forensic Mapping:** Analysts map screen alerts directly to Schilit's **7 Earnings Manipulation Shenanigans** (premature/bogus revenue, one-time gains, deferred expenses, hidden liabilities, cookie-jar/big-bath reserves), **3 Cash Flow Shenanigans** (financing inflows in CFO, opex shifted to CFI, factoring/stretching payables), **2 Key Metric Shenanigans** (misleading Non-GAAP/KPIs), and **Acquisition Accounting Shenanigans** (paying for acquired working capital in CFI while collecting it into CFO).
- **Limitations:** Excluded for Financials; zero inventory caps SaaS at 5; lacks materiality deadbands (add 2%–5% buffers on DSO/DIO ticks to cut noise).

---

## 22. Solvency & Bankruptcy Risk Screens: Altman, Ohlson, Merton DD & Campbell-Hilscher-Szilagyi (CHS)

### 22.1 Primary Sources
- Edward I. Altman (1968), *JF*, 23(4), 589–609 — [DOI: 10.1111/j.1540-6261.1968.tb00843.x](https://doi.org/10.1111/j.1540-6261.1968.tb00843.x); Altman (1983), *Corporate Financial Distress*; Altman, Hartzell & Peck (1995), Salomon Brothers EM Z'' Model.
- James A. Ohlson (1980), *"Financial Ratios and the Probabilistic Prediction of Bankruptcy,"* *JAR*, 18(1), 109–131 — [DOI: 10.2307/2490395](https://doi.org/10.2307/2490395).
- Robert C. Merton (1974), *JF*, 29(2), 449–470 — [DOI: 10.1111/j.1540-6261.1974.tb03058.x](https://doi.org/10.1111/j.1540-6261.1974.tb03058.x); Peter Crosbie & Jeff Bohn (2003), Moody's KMV EDF; Sreedhar T. Bharath & Tyler Shumway (2008), *"Forecasting Default with the Merton Distance to Default Model,"* *RFS*, 21(3), 1339–1369 — [DOI: 10.1093/rfs/hhn044](https://doi.org/10.1093/rfs/hhn044).
- John Y. Campbell, Jens Hilscher & Jan Szilagyi (2008), *"In Search of Distress Risk,"* *JF*, 63(6), 2899–2939 — [DOI: 10.1111/j.1540-6261.2008.01416.x](https://doi.org/10.1111/j.1540-6261.2008.01416.x).

### 22.2 Exact Specifications & Cutoffs

1. **Altman Z / Z' / Z'' Family** ($X_1=\text{WC}/\text{TA}$, $X_2=\text{RE}/\text{TA}$, $X_3=\text{EBIT}/\text{TA}$, $X_4=\text{Equity}/\text{TL}$, $X_5=\text{Sales}/\text{TA}$):
   - **Public Mfg ($Z$):** $1.2X_1 + 1.4X_2 + 3.3X_3 + 0.6X_4^{\text{mkt}} + 1.0X_5$ | Safe $> 2.99$, Grey $1.81\text{–}2.99$, **Distress $< 1.81$**.
   - **Non-Mfg ($Z''$):** $6.56X_1 + 3.26X_2 + 6.72X_3 + 1.05X_4^{\text{book}}$ | Safe $> 2.60$, Grey $1.10\text{–}2.60$, **Distress $< 1.10$** *(EM variant adds $+3.25$; Distress $< 4.35$)*.
   - *Breaks:* Excludes Financials; penalizes negative-WC cash machines (Walmart, Amazon, SaaS) and buyback-driven negative book equity; static quarterly lag.
2. **Ohlson O-Score (9-Variable Logit):**
   $$O = -1.32 - 0.407\ln(\text{TA}/\text{GNP}) + 6.03(\text{TL}/\text{TA}) - 1.43(\text{WC}/\text{TA}) + 0.0757(\text{CL}/\text{CA}) - 1.72(X) - 2.37(\text{NI}/\text{TA}) - 1.83(\text{FFO}/\text{TL}) + 0.285(Y) - 0.521(\text{CHIN})$$
   $P = e^O / (1 + e^O)$. Cutoffs: **$P > 0.50$** (standard high-distress flag) or **$P > 0.038$** (Ohlson's empirical error-minimizing cutoff). Excludes Financials, Utilities, and Transport; watch GNP deflator rebasing (1968=100) and buyback-induced negative equity.
3. **Merton Distance-to-Default (DD) & Bharath-Shumway (2008) Closed-Form "Naive DD":**
   Models equity as a call option on assets ($V$) struck at Moody's KMV Default Point **$D = \text{STD} + 0.5 \times \text{LTD}$**. Bharath & Shumway proved closed-form **Naive DD** matches/beats iterative Black-Scholes:
   $$V_{\text{naive}} = E + D, \qquad \sigma_{A,\text{naive}} = \frac{E}{E+D}\sigma_E + \frac{D}{E+D}(0.05 + 0.25\sigma_E)$$
   $$\text{DD} = \frac{\ln(V/D) + (\mu - \frac{1}{2}\sigma_A^2)T}{\sigma_A\sqrt{T}} \qquad (\mu \approx r_{i,t-1},\; T = 1\text{ yr})$$
   - **Cutoff:** **$\text{DD} < 1.5\text{–}2.0$** or **1Y EDF $> 2\%\text{–}5\%$**.
   - **Why Market-Implied Beats Accounting Ratios:** Ingests daily equity prices and volatility, flagging impending implosions (Enron, Lehman, SVB) **months before** stale quarterly accounting ratios deteriorate.
4. **Campbell, Hilscher & Szilagyi (2008) CHS 12-Month Hybrid Failure Hazard:**
   Uses **Market-Valued Total Assets** ($\text{MTA} = \text{ME} + \text{TL}$) combining accounting fundamentals with market distress:
   $$\text{CHS}_{12\text{m}} = -9.164 - 20.264(\text{NIMTAAVG}) + 1.416(\text{TLMTA}) - 7.129(\text{EXRETAVG}) + 1.411(\text{SIGMA}) - 0.045(\text{RSIZE}) - 2.132(\text{CASHMTA}) + 0.075(\text{MB}) - 0.058(\text{PRICE})$$
   - **Institutional Gold Standard:** Outperforms pure Altman, Ohlson, and Merton DD. Crucially, Campbell et al. solved the **Distress Risk Puzzle**: top-decile CHS distress stocks do *not* earn a risk premium—they earn strongly **negative alpha** with high beta. Hard-excluding the top 5%–10% CHS failure tier substantially boosts Value and Small-Cap Sharpe ratios.

---

## 23. Balance-Sheet Fragility, Refinancing Walls, BIS Zombies, SBC Dilution & Non-GAAP Spreads

### 23.1 Primary Sources
- S&P Global Ratings, *Corporate Methodology* ([spglobal.com/ratings](https://www.spglobal.com/ratings)); Ryan Banerjee & Boris Hofmann (2018 / 2020), *BIS Quarterly Review* & *BIS Working Papers No. 882* ([bis.org/publ/work882.htm](https://www.bis.org/publ/work882.htm)).
- Michael J. Mauboussin & Dan Callahan (2023), *"Stock-Based Compensation: Unpacking the Issues,"* Morgan Stanley Counterpoint Global; Dirk E. Black et al. (2018), *"Non-GAAP reporting,"* *JBFA*, 45(3–4), 259–294 — [DOI: 10.1111/jbfa.12298](https://doi.org/10.1111/jbfa.12298).

### 23.2 Exact Institutional Red-Flag Cutoffs
- **Interest Coverage / BIS Zombie:** Warning $\text{EBIT/Int} < 2.0\text{x}$; Distress $< 1.5\text{x}$; **BIS Zombie** $= \text{ICR} < 1.0\text{x}$ for **3 consecutive years** (firm age $\ge 10$ yrs).
- **Leverage (S&P Benchmarks):** Aggressive Debt/EBITDA $3.5\text{x–}4.5\text{x}$ (FFO/Debt $15\%\text{–}25\%$); Highly Leveraged $\ge 4.5\text{x}$ (FFO/Debt $\le 15\%$). *(Raise tolerance for regulated Utilities/REITs to $5.5\text{x–}6.5\text{x}$; use mid-cycle normalized EBITDA for commodities/cyclicals.)*
- **Debt Maturity Wall & Floating-Rate Cliff:** $> 30\%\text{–}40\%$ of total debt maturing within **24 months**, OR $\text{Debt Due} \le 12\text{m} > \text{Cash} + \text{Undrawn Revolver}$, OR unhedged floating debt $> 40\%\text{–}50\%$ with $\text{ICR} < 2.5\text{x}$.
- **Goodwill / Roll-Up Bloat:** $(\text{Goodwill} + \text{Intangibles}) / \text{Equity} > 100\%$ OR $\text{Goodwill}/\text{TA} > 35\%\text{–}40\%$ with declining ROIC or $P/B < 1.0\text{x}$.
- **Working Capital Divergence:** $\Delta\text{AR}\% > \Delta\text{Sales}\% + 500\text{ bps}$ (DSO $+10\text{–}15\text{ days}$ YoY), $\Delta\text{Inv}\% > \Delta\text{Sales}\% + 500\text{ bps}$, or DPO jumping $+15\text{–}20\text{ days}$ while margins contract.
- **SBC & Real Share Dilution (Critical for Tech/SaaS):** $\text{SBC/Revenue} > 10\%\text{–}15\%$, $\text{FCF} - \text{SBC} < 0$ ("phantom FCF"), or annual diluted share count growth $> 3\%\text{–}5\%$/yr.
- **GAAP vs. Non-GAAP EPS Spread:** $\frac{\text{Non-GAAP} - \text{GAAP}}{|\text{Non-GAAP}|} > 25\%\text{–}30\%$ persistently for $\ge 3$ years, or positive Non-GAAP alongside negative GAAP for $\ge 2$ years.

---

## 24. Dedicated Short-Selling Archetypes & Squeeze/Crowding Risk Overlays

### 24.1 Primary Sources
- Patricia M. Dechow, Amy P. Hutton, Lisa Meulbroek & Richard G. Sloan (2001), *"Short-sellers, fundamental analysis, and stock returns,"* *JFE*, 61(1), 77–106 — [DOI: 10.1016/S0304-405X(01)00056-3](https://doi.org/10.1016/S0304-405X(01)00056-3).
- Gene D'Avolio (2002), *"The market for borrowing stock,"* *JFE*, 66(2–3), 271–306 — [DOI: 10.1016/S0304-405X(02)00206-4](https://doi.org/10.1016/S0304-405X(02)00206-4).
- Messod D. Beneish, Charles M. C. Lee & D. Craig Nichols (2015), *"In short supply: Short-sellers and stock returns,"* *JAE*, 60(2–3), 33–57 — [DOI: 10.1016/j.jacceco.2015.08.001](https://doi.org/10.1016/j.jacceco.2015.08.001).
- Kathryn F. Staley (1997), *The Art of Short Selling* (Wiley); Jim Chanos (Kynikos Associates) four-bucket short taxonomy; S3 Partners / Ortex crowding analytics.

### 24.2 Four Institutional Alpha-Short Archetypes (Never Short Valuation Alone)
1. **"Melting Ice Cubes" (Secular Decline):** 3Y organic revenue contraction + multi-year gross margin decay + $\text{ROIC} < \text{WACC}$ + debt-funded dividends/buybacks masking collapse.
2. **Aggressive Accounting + Deteriorating Fundamentals + Rich Multiple:** (`Beneish M > -1.78` OR `Dechow F > 1.85` OR `Montier C ≥ 5`) + weak cash conversion (`CFO/NI < 0.70`) + rich `P/S > 2x` / `EV/Sales > 3x`.
3. **Debt-Fueled Serial Acquirer / Roll-Up Unwinds:** `Asset Growth > 20%–30%` + `Goodwill/Equity > 100%` + `Net Debt/EBITDA > 4x` + `GAAP/Non-GAAP spread > 30%` + opaque organic growth (e.g., Valeant, Tyco).
4. **"Cash Incinerators" (Promotional Cash-Burn + Dilution):** `FCF Margin < -20%` + `Cash Runway < 12–18 mos` + `Share Count Growth > 10%/yr` (active ATM/convertible death spiral) + heavy insider selling.

### 24.3 Mandatory Short Crowding & Squeeze-Risk Overlay
- **Short Interest % Float:** Safe $< 5\%\text{–}8\%$; **Danger $> 15\%\text{–}20\%+$**.
- **Days to Cover ($\text{SI} / \text{30d ADTV}$):** Safe $< 3\text{ days}$; **Danger $> 5\text{–}10+\text{ days}$**.
- **Cost to Borrow (CTB):** General Collateral $< 1\%$; Special $> 5\%\text{–}10\%$; **Extreme $> 20\%\text{–}50\%+$** (severe carry bleed).
- **Lending Utilization ($\text{On Loan}/\text{Lendable}$):** **Danger $> 90\%$**; critical recall/buy-in risk at **$98\%\text{–}100\%$**.
- *Paradox (D'Avolio 2002; Beneish et al. 2015):* "Special" high-fee stocks earn the worst gross future returns (shorts are fundamentally right), yet recalls, negative carry, and retail/gamma squeezes make unconstrained sizing lethal (cap single shorts at 0.5%–2% NAV or substitute put spreads).

---

## 25. Audit Integrity, Corporate Governance & ESG Exclusion Gates

### 25.1 Primary Sources
- PCAOB Auditing Standards [AS 2201](https://pcaobus.org/oversight/standards/auditing-standards/details/AS2201) (SOX 404 ICFR) & [AS 2415](https://pcaobus.org/oversight/standards/auditing-standards/details/AS2415) (Going Concern); Jeffrey Doyle, Weili Ge & Sarah McVay (2007), *TAR*, 82(5), 1141–1170; J. Scott Whisenant et al. (2003), *Auditing*, 22(1), 181–194; Mark Kohlbeck & Brian Mayhew (2010), *JAPP*, 29(2), 115–137 (RPTs).
- Paul Gompers, Joy Ishii & Andrew Metrick (2003, *QJE* G-Index; 2010, *RFS* Dual-Class Wedge); Lucian Bebchuk, Alma Cohen & Allen Ferrell (2009), *"What Matters in Corporate Governance?"* *RFS*, 22(2), 783–827 (6-factor **E-Index**).
- MSCI ESG Controversies & Global Norms ([msci.com](https://www.msci.com/our-solutions/esg-investing/esg-ratings)); Morningstar Sustainalytics ESG Risk & Controversy Ratings ([sustainalytics.com](https://www.sustainalytics.com/esg-data)).

### 25.2 Operational Exclusion Rules & Pitfalls
- **Hard Financial-Integrity Kill-Switches:** Going Concern opinion (AS 2415); entity-level unremediated **SOX 404 Material Weaknesses** ($\ge 2$ yrs); mid-year **auditor resignation** / Big 4 $\to$ tiny regional downgrade / **Form 8-K Item 4.01 & Reg S-K Item 304 "disagreements"**; repeated Form NT late filings; conflict-prone **Related-Party Transactions** ($> 5\%$ revenue/COGS or insider loans/circular JVs).
- **Governance Discounting (Not Blind Exclusion):** **Bebchuk E-Index $\ge 4$** (staggered board, poison pill, golden parachute, supermajority charter/merger, bylaw limits), widening dual-class `Voting % - Cash-Flow %` wedge, or NYSE/Nasdaq "Controlled Company" opt-outs. *Caveat:* Elite founder-led compounders (Alphabet, Meta, Berkshire) carry dual-class structures—apply as a **governance sizing/valuation haircut** unless paired with RPT tunneling or accounting flags.
- **ESG Norms & Values Exclusions:** **MSCI Red Flag (`0` / UNGC Fail)** or **Sustainalytics Category 5 / Risk Score `40+` (Severe)**; norms-based breaches (UNGC/OECD/ILO) or values-based revenue caps (0% controversial weapons, $> 5\%$ tobacco, $> 5\%\text{–}10\%$ thermal coal/oil sands). *Caveat:* ESG ratings lag scandals (e.g., Wirecard) and suffer ~0.5–0.6 inter-rater correlation ("aggregate confusion").

---
# Part IV: Momentum, Estimate Revisions & Techno-Fundamental Breakout Screening

## 26. Earnings Estimate Revisions, SUE & Post-Earnings Announcement Drift (PEAD)

### 26.1 Institutional Origin & Primary Sources
- Ray Ball & Philip Brown (1968), *"An Empirical Evaluation of Accounting Income Numbers,"* *JAR*, 6(2), 159–178 — [DOI: 10.2307/2490232](https://doi.org/10.2307/2490232).
- George Foster, Chris Olsen & Terry Shevlin (1984), *"Earnings Releases, Anomalies, and the Behavior of Security Returns,"* *TAR*, 59(4), 574–603 — [JSTOR 247321](https://www.jstor.org/stable/247321).
- Victor L. Bernard & Jacob K. Thomas (1989), *"Post-Earnings-Announcement Drift,"* *JAR*, 27 (Suppl.), 1–36 — [DOI: 10.2307/2491062](https://doi.org/10.2307/2491062).
- Louis K. C. Chan, Narasimhan Jegadeesh & Josef Lakonishok (1996), *"Momentum Strategies,"* *JF*, 51(5), 1681–1713 — [DOI: 10.1111/j.1540-6261.1996.tb05222.x](https://doi.org/10.1111/j.1540-6261.1996.tb05222.x).
- Institutional Implementations: LSEG StarMine Analyst Revisions Model (ARM), FactSet Estimate Revisions, S&P Global Market Intelligence ClariFI.

### 26.2 How It Works (Exact Formulas & Signals)
1. **Standardized Unexpected Earnings (SUE — Time-Series & Consensus Variants):**
   $$\text{SUE}_{i,q} = \frac{\text{EPS}_{i,q} - \text{EPS}_{i,q-4}}{\sigma_{8q}(\text{EPS}_{i,q} - \text{EPS}_{i,q-4})}, \qquad \text{SUE}^{\text{IBES}}_{i,q} = \frac{\text{Actual EPS}_{i,q} - \text{Consensus Mean}_{i,q}}{\sigma(\text{Estimates}_{i,q}) \text{ or } P_{i,t-1}}$$
2. **Sell-Side Estimate Revision Breadth (1M & 3M across FY1 & FY2 EPS, EBITDA, Revenue):**
   $$\text{Revision Breadth}_{i,w} = \frac{N^{\text{Up}}_{i,w} - N^{\text{Down}}_{i,w}}{N^{\text{Total Estimates}}_{i,w}} \times 100, \qquad \text{RevMag}_{i,w} = \frac{\Delta \text{Consensus}_{i,w}}{|\text{Consensus}_{i,t-w}| \text{ or } P_{i,t-w}}$$
   *(Require $\ge 5$ covering analysts to avoid single-analyst denominator noise.)*
3. **"Beat-and-Raise" Fundamental Screen:** Quarterly EPS Beat ($> +2\%\text{–}5\%$) **+** Revenue Beat ($> +1\%\text{–}2\%$) **+** Raised Management Guidance above consensus **+** FY1 & FY2 Revision Breadth $> +20\%\text{–}30\%$ within 30 days post-print.

### 26.3 Why Professionals Use It & When It Breaks
- **Edge (Crown Jewel of Multi-Manager Pods — Citadel, Millennium, Point72):** Sell-side analysts anchor and revise incrementally due to career risk, generating serial autocorrelation in quarterly surprises over lags $q+1$ to $q+3$ (Bernard & Thomas 1989). Delivers high Sharpe, rapid catalyst realization, and lower market-beta crash risk than raw price momentum.
- **Breaks:** **Peak-cycle macro turning points** (analysts revise upward right up to the cliff); **pod-shop crowding unwinds** during de-grossing; **low-quality EPS revisions** driven by buybacks/tax cuts while Revenue & EBIT revisions remain flat.

---

## 27. Institutional Price Momentum, Residual Momentum, "Frog in the Pan" & Crash Scaling

### 27.1 Primary Sources
- Narasimhan Jegadeesh & Sheridan Titman (1993), *"Returns to Buying Winners and Selling Losers,"* *JF*, 48(1), 65–91 — [DOI: 10.1111/j.1540-6261.1993.tb04702.x](https://doi.org/10.1111/j.1540-6261.1993.tb04702.x).
- Thomas J. George & Chuan-Yang Hwang (2004), *"The 52-Week High and Momentum Investing,"* *JF*, 59(5), 2145–2176 — [DOI: 10.1111/j.1540-6261.2004.00705.x](https://doi.org/10.1111/j.1540-6261.2004.00705.x).
- David Blitz, Joop Huij & Martin Martens (2011), *"Residual Momentum,"* *Journal of Empirical Finance*, 18(3), 506–521 — [DOI: 10.1016/j.jempfin.2011.01.003](https://doi.org/10.1016/j.jempfin.2011.01.003).
- Zhi Da, Umit G. Gurun & Mitch Warachka (2014), *"Frog in the Pan: Continuous Information and Momentum,"* *RFS*, 27(7), 2171–2218 — [DOI: 10.1093/rfs/hhu003](https://doi.org/10.1093/rfs/hhu003).
- Kent Daniel & Tobias J. Moskowitz (2016), *"Momentum Crashes,"* *JFE*, 122(2), 221–247 — [DOI: 10.1016/j.jfineco.2015.12.003](https://doi.org/10.1016/j.jfineco.2015.12.003).

### 27.2 How It Works (Upgrading Naive Price Momentum to Institutional Standards)
1. **Standard 12-1 Momentum:** $\text{MOM}_{12\text{-}1} = \frac{P_{t-1\text{m}}}{P_{t-12\text{m}}} - 1$ (skips final month to avoid 1-month microstructure reversal).
2. **Residual (Idiosyncratic) Momentum (Blitz, Huij & Martens 2011):** Regress stock returns over rolling 36M against FF3 (or Barra style + industry factors), then score standardized 12-1 residuals:
   $$\text{ResMOM}_{i,t} = \frac{\sum_{k=2}^{12}\hat{\varepsilon}_{i,t-k}}{\sigma(\hat{\varepsilon}_{i,t-12:t-2})}$$
   *Why superior:* Strips out hidden time-varying market-beta and sector-rotation bets, roughly **doubling** risk-adjusted Sharpe vs. raw momentum.
3. **"Frog in the Pan" Information Discreteness (Da, Gurun & Warachka 2014):**
   $$\text{ID}_{i,t} = \text{sign}(\text{PRET}_{12\text{-}1}) \times (\%\text{neg days} - \%\text{pos days})$$
   Among top-quintile winners, buy **most negative ID** (smooth, continuous daily drift — underreacted to) and avoid positive ID (1–2 day discrete news/M&A spikes).
4. **52-Week High Proximity (George & Hwang 2004):** $P_t / \max_{252\text{d}} P \in (0, 1]$ — captures investor cognitive anchoring near 52-week highs.
5. **Dynamic Crash Scaling (Daniel & Moskowitz 2016):** After bear markets, raw momentum goes short high-beta distressed losers (call options on recovery); violent market rebounds (1932, Mar–May 2009, Nov 2020) trigger $-40\%$ to $-70\%$ crashes. Scaling exposure dynamically by conditional mean/variance ($\propto \hat{\mu}_t / \hat{\sigma}_t^2$) or switching to Residual Momentum largely neutralizes crash skewness.

---

## 28. Techno-Fundamental Growth Breakout Screens: CAN SLIM & Minervini SEPA / VCP

### 28.1 Primary Sources
- William J. O'Neil (2009; orig. 1988), *How to Make Money in Stocks* (4th ed., McGraw-Hill — CAN SLIM / William O'Neil + Co. Institutional WONDA).
- Mark Minervini (2013), *Trade Like a Stock Market Wizard* & (2017) *Think & Trade Like a Champion* (McGraw-Hill — SEPA, Stage 2 Trend Template & VCP); Stan Weinstein (1988) Stage Analysis.

### 28.2 Exact Screening Rules
- **O'Neil CAN SLIM:**
  - **C**urrent Quarterly EPS $\ge +25\%\text{–}50\%$ YoY (ideally sequentially accelerating) + Revenue $\ge +25\%$;
  - **A**nnual EPS CAGR $\ge 25\%$ (3–5Y) + **ROE $\ge 17\%$**;
  - **N**ew product/management catalyst + breakout to new 52-week highs from a proper base;
  - **S**upply/Demand: tight float/buybacks + breakout volume $\ge +40\%\text{–}50\%$ above 50-day ADV;
  - **L**eader: weighted 12M **Relative Strength Rating $\ge 80$** (40% most recent quarter, 20% each prior 3Q) in a top industry group;
  - **I**nstitutional Sponsorship: rising count of quality fund holders without extreme overcrowding;
  - **M**arket Direction: long breakouts only in confirmed index uptrends.
- **Minervini Stage 2 Trend Template (All 8 Must Pass Simultaneously):**
  1. $P > \text{SMA}_{150}$ and $P > \text{SMA}_{200}$; 2. $\text{SMA}_{150} > \text{SMA}_{200}$; 3. $\text{SMA}_{200}$ rising $\ge 1\text{ month}$ (ideally 4–5M+); 4. $\text{SMA}_{50} > \text{SMA}_{150}$ and $> \text{SMA}_{200}$; 5. $P > \text{SMA}_{50}$; 6. $P \ge 1.30 \times \text{52W Low}$; 7. $P \ge 0.75 \times \text{52W High}$; 8. Relative Strength $\ge 70$ (leaders $\ge 90$).
- **Volatility Contraction Pattern (VCP):** 2–4 successive base contractions each roughly halving in depth (e.g., $-20\% \to -10\% \to -5\% \to -2\%$) with drying volume on the right side, followed by a $+40\%\text{–}50\%$ volume breakout above the tightest pivot (stop-loss 5%–8% below pivot).
- **Institutional Role & Failure Modes:** Deployed as a **timing/capital-efficiency overlay** on fundamental screens to avoid sitting in dead-money Stage 1 bases or catching falling Stage 4 knives. Breaks in choppy high-rate markets (high breakout failure / HFT stop-run sweeps) and late-stage (4th/5th) climactic bases.

---

# Part V: Event-Driven, Smart-Money, Positioning, Macro & Alt-Data / NLP Screening

## 29. Event-Driven, Catalyst & Special Situations Screens

### 29.1 Primary Sources
- Joel Greenblatt (1997), *You Can Be a Stock Market Genius*; Cusatis, Miles & Woolridge (1993, *JFE*, [DOI: 10.1016/0304-405X(93)90009-Z](https://doi.org/10.1016/0304-405X(93)90009-Z)); Allan Eberhart, Edward Altman & Reena Aggarwal (1999, *JF*, [DOI: 10.1111/0022-1082.00169](https://doi.org/10.1111/0022-1082.00169)); Mark Mitchell & Todd Pulvino (2001, *JF*, [DOI: 10.1111/0022-1082.00401](https://doi.org/10.1111/0022-1082.00401)); Alon Brav et al. (2008, *JF*, [DOI: 10.1111/j.1540-6261.2008.01373.x](https://doi.org/10.1111/j.1540-6261.2008.01373.x)); David Ikenberry, Josef Lakonishok & Theo Vermaelen (1995, *JFE*, [DOI: 10.1016/0304-405X(95)00826-Z](https://doi.org/10.1016/0304-405X(95)00826-Z)).
- Regulatory & Index Primary Rules: **SEC Final Rule 33-11253** ([sec.gov](https://www.sec.gov/rules/final/2023/33-11253.pdf)); S&P DJI *S&P U.S. Indices Methodology* ([spglobal.com](https://www.spglobal.com/spdji/en/documents/methodologies/methodology-sp-us-indices.pdf)); FTSE Russell *Semi-Annual Reconstitution (2026)* ([lseg.com](https://www.lseg.com/en/ftse-russell/russell-reconstitution)).

### 29.2 Core Catalyst Screens, Edges & Traps
| Event Screen | Mechanics / Trigger | Structural Edge | Primary Trap |
| :--- | :--- | :--- | :--- |
| **Spin-Offs (Form 10)** | S&P 500 parent spins off small/off-sector/no-dividend SpinCo ($<10\%\text{–}20\%$ parent cap); enter days $+5$ to $+30$ post-distribution after forced selling | Non-economic index/mandate dumping + fresh management equity incentives (+25% 3Y SpinCo excess return, Cusatis et al.) | "Garbage-barge" spin-offs loaded with parent debt or legacy asbestos/environmental liabilities |
| **Post-Bankruptcy Reorg** | Chapter 11 emergence where debt converts to new equity; clean balance sheet ($\text{ND/EBITDA} < 2.5\text{x}$), 0–1 analysts | Forced equity liquidation by CLO/bond-mandate holders + fresh-start valuation discount (Eberhart et al. 1999) | Structurally broken business models ("Chapter 22" repeat filers) |
| **Merger Arbitrage** | Annualized spread $\frac{P_{\text{Offer}} - P_{\text{Target}}}{P_{\text{Target}}}\times \frac{365}{D}$; implied $p_{\text{close}} = \frac{P_{\text{Target}} - P_{\text{Break}}}{P_{\text{Offer}} - P_{\text{Break}}}$ | Uncorrelated event premium (~4% net excess in normal states, Mitchell & Pulvino 2001) | **Short-put tail risk**: deal breaks cluster violently in panics or hostile FTC/DOJ antitrust regimes |
| **Rights Offerings** | Deeply discounted S-1/S-3 rights (20%–40% off) with oversubscription privileges + insider backstop | Forced rights liquidation by passive/retail holders | Dilutive distress rescues with no operational fix |
| **Index Reconstitution** | **S&P 500:** Unadj. MCap $\ge \$22.7\text{B}$ (eff. Jul 2025–2026), Float MCap $\ge \$11.35\text{B}$ (50% of hurdle), IWF $\ge 0.10$, 4Q & latest-Q GAAP profit $>0$. **FTSE Russell:** Rules-based R1000/R2000 boundary—now **semi-annual (June & Dec) starting 2026** | Forced passive ETF/index inflows ahead of effective date | Quant-arb pre-positioning; buying *after* announcement suffers post-effective reversal |
| **Activist Schedule 13D** | $>5\%$ active stake filed within **5 business days** (SEC Rule 33-11253); Item 4 board/sale/spinoff demands by tier-1 activists | ~7% announcement abnormal return + operational improvements (Brav et al. 2008) | Publicity-seeking weak activists or entrenched boards blocking change |
| **De-Leveraging & CEO Turnaround** | $\text{ND/EBITDA} > 4\text{x} \to < 2.5\text{x}$ via $>10\%$ FCF yield/asset sales; proven external CEO with performance equity | Mechanical debt-to-equity value transfer + EV/EBITDA re-rating as credit risk fades | Operational miss before debt paydown completes |
| **Large Open-Market Buybacks** | Authorization $\ge 8\%\text{–}10\%$ of cap + low valuation + actual **Net Buyback Yield** (ex-SBC) $> 4\%\text{–}5\%$ | +12.1% 4Y drift overall, **+45.3%** for value quintile (Ikenberry et al. 1995) | Non-binding authorizations merely offsetting massive tech SBC dilution |

---

## 30. Smart-Money, Insider Activity, Positioning & "Orphan Stock" Screens

### 30.1 Primary Sources
- Josef Lakonishok & Inmoo Lee (2001), *RFS*, 14(1), 79–111; Lauren Cohen, Christopher Malloy & Lukasz Pomorski (2012), *"Decoding Inside Information,"* *JF*, 67(3), 1009–1043 — [DOI: 10.1111/j.1540-6261.2012.01740.x](https://doi.org/10.1111/j.1540-6261.2012.01740.x) (Form 4: 2-business-day SOX §403 rule).
- Randolph Cohen, Christopher Polk & Bernhard Silli (2010), *"Best Ideas,"* [SSRN 1364827](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1364827) (Form 13F: 17 CFR § 240.13f-1, 45-day lag).
- Avner Arbel & Paul Strebel (1982), *The Financial Review*, 17(4), 201–218 (Neglected / Orphan Firm Effect).
- Paul Asquith, Parag Pathak & Jay Ritter (2005), *JFE*, 78(2), 243–276; Martijn Cremers & David Weinbaum (2010), *JFQA*, 45(2), 335–367; Yuhang Xing, Xiaoyan Zhang & Rui Zhao (2010), *JFQA*, 45(3), 641–662.

### 30.2 Mechanics & Pitfalls
1. **Opportunistic Insider Cluster Buying (Form 4 Code `P`):** Exclude grants/exercises/10b5-1 plans and strip out *routine* insiders (traded in same calendar month for $\ge 3$ consecutive prior years). Focus on **opportunistic clusters** ($\ge 3$ distinct C-suite/directors buying open-market within 30–60 days; Cohen et al. 2012 found **~82 bps/mo** abnormal return). *Trap:* Distressed bank/cyclical insiders buy too early—always pair with solvency gates.
2. **Curated 13F "Best Ideas" Clustering:** Strip out quant funds, market makers, and pod aggregators; track top-5/top-10 active conviction weights and simultaneous new-position initiations ($\ge 3$ specialist fundamental funds). *Trap:* 45-day lag, invisible short/swap legs (merger-arb/convertible-arb distortion), and **crowded "hedge fund hotel"** liquidation risk.
3. **Orphan / Neglected Stocks:** $\le 3$ sell-side analysts + low HF VIP crowding + improving FCF/ROIC or insider buying (exploits post-MiFID II sell-side coverage collapse).
4. **Short Interest & Options-Implied Skew:** High SI ($\ge 99\text{th}$ pct) + low institutional ownership = strong negative-alpha long-exclusion screen (Asquith et al. 2005). Positive Put-Call Parity IV spread ($\text{IV}^{\text{Call}} - \text{IV}^{\text{Put}}$, Cremers & Weinbaum 2010) forecasts upside; steep Volatility Smirk ($\text{IV}^{\text{OTM Put}} - \text{IV}^{\text{ATM Call}}$, Xing et al. 2010) forecasts 1–6M underperformance. *(Filter out post-2020 retail 0DTE noise by focusing on multi-month skew and institutional sweeps.)*

---

## 31. Top-Down Business Cycle, Macro Betas, Supply-Chain Links & Alt-Data / NLP ("Lazy Prices")

### 31.1 Primary Sources
- Fidelity AART, *The Business Cycle Approach to Equity Sector Investing* ([fidelity.com](https://institutional.fidelity.com/app/item/RD_13569_40890/the-business-cycle-approach-to-equity-sector-investing.html)).
- Lauren Cohen & Andrea Frazzini (2008), *"Economic Links and Predictable Returns,"* *JF*, 63(4), 1977–2011 — [DOI: 10.1111/j.1540-6261.2008.01379.x](https://doi.org/10.1111/j.1540-6261.2008.01379.x) (SEC Reg S-K Item 101 $\ge 10\%$ customers; FactSet Revere / Bloomberg SPLC).
- Tim Loughran & Bill McDonald (2011), *"When Is a Liability Not a Liability?"* *JF*, 66(1), 35–65 — [DOI: 10.1111/j.1540-6261.2010.01625.x](https://doi.org/10.1111/j.1540-6261.2010.01625.x) ([SRAF Master Dictionary](https://sraf.nd.edu/loughranmcdonald-master-dictionary/)).
- Lauren Cohen, Christopher Malloy & Quoc Nguyen (2020), *"Lazy Prices,"* *JF*, 75(3), 1371–1415 — [DOI: 10.1111/jofi.12885](https://doi.org/10.1111/jofi.12885).

### 31.2 Mechanics & Pitfalls
1. **Business Cycle & Macro-Beta Screening:** Map macro phase (Early $\to$ Cons. Disc./Ind./Tech/RE; Mid $\to$ idiosyncratic; Late $\to$ Energy/Materials/Staples/Utilities/HC; Recession $\to$ Staples/Utilities/HC) and run 24–36M rolling regressions against $\Delta y_{10Y}$, $\Delta \text{BEI}_{10Y}$, $\Delta \text{DXY}$, and commodity returns. *Caveat:* Stock-rate betas flip sign across deflationary vs. inflationary regimes.
2. **Supply-Chain Customer Read-Through (Cohen & Frazzini 2008):** Compute $\text{CustMom}_{i,t} = \sum w_{i,j} r_{j,t-1}$ (or customer capex/earnings surprise) to spot lagging suppliers before siloed sell-side analysts connect the dots.
3. **Alt-Data KPI Nowcasting:** Credit card panels/foot traffic (Retail SSS), clickstream/app DAUs/job postings (SaaS Net New ARR), satellite/AIS/railcars (Industrials/Energy) compared to Visible Alpha consensus. *Caveat:* Panel drift, whisper-number crowding, and strict SEC MNPI/PII compliance gates.
4. **NLP Tone Drift & "Lazy Prices" SEC Filing Diffing (100% Free via EDGAR!):**
   - Score **unscripted earnings-call Q&A** (not boilerplate prepared remarks) for QoQ tone drift using Loughran-McDonald lexicons/embeddings.
   - Compute Cosine/Jaccard similarity between current and prior **10-K/10-Q Item 1A (Risk Factors) & Item 7 (MD&A)** (Cohen, Malloy & Nguyen 2020). Heavy "changers" adding negative/litigious/uncertainty clauses underperformed "non-changers" by up to **~188 bps/month** over 6–18 months (concentrated on the short side—demean against sector boilerplate updates).

---

# Part VI: Sector-Specific Screening Lenses (Why Universal Screens Break)

Running universal formulas (`EV/EBITDA`, `Net Debt/EBITDA`, `FCF Yield`, `Altman Z-Score`, `Piotroski F-Score`) across all 11 GICS sectors systematically breaks in five specialized sectors. Institutional desks route tickers into **sector-segregated metric adapters**:

| Sector | Broken Universal Metrics | Institutional Primary Screening Formulas & Benchmarks | Key Failure Mode / Trap | Primary Sources |
| :--- | :--- | :--- | :--- | :--- |
| **1. Banks & Financials** | `EV/EBITDA`, `Net Debt/EBITDA`, `FCF`, `Altman Z`, `Beneish M`, `Piotroski F` (debt is raw material; loan growth looks like negative CFO) | **P/TBV vs. ROTCE Regression** ($P/\text{TBV} = \frac{\text{ROTCE}-g}{r_e-g}$; buy negative residual $\epsilon_i < 0$); **CET1 $\ge 10.5\%\text{–}12\%$** (AOCI-adjusted); **NIM** & deposit beta; **Efficiency Ratio $< 55\%\text{–}60\%$**; **ACL / NPL Reserve Coverage $> 100\%\text{–}150\%$** | Late-cycle credit mirage (high trailing ROTCE + low NPLs right before CRE/loan losses hit) & uninsured-deposit / HTM duration runs (SVB 2023) | Calomiris & Nissim (2014, *JFI*); Basel III |
| **2. REITs** | `GAAP P/E`, `Net Income Payout`, `ROIC`, `NOA Accruals` (historical-cost real-estate D&A crushes GAAP NI) | **Nareit FFO** ($\text{NI} + \text{RE D\&A} + \text{Impair.} - \text{Disp. Gains}$); **AFFO** ($\text{FFO} - \text{Maint. CapEx} - \text{TIs/LCs} - \text{SL Rent}$); **P/AFFO** within property sub-sector; **Implied Cap Rate** vs. Private Cap Rate & **Discount to NAV ($15\%\text{–}30\%+$)**; **Same-Store NOI**; **Net Debt / Nareit EBITDAre $< 5.5\text{x–}6.5\text{x}$** & **Debt/Gross Assets $< 35\%\text{–}45\%$** | Secularly impaired assets (Class B/C office/malls) where heavy TIs/Maint. CapEx make `P/FFO` look cheap while `AFFO` collapses; refinancing walls during rising cap rates | Nareit FFO (2018) & EBITDAre (2017) White Papers; Green Street |
| **3. SaaS / Cloud Software** | `GAAP P/E`, `P/B`, `Beneish AQI/DEPI`, `Altman Z` (upfront S&M expensed immediately; negative WC from deferred revenue; tiny PP&E) | **Rule of 40** ($\text{Growth\%} + \text{FCF\%} \ge 40\%$); **BVP Rule of X** ($(\text{Growth\%} \times 2\text{–}3) + \text{FCF\%}$); **Net Revenue Retention (NRR $> 110\%\text{–}120\%$)**; **SaaS Magic Number** ($\frac{4\Delta\text{SubRev}_q}{\text{S\&M}_{q-1}} > 0.75\text{–}1.0$); **EV/NTM Gross Profit** vs. Rule of X; **True FCF ex-SBC** ($(\text{FCF}-\text{SBC})/\text{Rev}$) | "Optical FCF" where SBC exceeds FCF; rate-spike multiple compression on $M$; usage-based NRR cliffs; AI disruption of per-seat pricing | Bessemer Venture Partners (`EMCLOUD` & *Rule of X*); Scale VP |
| **4. Cyclicals, Energy & Semis** | **Trailing P/E & Trailing EV/EBITDA** (**Golden Rule:** low trailing P/E = **peak-cycle sell trap**; high/negative trailing P/E = **trough-cycle buy**) | **Normalized Mid-Cycle EV/EBITDA** (7–10Y average margin) & **EV / Replacement Cost**; **Energy:** **EV/DACF**, **EV/EBITDAX** (levels Successful Efforts vs. Full Cost), **Reserve Life ($R/P \ge 8\text{–}12\text{Y}$)**, **FCF Breakeven $< \$45\text{–}\$50/\text{bbl}$**; **Semis/Industrials:** **Book-to-Bill** crossing $> 1.0\text{x}$ from trough & **Peaking/Rolling-Over DSI** ($\Delta\text{Inv} < \Delta\text{Rev}$) | Structural secular decline disguised as a normal cycle (margins never revert to historic "mid-cycle"); OPEC+/geopolitical supply shocks | CFA Valuation; SIA/SEMI; Lynch/Marks cycle theory |
| **5. Biotech & Pre-Profit Clinical** | All earnings, FCF, ROIC, and leverage multiples (`P/E`, `EV/EBITDA`, `F-Score`, `CHS` false positives) | **Cash Runway** ($\frac{\text{Cash+STI}}{|\text{Quarterly Burn}|} \ge 6\text{–}8\text{ quarters}$ extending $\ge 2\text{–}4\text{Q}$ past pivotal readout/PDUFA); **Negative EV / Cash-Shell** ($\text{MCap} < 0.70\text{–}0.85\times\text{Net Cash}$ + activist/pipeline); **Phase II/III & FDA PDUFA Calendar** + **Specialist Biotech 13D/13G** (RA Capital, Baker Bros, OrbiMed) | Binary $-60\%$ to $-90\%$ overnight trial gap-downs (stop-losses fail); entrenched management burning "negative EV" cash pile on low-odds trials | Specialist Healthcare Desks; ClinicalTrials.gov / FDA PDUFA |

---

# Part VII: How Wall Street Combines Screens — The 5-Stage Institutional Funnel

Real institutional desks **never** buy stocks from a single raw screen. They chain orthogonal signals through a **5-stage pipeline** calibrated to horizon and mandate:

```
STAGE 1: UNIVERSE, LIQUIDITY & POINT-IN-TIME (PIT) HYGIENE
  • Market Cap, Public Float (IWF), 60d Median ADV ($5M–$25M+), Borrow Availability, PIT timestamps (no look-ahead)
          ▼
STAGE 2: FORENSIC, SOLVENCY & GOVERNANCE KILL-SWITCHES (Sector-Aware)
  • Hard Exclusions: Going Concern, Unremediated SOX 404 MW, Auditor Resignation (8-K 4.01), Maturity Wall (<12m)
  • Triangulated Forensic Gate (≥2 flags): Beneish M > -1.78, Dechow F > 1.85, Montier C ≥ 5, Top-Decile NOA/TA, CFO/NI < 0.70
  • Distress Gate: Top-Decile CHS Failure Hazard / Bharath-Shumway Naive DD < 1.5 (Non-Financials); CET1/NPL (Banks); Runway (Biotech)
  • Text Gate: "Lazy Prices" Risk-Factor / MD&A similarity drop
          ▼
STAGE 3: SECTOR-APPROPRIATE FUNDAMENTAL & FACTOR SCORING (Intra-GICS Z-Scores / Percentiles)
  • Route Financials → P/TBV vs ROTCE | REITs → P/AFFO & NAV | SaaS → Rule of X & True FCF | Cyclicals → Mid-Cycle & DSI | Core → Multi-Factor
  • Integrate Orthogonal Value + Quality/ROIC + Capital Discipline (avoid naive sleeve mixing; winsorize at 2.5/97.5 or rank-normalize)
          ▼
STAGE 4: CATALYST, REVISION, POSITIONING & TREND TIMING OVERLAY
  • Fundamental Momentum: FY1/FY2 Revision Breadth, Beat-and-Raise, SUE
  • Price Quality: Residual Momentum + FIP Negative ID + Minervini Stage 2 / 52W High Proximity
  • Smart Money / Events: Opportunistic Form 4 Clusters, Spin-Offs, Activist 13D, Net Buyback Yield, Expectations Gap (Reverse-DCF)
          ▼
STAGE 5: HUMAN FUNDAMENTAL DEEP DIVE, CROWDING CHECK & PORTFOLIO SIZING
  • Primary Filing Verification (10-K/20-F/HKEX), Variant Perception vs. Street Consensus, Factor/Crowding Check, Risk-Budgeted Sizing
```

### How Different Street Desks Weight the Funnel
- **Multi-Manager Pod Shops (Citadel, Millennium, Point72 — 2w–6m horizon):** Heaviest on **Stage 4** (Estimate Revisions, Beat-and-Raise, Alt-Data KPI Nowcasts, Supply-Chain Read-Through, Events) + strict central Barra factor/beta neutralization & short-borrow checks.
- **Fundamental Long-Only Quality / Value Managers (Fundsmith, Akre, Capital Group — 2–5+ yr horizon):** Heaviest on **Stage 3** (ROIC/ROIIC Compounding, Reverse-DCF Expectations Gap, Normalized Mid-Cycle Valuation, Owner-Operator alignment), using Stage 2 as permanent-capital-loss protection and Stage 4 strictly as an anti-value-trap / timing overlay.
- **Systematic Multi-Factor Quants (AQR, Dimensional, Robeco, Man Numeric — 1m–12m rebalance):** Broad global liquid universes (`1,500–3,000+` stocks) scored simultaneously across Value (intangible-adjusted & timely), Quality (QMJ/GP/A), Residual/FIP Momentum, Low-Vol/BAB, and Lazy Prices NLP inside a risk-and-transaction-cost optimizer.

---

# Part VIII: Blueprint for Designing Your Modular Equity Screening Skill

When translating Wall Street screening methods into an automated agent skill running on free public data (`yfinance`, `SEC EDGAR`, `FDIC BankFind`, `FRED`) and deterministic Python scripts, the smartest architecture is **NOT one monolithic formula**—it is a **composable 4-layer engine** with **pluggable Strategy Lenses** selected by your strategy and market regime:

### Layer 1: Universal Eligibility & Data-Hygiene Engine (Always On)
- Market cap floor, 60-day median ADV liquidity floor, currency normalization (`USD`/`HKD`), region/sector tagging, duplicate/excluded ticker filtering, and **cross-sectional rank-normalization or $\pm 3\sigma$ winsorized GICS sector-neutral z-scores** (fixing raw cross-sector distortions).

### Layer 2: Sector-Aware Forensic & Distress Defense Gate (Always On — Configurable Strictness)
*(100% buildable from free financial statements + prices + SEC EDGAR!)*
- **Non-Financials:** Triangulated forensic score (`Beneish M-Score`, `Sloan/RSST Accruals`, `Hirshleifer NOA/TA`, `CFO/NI`, `SBC/Revenue` + `FCF - SBC`, `Diluted Share Growth`) + **Bharath-Shumway Naive Merton DD** & **CHS 12M Failure Hazard** (far superior to raw Net Debt/EBITDA alone!) + **Debt Maturity / Interest Coverage / BIS Zombie** check + **SEC EDGAR "Lazy Prices" 10-K/10-Q Risk-Factor Diff** + **Form 8-K Item 4.01 Auditor Change / Going Concern** parser.
- **Specialized Sector Exemptions:** Automatically bypass `Altman Z` / `Beneish M` / `Net Debt/EBITDA` / `Interest Coverage` for **Banks/Insurers** (route to CET1/NPL/Efficiency check), **REITs** (route to Debt/EBITDAre & AFFO payout), and **Biotech** (route to Cash Runway $\ge 6\text{–}8$ quarters).

### Layer 3: Pluggable Strategy Lenses (Pick 1–3 Based on Mandate / Regime)
All **Tier-1 (Free Data)** lenses can be computed deterministically in Python right now; **Tier-2** lenses require paid consensus/alt-data/borrow feeds or semi-automated filing extraction:

| Lens Pack | Included Institutional Methods | Best For Your Mandate When... | Data Tier |
| :--- | :--- | :--- | :---: |
| **Lens A: Quality Compounder + Expectations** | ROIC (Operating Approach) + 3–5Y ROIIC + Reinvestment Rate + Gross Margin stability + Cash Conversion + **Reverse-DCF Expectations Gap / MICAP** + Novy-Marx `GP/A` | Long-term secular compounding while preventing "Nifty Fifty" valuation overpaying | **Tier 1 (Free)** |
| **Lens B: Deep Value + Anti-Trap** | Carlisle `EV/EBIT` (Acquirer's Multiple) + O'Shaughnessy `VC2` + Timely `B/P` + **Piotroski F-Score $\ge 7$** + **3-Pillar Shareholder Yield** (Div + Net Buyback + Net Debt Paydown) | Hunting beaten-down cyclicals, Hong Kong / Japan deep value, or post-selloff mean reversion | **Tier 1 (Free)** |
| **Lens C: Growth Quality & GARP** | **Mohanram G-Score $\ge 6$** + `EVEG` + `FCF Yield + Growth` Total Return Hurdle + SaaS **Rule of X & True FCF ex-SBC** | Separating durable secular growth from story-stock blowups in US/HK tech & consumer | **Tier 1 (Free)** *(SaaS NRR via filing parsing)* |
| **Lens D: Integrated Multi-Factor + Rich/Cheap** | Simultaneous Value + Quality (`GP/A`, Accruals, Safety) + **Residual Momentum** + **FIP Negative ID** + **Damodaran Cross-Sectional Regression Residuals** (`P/B~ROE`, `EV/IC~ROIC`) | Broad systematic idea generation across 200–2,000+ stocks with low tracking error and internal signal synergy | **Tier 1 (Free)** |
| **Lens E: Timing, Breakout & Smart-Money Overlay** | **Minervini Stage 2 Trend Template** (8 rules) + 52W High Proximity + **SEC Form 4 Opportunistic Cluster Buys** + **Activist 13D** + **Spin-Off Form 10** + **Curated 13F Best Ideas** + **Orphan Stocks** | Timing entries on Stage-3 finalists (avoiding dead money / falling knives) & surfacing catalyst-rich special situations | **Tier 1 (Free via SEC EDGAR + price)** |
| **Lens F: Defensive Income & Low-Risk** | 10Y+ Dividend Growth + **Exclude Top-25% Yield Quartile** + FCF Payout $< 60\%$ + **AQR BAB / Low-Vol** + Sector Caps | Capital-preservation / defensive / recessionary regime shifts | **Tier 1 (Free)** |
| **Lens G: Short / Avoid Alpha Screen** | Chanos Melting Ice Cube + (`Beneish/Montier/NOA` + `P/S > 2x`) + Serial Acquirer Roll-Up + Cash Incinerator + `G-Score ≤ 1` + `Lazy Prices` Changers | Building a dedicated short book or automated "Do-Not-Touch" red-flag watchlist | **Tier 1 (Free)** *(CTB/Utilization is Tier 2)* |
| **Lens H: Street Revisions, HOLT & Alt-Data** | 1M/3M FY1/FY2 **Estimate Revision Breadth** + Beat-and-Raise + Supply-Chain Graph + Credit-Card/Web Alt-Data + Full Inflation-Adjusted HOLT CFROI | Short-to-medium catalyst trading if/when connected to FactSet/Bloomberg/LSEG/Polygon/FMP institutional feeds | **Tier 2 (Paid/API)** |

### Layer 4: Sector-Specific Metric Router
Automatically switches Stage 3 metrics by GICS sector (`Banks`, `REITs`, `SaaS/Cloud`, `Cyclicals/Energy/Semis`, `Biotech`, vs. `Core Industrial/Consumer/Tech`) so no stock is ever unfairly penalized or falsely promoted by an incompatible formula.

---

# Part IX: Master Primary-Source Bibliography

### Fundamental Value, Quality, GARP & Economic Profit
1. Berger, P. G., & Ofek, E. (1995). "Diversification's Effect on Firm Value." *JFE*, 37(1), 39–65. https://doi.org/10.1016/0304-405X(94)00798-6
2. Bessemer Venture Partners (2023–2024). *The Rule of X* & *BVP Nasdaq Emerging Cloud Index*. https://www.bvp.com/atlas/the-rule-of-x
3. Buffett, W. E. (1983, 1986, 1992, 2007). *Berkshire Hathaway Shareholder Letters*. https://www.berkshirehathaway.com/letters/letters.html
4. Carlisle, T. E. (2014). *Deep Value* (Wiley); (2017) *The Acquirer's Multiple*; Gray, W. R., & Carlisle, T. E. (2012). *Quantitative Value* (Wiley).
5. Cusatis, P. J., Miles, J. A., & Woolridge, J. R. (1993). "Restructuring through Spinoffs: The Stock Market Evidence." *JFE*, 33(3), 293–311. https://doi.org/10.1016/0304-405X(93)90009-Z
6. Damodaran, A. *Investment Valuation* (3rd ed., Wiley); *"PEG Ratios"* & *"Return Measures"*; NYU Stern Archive: https://pages.stern.nyu.edu/~adamodar/
7. Graham, B., & Dodd, D. L. (1934). *Security Analysis*; Graham, B. (1973). *The Intelligent Investor* (4th rev. ed.).
8. Greenblatt, J. (1997). *You Can Be a Stock Market Genius*; (2010) *The Little Book That Still Beats the Market* (Wiley).
9. Koller, T., Goedhart, M., & Wessels, D. (McKinsey & Co.). *Valuation: Measuring and Managing the Value of Companies* (Wiley).
10. Lynch, P., & Rothchild, J. (1989/2000). *One Up on Wall Street* (Simon & Schuster).
11. Madden, B. J. (1999). *CFROI Valuation* (Butterworth-Heinemann); UBS/Credit Suisse HOLT: https://www.ubs.com/global/en/investment-bank/insights-and-data/global-research/holt.html
12. Mauboussin, M. J., & Callahan, D. (Morgan Stanley Counterpoint Global). *"Return on Invested Capital"* (2022), *"Stock-Based Compensation"* (2023), *"Measuring the Moat"* (2024). https://www.morganstanley.com/im
13. Mohanram, P. S. (2005). "Separating Winners from Losers among Low Book-to-Market Stocks Using Financial Statement Analysis." *RAST*, 10(2–3), 133–170. https://doi.org/10.1007/s11142-005-1526-4
14. Oppenheimer, H. R. (1986). "Ben Graham's Net Current Asset Values: A Performance Update." *FAJ*, 42(6), 40–47. https://doi.org/10.2469/faj.v42.n6.40
15. Piotroski, J. D. (2000). "Value Investing: The Use of Historical Financial Statement Information to Separate Winners from Losers." *JAR*, 38 (Suppl.), 1–41. https://doi.org/10.2307/2672906
16. Rappaport, A., & Mauboussin, M. J. (2021). *Expectations Investing* (Rev. ed., Columbia Business School Publishing). https://www.expectationsinvesting.com/
17. S&P Dow Jones Indices. *S&P Dividend Aristocrats* & *S&P U.S. Dividend Growers* Methodologies. https://www.spglobal.com/spdji/
18. Stewart, G. B. III (1991). *The Quest for Value*; (2009) "EVA Momentum: The One Ratio That Tells the Whole Story." *JACF*, 21(2), 74–86. https://doi.org/10.1111/j.1745-6622.2009.00228.x
19. Zook, C., & Allen, J. / Bain & Co. (2016). *The Founder's Mentality* (HBR Press); Credit Suisse Research Institute, *The CS Family 1000*.

### Systematic, Factor-Based & Quantitative Screening
20. Ang, A., Hodrick, R. J., Xing, Y., & Zhang, X. (2006). "The Cross-Section of Volatility and Expected Returns." *JF*, 61(1), 259–299.
21. Arnott, R. D., Harvey, C. R., Kalesnik, V., & Linnainmaa, J. T. (2021). "Reports of Value's Death May Be Greatly Exaggerated." *FAJ*, 77(1), 44–67.
22. Asness, C. S., & Frazzini, A. (2013). "The Devil in HML's Details." *JPM*, 39(4), 49–68.
23. Asness, C. S., Frazzini, A., & Pedersen, L. H. (2019). "Quality Minus Junk." *RAST*, 24(1), 34–112.
24. Asness, C. S., Moskowitz, T. J., & Pedersen, L. H. (2013). "Value and Momentum Everywhere." *JF*, 68(3), 929–985.
25. Baker, M., Bradley, B., & Wurgler, J. (2011). "Benchmarks as Limits to Arbitrage: Understanding the Low-Volatility Anomaly." *FAJ*, 67(1), 40–54.
26. Bartram, S. M., & Grinblatt, M. (2018). "Agnostic Fundamental Analysis Works." *JFE*, 128(1), 125–147.
27. Blitz, D., & Hanauer, M. X. (2021). "Resurrecting the Value Premium." *JPM*, 47(2), 63–81.
28. Boudoukh, J., Michaely, R., Richardson, M., & Roberts, M. R. (2007). "On the Importance of Measuring Payout Yield." *JF*, 62(2), 877–915.
29. Carhart, M. M. (1997). "On Persistence in Mutual Fund Performance." *JF*, 52(1), 57–82.
30. Cooper, M. J., Gulen, H., & Schill, M. J. (2008). "Asset Growth and the Cross-Section of Stock Returns." *JF*, 63(4), 1609–1651.
31. Eisfeldt, A. L., Kim, E. T., & Papanikolaou, D. (2022). "Intangible Value." *Critical Finance Review*, 11(2), 299–332.
32. Fama, E. F., & French, K. R. (1992, *JF* 47(2)); (1993, *JFE* 33(1)); (2015, *JFE* 116(1)). Data Library: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
33. Fitzgibbons, S., Friedman, J. A., Pomorski, L., & Serban, L. (2017). "Long-Only Style Investing: Don't Just Mix, Integrate." *JOI*, 26(4), 153–164.
34. Frazzini, A., Israel, R., & Moskowitz, T. J. (2018). "Trading Costs." AQR Working Paper.
35. Frazzini, A., & Pedersen, L. H. (2014). "Betting against beta." *JFE*, 111(1), 1–25.
36. Hou, K., Xue, C., & Zhang, L. (2015). "Digesting Anomalies: An Investment Approach." *RFS*, 28(3), 650–705.
37. MSCI Inc. *Enhanced Value*, *Quality*, *Minimum Volatility*, and *Diversified Multiple-Factor* Index Methodologies: https://www.msci.com/index-methodology ; FTSE Russell *Global Factor Index Series*: https://www.lseg.com/en/ftse-russell/indices/factor
38. Novy-Marx, R. (2013). "The Other Side of Value: The Gross Profitability Premium." *JFE*, 108(1), 1–28. https://doi.org/10.1016/j.jfineco.2013.01.003
39. Novy-Marx, R., & Velikov, M. (2016). "A Taxonomy of Anomalies and Their Trading Costs." *RFS*, 29(1), 104–147.
40. O'Shaughnessy, J. P. (2011). *What Works on Wall Street* (4th ed., McGraw-Hill); Priest, W. W., & McClelland, L. H. (2007). *Free Cash Flow and Shareholder Yield* (Wiley); Faber, M. T. (2013). *Shareholder Yield*.
41. Rhodes-Kropf, M., Robinson, D. T., & Viswanathan, S. (2005). "Valuation Waves and Merger Activity." *JFE*, 77(3), 561–603.
42. Titman, S., Wei, K. C. J., & Xie, F. (2004). "Capital Investments and Stock Returns." *JFQA*, 39(4), 677–700.
43. Wilcox, J. W. (1984). "The P/B-ROE Valuation Model." *FAJ*, 40(1), 58–66.

### Forensic Accounting, Distress, Short-Selling & Governance/ESG
44. Altman, E. I. (1968, *JF* 23(4)); (1983, *Corporate Financial Distress*); Altman, Hartzell & Peck (1995, EM Z'').
45. Banerjee, R., & Hofmann, B. (2018, *BIS Quarterly Review*; 2020, *BIS Working Papers No. 882*). https://www.bis.org/publ/work882.htm
46. Bebchuk, L., Cohen, A., & Ferrell, A. (2009). "What Matters in Corporate Governance?" *RFS*, 22(2), 783–827.
47. Beneish, M. D. (1999, *FAJ* 55(5)); Beneish, Lee & Nichols (2013, *FAJ* 69(2); 2015, *JAE* 60(2–3)).
48. Bharath, S. T., & Shumway, T. (2008). "Forecasting Default with the Merton Distance to Default Model." *RFS*, 21(3), 1339–1369.
49. Black, D. E., Christensen, T. E., Ciesielski, J. T., & Whipple, B. C. (2018). "Non-GAAP reporting." *JBFA*, 45(3–4), 259–294.
50. Campbell, J. Y., Hilscher, J., & Szilagyi, J. (2008). "In Search of Distress Risk." *JF*, 63(6), 2899–2939.
51. D'Avolio, G. (2002). "The market for borrowing stock." *JFE*, 66(2–3), 271–306.
52. Dechow, P. M., Ge, W., Larson, C. R., & Sloan, R. G. (2011). "Predicting Material Accounting Misstatements." *CAR*, 28(1), 17–82.
53. Dechow, P. M., Hutton, A. P., Meulbroek, L., & Sloan, R. G. (2001). "Short-sellers, fundamental analysis, and stock returns." *JFE*, 61(1), 77–106.
54. Doyle, J. T., Ge, W., & McVay, S. (2007). "Accruals Quality and Internal Control over Financial Reporting." *TAR*, 82(5), 1141–1170.
55. Gompers, P., Ishii, J., & Metrick, A. (2003, *QJE* 118(1)); (2010, *RFS* 23(3)).
56. Hirshleifer, D., Hou, K., Teoh, S. H., & Zhang, Y. (2004). "Do investors overvalue firms with bloated balance sheets?" *JAE*, 38(1–3), 297–331.
57. Kohlbeck, M., & Mayhew, B. W. (2010). *JAPP*, 29(2), 115–137; Whisenant, Sankaraguruswamy & Raghunandan (2003). *Auditing*, 22(1), 181–194.
58. Merton, R. C. (1974). "On the Pricing of Corporate Debt." *JF*, 29(2), 449–470; Crosbie, P., & Bohn, J. (2003). Moody's KMV EDF.
59. Montier, J. (2008). "Cooking the Books." Société Générale Cross Asset Research; Schilit, H. M., Perler, J., & Engelhart, Y. (2018). *Financial Shenanigans* (4th ed., McGraw-Hill); Staley, K. F. (1997). *The Art of Short Selling* (Wiley).
60. Ohlson, J. A. (1980). "Financial Ratios and the Probabilistic Prediction of Bankruptcy." *JAR*, 18(1), 109–131.
61. PCAOB Auditing Standards [AS 2201](https://pcaobus.org/oversight/standards/auditing-standards/details/AS2201) & [AS 2415](https://pcaobus.org/oversight/standards/auditing-standards/details/AS2415); MSCI ESG Controversies & Morningstar Sustainalytics Methodologies; S&P Global Ratings *Corporate Methodology*.
62. Richardson, S. A., Sloan, R. G., Soliman, M. T., & Tuna, İ. (2005). *JAE*, 39(3), 437–485; Sloan, R. G. (1996). *TAR*, 71(3), 289–316.

### Momentum, Revisions, Events, Positioning, Alt-Data & Sector-Specific
63. Arbel, A., & Strebel, P. (1982). *The Financial Review*, 17(4), 201–218.
64. Asquith, P., Pathak, P. A., & Ritter, J. R. (2005). *JFE*, 78(2), 243–276.
65. Ball, R., & Brown, P. (1968). *JAR*, 6(2), 159–178; Foster, Olsen & Shevlin (1984). *TAR*, 59(4), 574–603; Bernard & Thomas (1989). *JAR*, 27 (Suppl.), 1–36; Chan, Jegadeesh & Lakonishok (1996). *JF*, 51(5), 1681–1713.
66. Blitz, D., Huij, J., & Martens, M. (2011). "Residual Momentum." *JEF*, 18(3), 506–521.
67. Brav, A., Jiang, W., Partnoy, F., & Thomas, R. (2008). "Hedge Fund Activism." *JF*, 63(4), 1729–1775.
68. Calomiris, C. W., & Nissim, D. (2014). *JFI*, 23(3), 400–435; Nareit *FFO (2018)* & *EBITDAre (2017)* White Papers.
69. Cohen, L., & Frazzini, A. (2008). "Economic Links and Predictable Returns." *JF*, 63(4), 1977–2011.
70. Cohen, L., Malloy, C., & Nguyen, Q. (2020). "Lazy Prices." *JF*, 75(3), 1371–1415.
71. Cohen, L., Malloy, C., & Pomorski, L. (2012). "Decoding Inside Information." *JF*, 67(3), 1009–1043; Lakonishok & Lee (2001). *RFS*, 14(1), 79–111.
72. Cohen, R. B., Polk, C., & Silli, B. (2010). "Best Ideas." https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1364827
73. Cremers, M., & Weinbaum, D. (2010). *JFQA*, 45(2), 335–367; Xing, Zhang & Zhao (2010). *JFQA*, 45(3), 641–662.
74. Da, Z., Gurun, U. G., & Warachka, M. (2014). "Frog in the Pan." *RFS*, 27(7), 2171–2218; Daniel & Moskowitz (2016). "Momentum Crashes." *JFE*, 122(2), 221–247; George & Hwang (2004). *JF*, 59(5), 2145–2176; Jegadeesh & Titman (1993). *JF*, 48(1), 65–91.
75. Eberhart, A. C., Altman, E. I., & Aggarwal, R. (1999). *JF*, 54(5), 1855–1868; Ikenberry, Lakonishok & Vermaelen (1995). *JFE*, 39(2–3), 181–208; Mitchell & Pulvino (2001). *JF*, 56(6), 2135–2175.
76. Fidelity Investments AART, *Business Cycle Approach to Equity Sector Investing*; Loughran, T., & McDonald, B. (2011). *JF*, 66(1), 35–65 ([SRAF Dictionary](https://sraf.nd.edu/loughranmcdonald-master-dictionary/)).
77. O'Neil, W. J. (2009). *How to Make Money in Stocks* (4th ed.); Minervini, M. (2013). *Trade Like a Stock Market Wizard*.
78. U.S. SEC Final Rule 33-11253 (Schedule 13D 5-day rule); 17 CFR § 240.13f-1; SOX § 403 (Form 4); S&P DJI *S&P U.S. Indices Methodology*; FTSE Russell *Semi-Annual Reconstitution (2026)*.
