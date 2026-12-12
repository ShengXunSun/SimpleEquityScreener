# Layer 4 Reference: 51 Exhaustive Sector Archetypes & Metric Adapters

Covers all **11 GICS sectors**, **25 GICS industry groups**, and **~145 Yahoo Finance industries** via 51 mutually exclusive, collectively exhaustive `archetype_id` buckets mapped to 11 data-driven `sector_family` engines.

Classification precedence in [scripts/sector_router.py](../scripts/sector_router.py):
`TICKER_ARCHETYPE_OVERRIDES` → ordered substring match on Yahoo `industry` → fallback on `sector` → dynamic profitability/R&D refinement (`biotech_clinical` vs. `pharma_large_commercial`) and payment-processor refinement (`consumer_finance` → `fintech_exchanges_info`).

## Peer-Group Neutralization Fallback Hierarchy
1. Within **`archetype_id`** if valid peer count `≥ 8`
2. Else within **`gics_sector`** if valid peer count `≥ 5`
3. Else across **`universe`**

This ensures fine-grained 51-archetype routing works seamlessly on both compact watchlists (where Layer 2 exemptions and Layer 3 formulas remain 100% archetype-specific while Z-scores pool to `gics_sector`/`universe`) and 1,000+ stock index screens (where peer neutralization operates inside exact sub-sectors).

---

## Complete 51-Archetype Specification

### 1. Financials (7 Archetypes)

| # | `archetype_id` | `sector_family` | Key Examples | Layer 3 Adapted Metrics | Layer 2 Exemptions & Solvency Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | `banks_depository` | `bank_lender` | `JPM`, `BAC`, `WFC`, `0005.HK`, `3968.HK` | `P/TBV vs. ROTCE` OLS, `ROE`, `-Efficiency Ratio`, Pass-2 **FDIC** `CET1/NIM/NPLs` | Exempt: `ND/EBITDA`, `ICR`, `FCF`, `Altman`, `Ohlson`, `Beneish`, `Dechow`, `Montier`, `NOA`, `Piotroski`, `CHS`, `Merton DD` |
| 2 | `consumer_finance` | `bank_lender` | `AXP`, `COF`, `SYF`, `ALLY`, `RKT` | `P/TBV vs. ROTCE`, `ROE`, `P/E`, `Shareholder Yield` | Same balance-sheet lender exemptions as depository banks |
| 3 | `insurance_pc_re` | `insurance` | `PGR`, `CB`, `TRV`, `BRK-B`, `ACGL`, `2328.HK` | `P/B vs. ROE` OLS, `3Y BVPS CAGR`, `Operating Margin`, `Shareholder Yield` | Exempt from industrial leverage/accrual/distress models; retains positive cash-flow discipline |
| 4 | `insurance_life_health` | `insurance` | `MET`, `PRU`, `AFL`, `1299.HK`, `2318.HK` | `P/B vs. ROE` OLS, `3Y BVPS CAGR`, `Operating Margin`, `Shareholder Yield` | Same insurance exemptions; watch rate-sensitive AOCI/duration |
| 5 | `capital_markets_ib_brokers` | `cap_markets_asset_mgmt` | `GS`, `MS`, `IBKR`, `SCHW`, `HOOD`, `COIN` | `P/B vs. ROE`, `P/E`, `Operating Margin`, `3Y Rev CAGR` | Exempt from industrial `ND/EBITDA`, `Altman`, `Ohlson`, `Merton DD`, accruals (repo/client cash distortion) |
| 6 | `asset_wealth_managers` | `cap_markets_asset_mgmt` | `BLK`, `KKR`, `BX`, `APO`, `ARES`, `TROW`, `BK` | `P/B vs. ROE`, `P/E`, `Operating Margin`, `3Y Rev CAGR` | Same balance-sheet exemptions (consolidated fund/BDC debt distortion) |
| 7 | `fintech_exchanges_info` | `corporate_standard` | `V`, `MA`, `CME`, `ICE`, `0388.HK`, `SPGI`, `MCO`, `MSCI`, `MMC` | **Asset-Light Compounder Suite:** `ROIC`, `ROIIC`, `True FCF ex-SBC`, `EV/EBIT`, `Reverse-DCF` | **NOT leverage-exempt!** Enforces full `ND/EBITDA`, `ICR`, `SBC/Rev`, `FCF ex-SBC`, `NOA` (`TA` denom); exempt `Beneish/Montier` |

### 2. Real Estate (5 Archetypes)

| # | `archetype_id` | `sector_family` | Key Examples | Layer 3 Adapted Metrics | Layer 2 Exemptions & Solvency Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 8 | `reits_infra_digital` | `reit_equity` | `EQIX`, `DLR`, `AMT`, `CCI`, `PLD` | `FFO/AFFO Proxy`, `Implied Cap Rate`, `AFFO Payout`, `Debt/Gross Assets` | Exempt: `FCF>0`, `Altman`, `Ohlson`, `Beneish`, `Dechow`, `Montier`, `NOA`, `Piotroski`; `ND/EBITDA` ceiling **`6.5x`** (`ICR ≥ 2.0x`) |
| 9 | `reits_residential_healthcare` | `reit_equity` | `AVB`, `EQR`, `PSA`, `EXR`, `WELL`, `VTR` | Same Equity REIT FFO/AFFO & Implied Cap Rate suite | Same Equity REIT exemptions; `ND/EBITDA` ceiling **`6.5x`** (`ICR ≥ 2.0x`) |
| 10 | `reits_retail_office_specialty` | `reit_equity` | `O`, `SPG`, `VICI`, `BXP`, `HST` | Same Equity REIT FFO/AFFO & Implied Cap Rate suite | Same Equity REIT exemptions; `ND/EBITDA` ceiling **`7.0x`** (`ICR ≥ 2.0x`) |
| 11 | `reits_mortgage` | `reit_mortgage` | `NLY`, `AGNC`, `STWD`, `RITM` | `P/TBV vs. ROTCE` OLS, `ROE`, `-Efficiency Ratio` | Full spread-lender exemptions (same as `banks_depository` — levered MBS/CRE repo vehicles) |
| 12 | `real_estate_services_dev` | `corporate_standard` | `CBRE`, `JLL`, `CSGP`, `1109.HK`, `0016.HK` | Full corporate `ROIC`, `EV/EBIT`, `Mid-Cycle Valuation`, `Inventory/DIO` | Full corporate forensic gates + `ND/EBITDA` ceiling **`4.5x`** |

### 3. Information Technology (6 Archetypes)

| # | `archetype_id` | `sector_family` | Key Examples | Layer 3 Adapted Metrics | Layer 2 Exemptions & Solvency Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 13 | `saas_cloud_software` | `saas_platform` | `MSFT`, `CRM`, `NOW`, `INTU`, `CRWD`, `PANW`, `SNPS`, `CDNS` | `Rule of 40`, **`BVP Rule of X`**, `True FCF ex-SBC`, `EV/Gross Profit`, `Magic Number proxy` | **Strict `SBC/Rev` & `FCF−SBC`**; exempt `Beneish`, `Montier`, `Altman` (negative-WC deferred rev); `NOA` uses `TA` denom |
| 14 | `semis_design_fabless` | `cyclical_commodity` | `NVDA`, `AVGO`, `AMD`, `TXN`, `ADI`, `MU`, `TSM`, `0981.HK` | **Mid-Cycle `EBIT/EV`** (10Y EDGAR US / 5Y HK), `3Y CAGR`, `GM Stability`, **`DSI` Inflection** | Full corporate gates + `SBC` gate + **Peak-Cycle Margin** (`> 1.35×` med) + **Inventory Glut** (`ΔInv − ΔRev > 10%`) |
| 15 | `semis_equipment_wfe` | `cyclical_commodity` | `ASML`, `KLAC`, `AMAT`, `LRCX`, `TER` | Same mid-cycle semi suite (`Mid-Cycle EBIT/EV`, `ROIC`, `DSI`) | Full corporate gates + `SBC`, Peak-Cycle Margin & `> 10%` Inventory Glut alerts |
| 16 | `tech_hardware_components` | `corporate_standard` | `AAPL`, `ANET`, `CSCO`, `DELL`, `APH`, `GLW`, `KEYS`, `1810.HK` | `ROIC`, `3Y ROIIC`, `FCF/NI`, `EV/EBIT`, `Shareholder Yield` | Full corporate gates + Inventory Bloat (`> 5%`) + Inorganic M&A (`Asset Growth > 25%`) |
| 17 | `it_services_consulting` | `corporate_standard` | `ACN`, `IBM`, `CTSH`, `INFY`, `EPAM`, `IT` | `ROIC`, `FCF/NI`, `EV/EBIT`, `Organic CAGR` | Full corporate gates + `SBC` check; exempt `Montier C` (zero physical inventory) |
| 18 | `cleantech_solar_energy_tech` | `cyclical_commodity` | `FSLR`, `ENPH`, `SEDG`, `RUN` | **Mid-Cycle `EBIT/EV`**, `ROIC`, `DSI` Inflection, `FCF Conversion` | Full corporate gates + `SBC` + Peak-Cycle Margin + `> 10%` Inventory Glut alerts |

### 4. Communication Services (3 Archetypes)

| # | `archetype_id` | `sector_family` | Key Examples | Layer 3 Adapted Metrics | Layer 2 Exemptions & Solvency Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 19 | `digital_platforms_ads` | `saas_platform` | `GOOGL`, `META`, `PINS`, `RDDT`, `0700.HK`, `9888.HK`, `1024.HK` | `True FCF ex-SBC`, `Rule of X`, `Novy-Marx GP/A`, `Reverse-DCF`, `Net Buyback Yield` | **Strict `SBC/Rev` & `FCF−SBC`**; exempt `Altman`, `Beneish`, `Montier`; `NOA` uses `TA` denom |
| 20 | `streaming_gaming_media` | `saas_platform` | `NFLX`, `SPOT`, `DIS`, `EA`, `TTWO`, `RBLX`, `9999.HK`, `LYV` | `True FCF ex-SBC`, `Rule of X`, `EV/EBIT`, `ROIC`, `FCF/NI` | **Strict `SBC/Rev` & `FCF−SBC`**; exempt `Beneish`, `Montier` (content/deferred-rev distortion) |
| 21 | `telecom_cable` | `corporate_standard` | `TMUS`, `VZ`, `T`, `CMCSA`, `CHTR`, `0941.HK` | `EV/EBITDA`, `FCF Yield`, `Dividend FCF Coverage`, `Shareholder Yield` | Full corporate gates; raises `ND/EBITDA` ceiling to **`4.5x`** (`ICR ≥ 2.5x`) |

### 5. Health Care (5 Archetypes)

| # | `archetype_id` | `sector_family` | Key Examples | Layer 3 Adapted Metrics | Layer 2 Exemptions & Solvency Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 22 | `biotech_clinical` | `clinical_biotech` | Pre-profit or `R&D/Sales > 35%` biotech (`MRNA`, clinical smid-caps) | **`Cash Runway (Quarters)`**, `Net Cash / MCap (Negative EV)`, `R&D / OpEx` | Exempt from earnings/FCF/forensic ratios; **Hard Kill if `Cash Runway < 6Q`**; excluded from `compounder` filter |
| 23 | `pharma_large_commercial` | `corporate_standard` | `LLY`, `JNJ`, `ABBV`, `MRK`, `NVO`, `VRTX`, `REGN`, `AMGN`, `1093.HK` | `ROIC`, `Gross Margin`, `R&D/Sales`, `FCF/NI`, `EVEG`, `Reverse-DCF` | Full corporate gates + M&A Goodwill bloat check (`NOA` uses `TA` denom) |
| 24 | `medtech_life_science_tools` | `corporate_standard` | `ISRG`, `SYK`, `BSX`, `ABT`, `TMO`, `DHR`, `IQV`, `2269.HK` | `ROIC`, `Gross Margin`, `R&D/Sales`, `FCF/NI`, `EV/EBIT` | Full corporate gates + M&A Goodwill bloat check (`NOA` uses `TA` denom) |
| 25 | `managed_care_health_insurers` | `managed_care` | `UNH`, `ELV`, `CI`, `HUM`, `CNC`, `CVS` | **`ROE`, `FCF/NI`, `GM Stability`, `EV/EBIT`, `Reverse-DCF`** *(avoids penalizing structurally thin 3–6% op margins)* | Exempt `Altman`, `Beneish`, `Montier` (medical claims float / negative WC); `thin_margin_high_turnover` flag |
| 26 | `healthcare_providers_dist` | `corporate_standard` | `HCA`, `MCK`, `COR`, `CAH`, `DVA` | `ROIC`, `FCF/NI`, `EV/EBIT`, `Shareholder Yield` | Exempt `Altman`; `thin_margin_high_turnover` (`OpM ≥ 1.5%` floor); raises `ND/EBITDA` ceiling to **`4.5x`** |

### 6. Energy (4 Archetypes)

| # | `archetype_id` | `sector_family` | Key Examples | Layer 3 Adapted Metrics | Layer 2 Exemptions & Solvency Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 27 | `energy_integrated_ep` | `cyclical_commodity` | `XOM`, `CVX`, `COP`, `EOG`, `OXY`, `FANG`, `0883.HK` | **Mid-Cycle `EV/CFO (DACF proxy)`** & `EV/EBITDA`, `3P Shareholder Yield`, `CapEx/CFO` | Full corporate gates + Peak-Cycle Margin Guard; `ND/EBITDA` ceiling **`3.5x`** |
| 28 | `energy_midstream_pipelines` | `corporate_standard` | `EPD`, `ET`, `KMI`, `WMB`, `OKE`, `LNG` | `EV/EBITDA`, `FCF Yield`, `Dividend FCF Coverage`, `3P Shareholder Yield` | Exempt `Altman`; fee-based pipeline assets raise `ND/EBITDA` ceiling to **`5.0x`** (`ICR ≥ 2.5x`) |
| 29 | `energy_refining_downstream` | `cyclical_commodity` | `MPC`, `PSX`, `VLO`, `CCJ` | **Mid-Cycle `EBIT/EV` & `EV/EBITDA`**, `3P Shareholder Yield` | Full corporate gates + Peak-Cycle Guard; `thin_margin_high_turnover` flag |
| 30 | `energy_services_equipment` | `cyclical_commodity` | `SLB`, `HAL`, `BKR`, `NOV` | **Mid-Cycle `EBIT/EV`**, `ROIC`, `FCF/NI`, `DSI` | Full corporate gates + Peak-Cycle Margin & Inventory Bloat (`> 5%`) alerts |

### 7. Materials (4 Archetypes)

| # | `archetype_id` | `sector_family` | Key Examples | Layer 3 Adapted Metrics | Layer 2 Exemptions & Solvency Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 31 | `materials_specialty_gases` | `corporate_standard` | `LIN`, `APD`, `SHW`, `ECL`, `PPG` | Quality Compounder suite (`ROIC/ROIIC`, `GM Stability`, `FCF/NI`, `Reverse-DCF`) | Full corporate forensic suite |
| 32 | `materials_metals_mining` | `cyclical_commodity` | `FCX`, `SCCO`, `RIO`, `BHP`, `NUE`, `STLD`, `AA` | **Mid-Cycle `EV/EBITDA`**, `P/TBV`, Peer-Relative `Gross Margin`, `3P Shareholder Yield` | Full corporate gates + Mid-Cycle Leverage (`ND / Multi-Yr EBITDA`) + Inventory Bloat alert |
| 33 | `materials_precious_metals` | `cyclical_commodity` | `NEM`, `AEM`, `GOLD`, `WPM`, `FNV` | **Mid-Cycle `EV/CFO`**, `FCF Yield`, Peer-Relative `Gross Margin`, `Low Beta` | Full corporate gates + Peak-Cycle Margin Guard |
| 34 | `materials_aggregates_packaging` | `cyclical_commodity` | `VMC`, `MLM`, `CRH`, `PKG`, `BALL`, `IP`, `NTR`, `CF` | **Mid-Cycle `EBIT/EV`**, `ROIC`, `FCF/NI`, `Organic CAGR` | Full corporate gates + Peak-Cycle Margin & Inventory Bloat (`> 5%`) alerts |

### 8. Industrials (6 Archetypes)

| # | `archetype_id` | `sector_family` | Key Examples | Layer 3 Adapted Metrics | Layer 2 Exemptions & Solvency Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 35 | `industrials_aero_defense` | `corporate_standard` | `GE`, `RTX`, `LMT`, `NOC`, `GD`, `TDG`, `HWM`, `BA` | `ROIC/ROIIC`, `EV/EBIT`, `FCF/NI`, `Operating Margin` | Full corporate forensic suite + Inventory Bloat (`> 5%`) alert |
| 36 | `industrials_machinery_electrical` | `corporate_standard` | `CAT`, `DE`, `ETN`, `HON`, `PH`, `ITW`, `TT`, `VRT`, `0669.HK` | `ROIC/ROIIC`, `EV/EBIT`, `FCF/NI`, `Asset Turnover` | Full corporate forensic suite (**highest empirical accuracy**) + Inventory Bloat (`> 5%`) |
| 37 | `industrials_rail_truck_logistics` | `corporate_standard` | `UNP`, `CSX`, `NSC`, `CP`, `ODFL`, `UPS`, `FDX`, `JBHT` | `ROIC`, `Operating Ratio (1−OpM)`, `EV/EBIT`, `Shareholder Yield` | Full corporate gates; raises `ND/EBITDA` ceiling to **`4.0x`** |
| 38 | `industrials_airlines_shipping` | `cyclical_commodity` | `DAL`, `UAL`, `LUV`, `ZIM`, `MATX`, `1919.HK` | **Mid-Cycle `EBIT/EV` & `EV/EBITDA`**, `3P Shareholder Yield` | Full corporate gates + Peak-Cycle Margin Guard; raises `ND/EBITDA` ceiling to **`4.5x`** |
| 39 | `industrials_b2b_services_dist` | `corporate_standard` | `ADP`, `PAYX`, `CTAS`, `WM`, `RSG`, `CPRT`, `FAST`, `GWW`, `URI` | `ROIC/ROIIC`, `EV/EBIT`, `FCF/NI`, `Organic CAGR` | Full corporate forensic suite |
| 40 | `industrials_engineering_const` | `corporate_standard` | `PWR`, `EME`, `FIX`, `J`, `ACM`, `FLR` | `ROIC`, `FCF/NI`, `EV/EBIT`, `Organic CAGR` | Full corporate forensic suite (strict receivables/accrual check for long-term contracts) |

### 9. Consumer Discretionary (6 Archetypes)

| # | `archetype_id` | `sector_family` | Key Examples | Layer 3 Adapted Metrics | Layer 2 Exemptions & Solvency Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 41 | `ecommerce_travel_mobility` | `saas_platform` | `AMZN`, `MELI`, `BKNG`, `ABNB`, `UBER`, `DASH`, `9988.HK`, `3690.HK` | `True FCF ex-SBC`, `Rule of X`, `Novy-Marx GP/A`, `Reverse-DCF` | **Strict `SBC/Rev` & `FCF−SBC`**; exempt `Altman`, `Beneish`, `Montier` (negative-WC marketplace float) |
| 42 | `retail_specialty_offprice` | `corporate_standard` | `HD`, `LOW`, `TJX`, `ROST`, `ORLY`, `AZO`, `ULTA`, `WSM` | `DIO` / Inventory Trend, `GM Stability`, `ROIC`, `EV/EBIT`, `FCF Yield` | Inventory Bloat (`> 5%`) alert; negative-WC & buyback negative-book exemption on `Altman/Ohlson` |
| 43 | `apparel_luxury_brands` | `corporate_standard` | `NKE`, `DECK`, `LULU`, `ONON`, `RL`, `2020.HK`, `9992.HK` | `Gross Margin Stability`, `DIO`, `ROIC`, `EV/EBIT`, `FCF Yield` | Full corporate forensic gates + strict `> 5%` Inventory Bloat channel-stuffing check |
| 44 | `restaurants_hospitality_leisure` | `corporate_standard` | `MCD`, `CMG`, `SBUX`, `YUM`, `9987.HK`, `MAR`, `HLT`, `RCL`, `LVS` | `ROIC`, `EV/EBIT`, `FCF/NI`, `Shareholder Yield` | Negative-WC & buyback negative-book exemption on `Altman/Ohlson`; `ND/EBITDA` ceiling **`4.5x`** |
| 45 | `autos_ev_components` | `cyclical_commodity` | `TSLA`, `TM`, `GM`, `F`, `RIVN`, `1211.HK`, `2015.HK`, `APTV` | **Mid-Cycle `EBIT/EV`**, `DSI` Inflection, `ROIC`, `FCF Yield` | Full corporate gates + Peak-Cycle & Inventory Bloat (`> 5%`); `ND/EBITDA` ceiling **`4.5x`** |
| 46 | `homebuilders_durables` | `cyclical_commodity` | `DHI`, `LEN`, `PHM`, `NVR`, `6690.HK`, `WHR`, `SWK` | **Mid-Cycle `EBIT/EV`**, `DIO`, `ROIC`, `P/B vs. ROE` | Full corporate gates + Peak-Cycle Margin & Inventory Bloat (`> 5%`) alerts |

### 10. Consumer Staples (3 Archetypes)

| # | `archetype_id` | `sector_family` | Key Examples | Layer 3 Adapted Metrics | Layer 2 Exemptions & Solvency Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 47 | `staples_branded_cpg` | `corporate_standard` | `PG`, `KO`, `PEP`, `PM`, `MO`, `MDLZ`, `CL`, `MNST`, `9633.HK` | `Gross Margin Stability`, `ROIC`, `FCF/NI ≥ 90%`, `Dividend Growth`, `Low-Vol` | Buyback negative-book exemption on `Altman/Ohlson`; full accrual/forensic suite |
| 48 | `staples_grocery_club_retail` | `corporate_standard` | `COST`, `WMT`, `TGT`, `KR`, `SFM`, `BJ` | `ROIC`, `FCF/NI`, `EV/EBIT`, `Low-Vol`, `Dividend Growth` | Exempt `Altman`; negative-WC & buyback-equity exemption; `thin_margin_high_turnover` (`OpM ≥ 1.5%` floor) |
| 49 | `staples_agribusiness_dist` | `corporate_standard` | `SYY`, `ADM`, `BG`, `TSN`, `PFGC` | `ROIC`, `FCF/NI`, `EV/EBIT`, `Working Capital Discipline` | Full corporate gates + Inventory Bloat (`> 5%`); `thin_margin_high_turnover` (`OpM ≥ 1.5%` floor) |

### 11. Utilities (2 Archetypes)

| # | `archetype_id` | `sector_family` | Key Examples | Layer 3 Adapted Metrics | Layer 2 Exemptions & Solvency Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 50 | `utilities_regulated` | `utility_regulated` | `NEE`, `SO`, `DUK`, `AEP`, `SRE`, `AWK`, `0002.HK` | `Fwd P/E vs. ROE`, `Dividend Yield + Growth`, `Low Beta / Vol`, `CapEx/CFO` | Exempt: `FCF > 0`, `Altman`, `Ohlson`; raises `ND/EBITDA` ceiling to **`6.5x`** (`ICR ≥ 2.0x`) |
| 51 | `utilities_ipp_nuclear_renewables` | `corporate_standard` | `CEG`, `VST`, `NRG`, `TLN`, `BEP` | `EV/EBITDA`, `FCF Yield`, `ROIC`, `Organic Growth` | Exempt `Altman`; market-priced merchant power sets `ND/EBITDA` ceiling **`5.0x`** (`ICR ≥ 2.5x`) and retains `FCF > 0` |
