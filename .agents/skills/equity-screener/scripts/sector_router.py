"""Layer 4: Exhaustive 51-Archetype Institutional Sector Router & Metric Adapters.

Covers all 11 GICS sectors, 25 GICS industry groups, and ~145 Yahoo Finance industry
classifications via 51 mutually exclusive, collectively exhaustive sub-sector archetypes.

Each archetype declares a `sector_family` plus explicit Layer 2 forensic exemptions,
leverage/solvency overrides, and Layer 3 sector-specific metric lenses so downstream
engines (forensic_engine.py, playbooks.py, run_screen.py) stay 100% data-driven.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Literal

import numpy as np
import pandas as pd


SectorFamily = Literal[
    "bank_lender",
    "insurance",
    "cap_markets_asset_mgmt",
    "reit_equity",
    "reit_mortgage",
    "saas_platform",
    "cyclical_commodity",
    "clinical_biotech",
    "managed_care",
    "utility_regulated",
    "corporate_standard",
]


@dataclass(frozen=True)
class ArchetypeConfig:
    archetype_id: str
    display_name: str
    gics_sector: str
    sector_family: SectorFamily = "corporate_standard"
    # Layer 2 forensic & solvency behavior
    exempt_nd_ebitda: bool = False
    exempt_icr: bool = False
    exempt_fcf_positive: bool = False
    exempt_altman_z: bool = False
    exempt_ohlson_o: bool = False
    exempt_beneish_m: bool = False
    exempt_dechow_f: bool = False
    exempt_montier_c: bool = False
    exempt_noa_accruals: bool = False
    exempt_piotroski_f: bool = False
    exempt_chs_distress: bool = False
    noa_use_total_assets_denom: bool = False
    negative_wc_normal: bool = False
    negative_book_buyback_normal: bool = False
    sbc_critical: bool = False
    cyclical_mid_cycle: bool = False
    inventory_sensitive: bool = False
    thin_margin_high_turnover: bool = False
    # Custom leverage/solvency ceilings (override generic hard-filter defaults when higher/specific)
    max_nd_ebitda_override: float | None = None
    min_icr_override: float | None = None
    min_cash_runway_quarters: float | None = None
    # Layer 3 preferred valuation / quality / growth lens tags
    valuation_lens: str = "ev_ebit"
    quality_lens: str = "roic_fcf"
    growth_lens: str = "organic_cagr"
    notes: str = ""


def _bank_cfg(aid: str, name: str, notes: str) -> ArchetypeConfig:
    return ArchetypeConfig(
        archetype_id=aid,
        display_name=name,
        gics_sector="Financials",
        sector_family="bank_lender",
        exempt_nd_ebitda=True,
        exempt_icr=True,
        exempt_fcf_positive=True,
        exempt_altman_z=True,
        exempt_ohlson_o=True,
        exempt_beneish_m=True,
        exempt_dechow_f=True,
        exempt_montier_c=True,
        exempt_noa_accruals=True,
        exempt_piotroski_f=True,
        exempt_chs_distress=True,
        valuation_lens="p_tbv_rotce",
        quality_lens="bank_rotce_eff",
        growth_lens="eps_rev_growth",
        notes=notes,
    )


def _ins_cfg(aid: str, name: str, notes: str) -> ArchetypeConfig:
    return ArchetypeConfig(
        archetype_id=aid,
        display_name=name,
        gics_sector="Financials",
        sector_family="insurance",
        exempt_nd_ebitda=True,
        exempt_icr=True,
        exempt_fcf_positive=False,
        exempt_altman_z=True,
        exempt_ohlson_o=True,
        exempt_beneish_m=True,
        exempt_dechow_f=True,
        exempt_montier_c=True,
        exempt_noa_accruals=True,
        exempt_piotroski_f=True,
        exempt_chs_distress=True,
        valuation_lens="p_b_roe",
        quality_lens="insurance_roe_bvps",
        growth_lens="bvps_eps_growth",
        notes=notes,
    )


def _reit_eq_cfg(aid: str, name: str, max_nd: float, notes: str) -> ArchetypeConfig:
    return ArchetypeConfig(
        archetype_id=aid,
        display_name=name,
        gics_sector="Real Estate",
        sector_family="reit_equity",
        exempt_nd_ebitda=False,
        exempt_icr=False,
        exempt_fcf_positive=True,
        exempt_altman_z=True,
        exempt_ohlson_o=True,
        exempt_beneish_m=True,
        exempt_dechow_f=True,
        exempt_montier_c=True,
        exempt_noa_accruals=True,
        exempt_piotroski_f=True,
        max_nd_ebitda_override=max_nd,
        min_icr_override=2.0,
        valuation_lens="reit_ffo_caprate",
        quality_lens="reit_affo_coverage",
        growth_lens="organic_cagr",
        notes=notes,
    )


ARCHETYPES: dict[str, ArchetypeConfig] = {
    # =========================================================================
    # 1. FINANCIALS (7 Archetypes)
    # =========================================================================
    "banks_depository": _bank_cfg(
        "banks_depository",
        "Depository Banks (Money-Center, Regional, Diversified)",
        "Deposits/debt are raw material; use P/TBV vs ROTCE, ROE, Efficiency Ratio, FDIC CET1/NIM/NPLs.",
    ),
    "consumer_finance": _bank_cfg(
        "consumer_finance",
        "Consumer Finance, Credit Card & Specialty Lenders",
        "Balance-sheet lenders (AXP, COF, SYF, ALLY); use P/TBV vs ROTCE, ROE, and buyback yield.",
    ),
    "insurance_pc_re": _ins_cfg(
        "insurance_pc_re",
        "Property & Casualty and Reinsurance",
        "Short-tail underwriting cycle (PGR, CB, TRV, BRK-B); use P/B vs ROE, 3Y BVPS CAGR, underwriting margin.",
    ),
    "insurance_life_health": _ins_cfg(
        "insurance_life_health",
        "Life, Annuity & Supplemental Health Insurance",
        "Long-duration rate-sensitive spread insurers (MET, PRU, AFL, 1299.HK, 2318.HK); watch AOCI/duration & ROE.",
    ),
    "capital_markets_ib_brokers": ArchetypeConfig(
        archetype_id="capital_markets_ib_brokers",
        display_name="Investment Banks, Brokers & Crypto/Trading Venues",
        gics_sector="Financials",
        sector_family="cap_markets_asset_mgmt",
        exempt_nd_ebitda=True,
        exempt_icr=True,
        exempt_fcf_positive=True,
        exempt_altman_z=True,
        exempt_ohlson_o=True,
        exempt_beneish_m=True,
        exempt_dechow_f=True,
        exempt_montier_c=True,
        exempt_noa_accruals=True,
        exempt_piotroski_f=True,
        exempt_chs_distress=True,
        valuation_lens="p_b_roe",
        quality_lens="cap_mkts_margin_roe",
        growth_lens="eps_rev_growth",
        notes="Client cash/repo inflates balance sheets (GS, MS, IBKR, SCHW, HOOD, COIN); score P/B vs ROE & margin.",
    ),
    "asset_wealth_managers": ArchetypeConfig(
        archetype_id="asset_wealth_managers",
        display_name="Traditional & Alternative Asset / Wealth Managers & BDCs",
        gics_sector="Financials",
        sector_family="cap_markets_asset_mgmt",
        exempt_nd_ebitda=True,
        exempt_icr=True,
        exempt_fcf_positive=True,
        exempt_altman_z=True,
        exempt_ohlson_o=True,
        exempt_beneish_m=True,
        exempt_dechow_f=True,
        exempt_montier_c=True,
        exempt_noa_accruals=True,
        exempt_piotroski_f=True,
        exempt_chs_distress=True,
        valuation_lens="p_b_roe",
        quality_lens="cap_mkts_margin_roe",
        growth_lens="eps_rev_growth",
        notes="Fee-Related Earnings & AUM compounders (BLK, KKR, BX, APO, ARES, TROW, BK); watch consolidated fund debt.",
    ),
    "fintech_exchanges_info": ArchetypeConfig(
        archetype_id="fintech_exchanges_info",
        display_name="Payments Networks, Exchanges, Ratings & Insurance Brokers",
        gics_sector="Financials",
        sector_family="corporate_standard",
        exempt_beneish_m=True,
        exempt_montier_c=True,
        noa_use_total_assets_denom=True,
        negative_wc_normal=True,
        sbc_critical=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="Asset-light fee compounders (V, MA, CME, ICE, 0388.HK, SPGI, MCO, MSCI, MMC, AJG); NOT leverage-exempt.",
    ),

    # =========================================================================
    # 2. REAL ESTATE (5 Archetypes)
    # =========================================================================
    "reits_infra_digital": _reit_eq_cfg(
        "reits_infra_digital",
        "Data Center, Cell Tower & Industrial Logistics REITs",
        6.5,
        "Secular-growth digital/logistics REITs (EQIX, DLR, AMT, CCI, PLD); lower maintenance CapEx leakage.",
    ),
    "reits_residential_healthcare": _reit_eq_cfg(
        "reits_residential_healthcare",
        "Residential, Self-Storage & Healthcare REITs",
        6.5,
        "Demographic/recurring REITs (AVB, EQR, PSA, EXR, WELL, VTR); stable occupancy & AFFO payout.",
    ),
    "reits_retail_office_specialty": _reit_eq_cfg(
        "reits_retail_office_specialty",
        "Retail, Net Lease, Office, Hotel & Diversified REITs",
        7.0,
        "CapEx/TI-intensive REITs (O, SPG, VICI, BXP, HST); watch AFFO payout & refinancing leverage closely.",
    ),
    "reits_mortgage": ArchetypeConfig(
        archetype_id="reits_mortgage",
        display_name="Mortgage REITs (mREITs)",
        gics_sector="Real Estate",
        sector_family="reit_mortgage",
        exempt_nd_ebitda=True,
        exempt_icr=True,
        exempt_fcf_positive=True,
        exempt_altman_z=True,
        exempt_ohlson_o=True,
        exempt_beneish_m=True,
        exempt_dechow_f=True,
        exempt_montier_c=True,
        exempt_noa_accruals=True,
        exempt_piotroski_f=True,
        exempt_chs_distress=True,
        valuation_lens="p_tbv_rotce",
        quality_lens="bank_rotce_eff",
        growth_lens="eps_rev_growth",
        notes="Levered MBS/CRE spread vehicles (NLY, AGNC, STWD); evaluate like spread lenders on P/TBV & book stability.",
    ),
    "real_estate_services_dev": ArchetypeConfig(
        archetype_id="real_estate_services_dev",
        display_name="Real Estate Brokerage, Services & Property Developers",
        gics_sector="Real Estate",
        sector_family="corporate_standard",
        cyclical_mid_cycle=True,
        inventory_sensitive=True,
        max_nd_ebitda_override=4.5,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="Non-REIT real estate services & developers (CBRE, JLL, CSGP, 1109.HK, 0016.HK); full corporate accounting.",
    ),

    # =========================================================================
    # 3. INFORMATION TECHNOLOGY (6 Archetypes)
    # =========================================================================
    "saas_cloud_software": ArchetypeConfig(
        archetype_id="saas_cloud_software",
        display_name="SaaS, Cloud Software, Cybersecurity & EDA",
        gics_sector="Technology",
        sector_family="saas_platform",
        exempt_beneish_m=True,
        exempt_montier_c=True,
        exempt_altman_z=True,
        noa_use_total_assets_denom=True,
        negative_wc_normal=True,
        sbc_critical=True,
        valuation_lens="saas_rule_of_x",
        quality_lens="saas_true_fcf_gm",
        growth_lens="saas_rule_of_x",
        notes="Upfront deferred revenue creates negative WC; enforce SBC/Rev & True FCF ex-SBC, Rule of 40/X, EV/GP.",
    ),
    "semis_design_fabless": ArchetypeConfig(
        archetype_id="semis_design_fabless",
        display_name="Semiconductors (Fabless, Analog, Foundry & Memory)",
        gics_sector="Technology",
        sector_family="cyclical_commodity",
        sbc_critical=True,
        cyclical_mid_cycle=True,
        inventory_sensitive=True,
        valuation_lens="mid_cycle_ev_ebit",
        quality_lens="roic_gm_rd",
        growth_lens="multi_year_cagr_dsi",
        notes="NVDA, AVGO, AMD, TXN, ADI, MU, TSM, 0981.HK; avoid peak-cycle P/E trap via mid-cycle EBIT/EV & DSI.",
    ),
    "semis_equipment_wfe": ArchetypeConfig(
        archetype_id="semis_equipment_wfe",
        display_name="Semiconductor Equipment (WFE) & Materials",
        gics_sector="Technology",
        sector_family="cyclical_commodity",
        sbc_critical=True,
        cyclical_mid_cycle=True,
        inventory_sensitive=True,
        valuation_lens="mid_cycle_ev_ebit",
        quality_lens="roic_gm_rd",
        growth_lens="multi_year_cagr_dsi",
        notes="ASML, KLAC, AMAT, LRCX, TER; high-ROIC oligopolies with cyclical WFE capex & service annuity floors.",
    ),
    "tech_hardware_components": ArchetypeConfig(
        archetype_id="tech_hardware_components",
        display_name="Tech Hardware, Networking, Components & Instruments",
        gics_sector="Technology",
        sector_family="corporate_standard",
        inventory_sensitive=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="AAPL, ANET, CSCO, DELL, APH, GLW, KEYS, 1810.HK; watch M&A asset spikes & working-capital cycles.",
    ),
    "it_services_consulting": ArchetypeConfig(
        archetype_id="it_services_consulting",
        display_name="IT Services, Systems Integration & Tech Consulting",
        gics_sector="Technology",
        sector_family="corporate_standard",
        exempt_montier_c=True,  # zero physical inventory
        sbc_critical=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="People/utilization businesses (ACN, IBM, CTSH, INFY, EPAM, IT); evaluate FCF/NI, ROIC, organic growth.",
    ),
    "cleantech_solar_energy_tech": ArchetypeConfig(
        archetype_id="cleantech_solar_energy_tech",
        display_name="Solar, Inverters, Grid Storage & Clean Energy Hardware",
        gics_sector="Technology",
        sector_family="cyclical_commodity",
        cyclical_mid_cycle=True,
        inventory_sensitive=True,
        sbc_critical=True,
        valuation_lens="mid_cycle_ev_ebit",
        quality_lens="roic_fcf",
        growth_lens="multi_year_cagr_dsi",
        notes="FSLR, ENPH, SEDG, RUN; rate/policy-sensitive hardware cycles; monitor inventory bloat & cash conversion.",
    ),

    # =========================================================================
    # 4. COMMUNICATION SERVICES (3 Archetypes)
    # =========================================================================
    "digital_platforms_ads": ArchetypeConfig(
        archetype_id="digital_platforms_ads",
        display_name="Digital Advertising, Search & Social Platforms",
        gics_sector="Communication Services",
        sector_family="saas_platform",
        exempt_altman_z=True,
        exempt_beneish_m=True,
        exempt_montier_c=True,
        noa_use_total_assets_denom=True,
        negative_wc_normal=True,
        sbc_critical=True,
        valuation_lens="platform_ev_gp_fcf",
        quality_lens="saas_true_fcf_gm",
        growth_lens="saas_rule_of_x",
        notes="GOOGL, META, PINS, RDDT, 0700.HK, 9888.HK, 1024.HK; track True FCF ex-SBC, GP/A & CapEx ROIIC.",
    ),
    "streaming_gaming_media": ArchetypeConfig(
        archetype_id="streaming_gaming_media",
        display_name="Streaming, Video Games, Entertainment & Publishing",
        gics_sector="Communication Services",
        sector_family="saas_platform",
        exempt_beneish_m=True,
        exempt_montier_c=True,
        noa_use_total_assets_denom=True,
        negative_wc_normal=True,
        sbc_critical=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="NFLX, SPOT, DIS, EA, TTWO, RBLX, 9999.HK, LYV; compare content/dev cash outflow vs GAAP amortization.",
    ),
    "telecom_cable": ArchetypeConfig(
        archetype_id="telecom_cable",
        display_name="Telecom Carriers, Wireless & Broadband Cable",
        gics_sector="Communication Services",
        sector_family="corporate_standard",
        max_nd_ebitda_override=4.5,
        min_icr_override=2.5,
        valuation_lens="ev_ebitda_fcf",
        quality_lens="fcf_div_coverage",
        growth_lens="organic_cagr",
        notes="TMUS, VZ, T, CMCSA, CHTR, 0941.HK; contracted cash flows allow ND/EBITDA <= 4.5x, check FCF div coverage.",
    ),

    # =========================================================================
    # 5. HEALTH CARE (5 Archetypes)
    # =========================================================================
    "biotech_clinical": ArchetypeConfig(
        archetype_id="biotech_clinical",
        display_name="Clinical-Stage & Pre-Profit Biotech",
        gics_sector="Health Care",
        sector_family="clinical_biotech",
        exempt_nd_ebitda=True,
        exempt_icr=True,
        exempt_fcf_positive=True,
        exempt_altman_z=True,
        exempt_ohlson_o=True,
        exempt_beneish_m=True,
        exempt_dechow_f=True,
        exempt_montier_c=True,
        exempt_noa_accruals=True,
        exempt_piotroski_f=True,
        exempt_chs_distress=True,
        min_cash_runway_quarters=6.0,
        valuation_lens="biotech_runway_netcash",
        quality_lens="biotech_runway_rd",
        growth_lens="momentum_catalyst",
        notes="Pre-profit/heavy-R&D clinical names (MRNA, clinical smid-caps); hard Cash Runway >= 6Q & Net Cash/MCap.",
    ),
    "pharma_large_commercial": ArchetypeConfig(
        archetype_id="pharma_large_commercial",
        display_name="Large Pharma & Commercial Profitable Biotech",
        gics_sector="Health Care",
        sector_family="corporate_standard",
        noa_use_total_assets_denom=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_gm_rd",
        growth_lens="organic_cagr",
        notes="LLY, JNJ, ABBV, MRK, NVO, VRTX, REGN, AMGN, 1093.HK; high GM, R&D reinvestment & M&A goodwill scrutiny.",
    ),
    "medtech_life_science_tools": ArchetypeConfig(
        archetype_id="medtech_life_science_tools",
        display_name="MedTech Devices, Diagnostics, Life-Science Tools & CROs",
        gics_sector="Health Care",
        sector_family="corporate_standard",
        noa_use_total_assets_denom=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_gm_rd",
        growth_lens="organic_cagr",
        notes="ISRG, SYK, BSX, ABT, TMO, DHR, IQV, 2269.HK; recurring consumables, ROIC incl/ex-goodwill, FCF/NI.",
    ),
    "managed_care_health_insurers": ArchetypeConfig(
        archetype_id="managed_care_health_insurers",
        display_name="Managed Care Plans & Health Benefit Managers",
        gics_sector="Health Care",
        sector_family="managed_care",
        exempt_altman_z=True,
        exempt_beneish_m=True,
        exempt_montier_c=True,
        noa_use_total_assets_denom=True,
        negative_wc_normal=True,
        thin_margin_high_turnover=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="managed_care_roe_fcf",
        growth_lens="organic_cagr",
        notes="UNH, ELV, CI, HUM, CNC, CVS; low 3–6% op margins by design, score on ROE, FCF/NI, EV/EBIT & stability.",
    ),
    "healthcare_providers_dist": ArchetypeConfig(
        archetype_id="healthcare_providers_dist",
        display_name="Hospitals, Outpatient Clinics & Healthcare Distributors",
        gics_sector="Health Care",
        sector_family="corporate_standard",
        exempt_altman_z=True,
        negative_wc_normal=True,
        thin_margin_high_turnover=True,
        max_nd_ebitda_override=4.5,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="HCA, MCK, COR, CAH, DVA; thin-margin/high-turnover logistics or facility leverage; focus on ROIC & FCF.",
    ),

    # =========================================================================
    # 6. ENERGY (4 Archetypes)
    # =========================================================================
    "energy_integrated_ep": ArchetypeConfig(
        archetype_id="energy_integrated_ep",
        display_name="Integrated Oil & Gas and Upstream E&P",
        gics_sector="Energy",
        sector_family="cyclical_commodity",
        cyclical_mid_cycle=True,
        max_nd_ebitda_override=3.5,
        valuation_lens="mid_cycle_ev_cfo",
        quality_lens="energy_discipline_sy",
        growth_lens="shareholder_yield_fcf",
        notes="XOM, CVX, COP, EOG, OXY, FANG, 0883.HK; mid-cycle EV/CFO (DACF proxy), 3P Shareholder Yield & CapEx discipline.",
    ),
    "energy_midstream_pipelines": ArchetypeConfig(
        archetype_id="energy_midstream_pipelines",
        display_name="Oil & Gas Midstream, Pipelines & LNG Infrastructure",
        gics_sector="Energy",
        sector_family="corporate_standard",
        exempt_altman_z=True,
        max_nd_ebitda_override=5.0,
        min_icr_override=2.5,
        valuation_lens="ev_ebitda_fcf",
        quality_lens="fcf_div_coverage",
        growth_lens="shareholder_yield_fcf",
        notes="EPD, ET, KMI, WMB, OKE, LNG; fee-based contracted infrastructure supporting ND/EBITDA <= 5.0x & cash yield.",
    ),
    "energy_refining_downstream": ArchetypeConfig(
        archetype_id="energy_refining_downstream",
        display_name="Oil & Gas Refining, Marketing & Coal/Uranium",
        gics_sector="Energy",
        sector_family="cyclical_commodity",
        cyclical_mid_cycle=True,
        thin_margin_high_turnover=True,
        valuation_lens="mid_cycle_ev_ebit",
        quality_lens="energy_discipline_sy",
        growth_lens="shareholder_yield_fcf",
        notes="MPC, PSX, VLO, CCJ; hyper-cyclical crack spreads/commodities; rely on mid-cycle EV/EBITDA & net buybacks.",
    ),
    "energy_services_equipment": ArchetypeConfig(
        archetype_id="energy_services_equipment",
        display_name="Oilfield Services, Drilling & Energy Equipment",
        gics_sector="Energy",
        sector_family="cyclical_commodity",
        cyclical_mid_cycle=True,
        inventory_sensitive=True,
        valuation_lens="mid_cycle_ev_ebit",
        quality_lens="roic_fcf",
        growth_lens="multi_year_cagr_dsi",
        notes="SLB, HAL, BKR, NOV; high-beta upstream capex cycle; use mid-cycle EBIT/EV & FCF conversion.",
    ),

    # =========================================================================
    # 7. MATERIALS (4 Archetypes)
    # =========================================================================
    "materials_specialty_gases": ArchetypeConfig(
        archetype_id="materials_specialty_gases",
        display_name="Industrial Gases, Coatings & Specialty Chemicals",
        gics_sector="Materials",
        sector_family="corporate_standard",
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="LIN, APD, SHW, ECL, PPG; pricing-power oligopolies scored as quality compounders, not commodity miners.",
    ),
    "materials_metals_mining": ArchetypeConfig(
        archetype_id="materials_metals_mining",
        display_name="Base Metals, Copper, Steel, Aluminum & Diversified Mining",
        gics_sector="Materials",
        sector_family="cyclical_commodity",
        cyclical_mid_cycle=True,
        inventory_sensitive=True,
        valuation_lens="mid_cycle_ev_ebit",
        quality_lens="mining_cost_curve_sy",
        growth_lens="shareholder_yield_fcf",
        notes="FCX, SCCO, RIO, BHP, NUE, STLD, AA; mid-cycle EV/EBITDA, P/TBV, peer-relative gross margin cost curve.",
    ),
    "materials_precious_metals": ArchetypeConfig(
        archetype_id="materials_precious_metals",
        display_name="Gold, Silver & Precious Metal Royalties/Streamers",
        gics_sector="Materials",
        sector_family="cyclical_commodity",
        cyclical_mid_cycle=True,
        valuation_lens="mid_cycle_ev_cfo",
        quality_lens="mining_cost_curve_sy",
        growth_lens="shareholder_yield_fcf",
        notes="NEM, AEM, GOLD, WPM, FNV; counter-cyclical macro hedge, low beta, focus on FCF yield & cost-curve margins.",
    ),
    "materials_aggregates_packaging": ArchetypeConfig(
        archetype_id="materials_aggregates_packaging",
        display_name="Construction Aggregates, Cement, Packaging, Paper & Ag Inputs",
        gics_sector="Materials",
        sector_family="cyclical_commodity",
        cyclical_mid_cycle=True,
        inventory_sensitive=True,
        valuation_lens="mid_cycle_ev_ebit",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="VMC, MLM, CRH, PKG, BALL, IP, NTR, CF, MOS; local-monopoly aggregates vs cyclical packaging & fertilizers.",
    ),

    # =========================================================================
    # 8. INDUSTRIALS (6 Archetypes)
    # =========================================================================
    "industrials_aero_defense": ArchetypeConfig(
        archetype_id="industrials_aero_defense",
        display_name="Aerospace & Defense Primes and Aftermarket",
        gics_sector="Industrials",
        sector_family="corporate_standard",
        inventory_sensitive=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="GE, RTX, LMT, NOC, GD, TDG, HWM, BA; long-cycle defense/aftermarket moats; check FCF/NI & debt coverage.",
    ),
    "industrials_machinery_electrical": ArchetypeConfig(
        archetype_id="industrials_machinery_electrical",
        display_name="Heavy Machinery, Electrical/Grid, HVAC & Industrial Automation",
        gics_sector="Industrials",
        sector_family="corporate_standard",
        inventory_sensitive=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="CAT, DE, ETN, HON, PH, ITW, TT, VRT, EMR, ROK, 0669.HK; highest forensic reliability + ROIC/ROIIC.",
    ),
    "industrials_rail_truck_logistics": ArchetypeConfig(
        archetype_id="industrials_rail_truck_logistics",
        display_name="Railroads, Trucking, Parcel & Freight Logistics",
        gics_sector="Industrials",
        sector_family="corporate_standard",
        max_nd_ebitda_override=4.0,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="UNP, CSX, NSC, CP, ODFL, UPS, FDX, JBHT; Operating Ratio (1 - OpM), ROIC, CapEx discipline & buybacks.",
    ),
    "industrials_airlines_shipping": ArchetypeConfig(
        archetype_id="industrials_airlines_shipping",
        display_name="Airlines & Maritime Shipping / Tankers / Containers",
        gics_sector="Industrials",
        sector_family="cyclical_commodity",
        cyclical_mid_cycle=True,
        max_nd_ebitda_override=4.5,
        valuation_lens="mid_cycle_ev_ebit",
        quality_lens="energy_discipline_sy",
        growth_lens="shareholder_yield_fcf",
        notes="DAL, UAL, LUV, ZIM, MATX, 1919.HK; extreme fleet/fuel cyclicality & lease leverage; use mid-cycle EV/EBIT.",
    ),
    "industrials_b2b_services_dist": ArchetypeConfig(
        archetype_id="industrials_b2b_services_dist",
        display_name="B2B Services, Industrial Distribution, Waste & Equipment Rental",
        gics_sector="Industrials",
        sector_family="corporate_standard",
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="ADP, PAYX, CTAS, WM, RSG, CPRT, FAST, GWW, URI, ROL; recurring B2B route-density compounders.",
    ),
    "industrials_engineering_const": ArchetypeConfig(
        archetype_id="industrials_engineering_const",
        display_name="Engineering, EPC Infrastructure & Specialty Contracting",
        gics_sector="Industrials",
        sector_family="corporate_standard",
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="PWR, EME, FIX, J, ACM, FLR; watch project accruals/receivables (DSO) & cash conversion.",
    ),

    # =========================================================================
    # 9. CONSUMER DISCRETIONARY (6 Archetypes)
    # =========================================================================
    "ecommerce_travel_mobility": ArchetypeConfig(
        archetype_id="ecommerce_travel_mobility",
        display_name="E-Commerce, Online Travel & Ride-Hailing / Delivery",
        gics_sector="Consumer Discretionary",
        sector_family="saas_platform",
        exempt_altman_z=True,
        exempt_beneish_m=True,
        exempt_montier_c=True,
        noa_use_total_assets_denom=True,
        negative_wc_normal=True,
        sbc_critical=True,
        valuation_lens="platform_ev_gp_fcf",
        quality_lens="saas_true_fcf_gm",
        growth_lens="saas_rule_of_x",
        notes="AMZN, MELI, BKNG, ABNB, UBER, DASH, 9988.HK, 3690.HK, 9618.HK; negative-WC marketplaces & True FCF ex-SBC.",
    ),
    "retail_specialty_offprice": ArchetypeConfig(
        archetype_id="retail_specialty_offprice",
        display_name="Home Improvement, Off-Price, Auto Parts & Specialty Retail",
        gics_sector="Consumer Discretionary",
        sector_family="corporate_standard",
        inventory_sensitive=True,
        negative_book_buyback_normal=True,
        negative_wc_normal=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="retail_roic_dio",
        growth_lens="organic_cagr",
        notes="HD, LOW, TJX, ROST, BURL, ORLY, AZO, ULTA, WSM; inventory/DIO discipline + buyback negative-equity exemption.",
    ),
    "apparel_luxury_brands": ArchetypeConfig(
        archetype_id="apparel_luxury_brands",
        display_name="Apparel, Footwear, Sporting Goods & Luxury Brands",
        gics_sector="Consumer Discretionary",
        sector_family="corporate_standard",
        inventory_sensitive=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="retail_roic_dio",
        growth_lens="organic_cagr",
        notes="NKE, DECK, LULU, ONON, RL, 2020.HK, 9992.HK; brand Gross Margin power + strict DIO channel-stuffing check.",
    ),
    "restaurants_hospitality_leisure": ArchetypeConfig(
        archetype_id="restaurants_hospitality_leisure",
        display_name="Restaurants, Franchisors, Hotels, Cruises & Gaming",
        gics_sector="Consumer Discretionary",
        sector_family="corporate_standard",
        negative_book_buyback_normal=True,
        negative_wc_normal=True,
        max_nd_ebitda_override=4.5,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="MCD, CMG, SBUX, YUM, 9987.HK, MAR, HLT, RCL, LVS; franchisors run negative book equity from buybacks.",
    ),
    "autos_ev_components": ArchetypeConfig(
        archetype_id="autos_ev_components",
        display_name="Automakers, EV Manufacturers & Auto Parts Suppliers",
        gics_sector="Consumer Discretionary",
        sector_family="cyclical_commodity",
        cyclical_mid_cycle=True,
        inventory_sensitive=True,
        max_nd_ebitda_override=4.5,
        valuation_lens="mid_cycle_ev_ebit",
        quality_lens="roic_fcf",
        growth_lens="multi_year_cagr_dsi",
        notes="TSLA, TM, GM, F, RIVN, 1211.HK, 2015.HK, APTV; capital-intensive cycles; watch captive finance debt & inventory.",
    ),
    "homebuilders_durables": ArchetypeConfig(
        archetype_id="homebuilders_durables",
        display_name="Homebuilders, Furnishings & Household Durables",
        gics_sector="Consumer Discretionary",
        sector_family="cyclical_commodity",
        cyclical_mid_cycle=True,
        inventory_sensitive=True,
        valuation_lens="mid_cycle_ev_ebit",
        quality_lens="retail_roic_dio",
        growth_lens="organic_cagr",
        notes="DHI, LEN, PHM, NVR, 6690.HK, WHR, SWK; rate-sensitive cycles, P/B vs ROE, land/inventory turnover.",
    ),

    # =========================================================================
    # 10. CONSUMER STAPLES (3 Archetypes)
    # =========================================================================
    "staples_branded_cpg": ArchetypeConfig(
        archetype_id="staples_branded_cpg",
        display_name="Branded Beverages, Household, Packaged Food & Tobacco",
        gics_sector="Consumer Staples",
        sector_family="corporate_standard",
        negative_book_buyback_normal=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="staples_gm_fcf_div",
        growth_lens="organic_cagr",
        notes="PG, KO, PEP, PM, MO, MDLZ, CL, MNST, 9633.HK, 0291.HK; pricing-power GM stability, FCF/NI >= 90%, dividends.",
    ),
    "staples_grocery_club_retail": ArchetypeConfig(
        archetype_id="staples_grocery_club_retail",
        display_name="Warehouse Clubs, Mass Merchandisers & Grocery Retail",
        gics_sector="Consumer Staples",
        sector_family="corporate_standard",
        exempt_altman_z=True,
        negative_wc_normal=True,
        negative_book_buyback_normal=True,
        thin_margin_high_turnover=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="COST, WMT, TGT, KR, SFM, BJ; thin 2–5% op margins offset by negative WC & ultra-high inventory turns.",
    ),
    "staples_agribusiness_dist": ArchetypeConfig(
        archetype_id="staples_agribusiness_dist",
        display_name="Food Distribution & Agribusiness / Protein Processing",
        gics_sector="Consumer Staples",
        sector_family="corporate_standard",
        inventory_sensitive=True,
        thin_margin_high_turnover=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="SYY, ADM, BG, TSN, PFGC; thin spread/distribution margins, working-capital discipline & ROIC.",
    ),

    # =========================================================================
    # 11. UTILITIES (2 Archetypes)
    # =========================================================================
    "utilities_regulated": ArchetypeConfig(
        archetype_id="utilities_regulated",
        display_name="Regulated Electric, Gas & Water Utilities",
        gics_sector="Utilities",
        sector_family="utility_regulated",
        exempt_fcf_positive=True,
        exempt_ohlson_o=True,
        exempt_altman_z=True,
        max_nd_ebitda_override=6.5,
        min_icr_override=2.0,
        valuation_lens="utility_pe_roe_div",
        quality_lens="fcf_div_coverage",
        growth_lens="eps_rev_growth",
        notes="NEE, SO, DUK, AEP, SRE, AWK, 0002.HK; regulated rate-base CapEx allows ND/EBITDA <= 6.5x; low beta & dividends.",
    ),
    "utilities_ipp_nuclear_renewables": ArchetypeConfig(
        archetype_id="utilities_ipp_nuclear_renewables",
        display_name="Independent Power Producers, Nuclear & Merchant Renewables",
        gics_sector="Utilities",
        sector_family="corporate_standard",
        exempt_altman_z=True,
        max_nd_ebitda_override=5.0,
        min_icr_override=2.5,
        valuation_lens="ev_ebitda_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="CEG, VST, NRG, TLN, BEP; market-priced power/AI grid demand; score on EV/EBITDA, FCF yield & growth.",
    ),
}

# Explicit ticker overrides for multi-business conglomerates or ambiguous Yahoo industry labels
TICKER_ARCHETYPE_OVERRIDES: dict[str, str] = {
    "BRK-B": "insurance_pc_re",
    "BRK-A": "insurance_pc_re",
    "V": "fintech_exchanges_info",
    "MA": "fintech_exchanges_info",
    "PYPL": "fintech_exchanges_info",
    "FIS": "fintech_exchanges_info",
    "FI": "fintech_exchanges_info",
    "TOST": "fintech_exchanges_info",
    "SQ": "fintech_exchanges_info",
    "XYZ": "fintech_exchanges_info",
    "SPGI": "fintech_exchanges_info",
    "MCO": "fintech_exchanges_info",
    "MSCI": "fintech_exchanges_info",
    "VRSK": "fintech_exchanges_info",
    "CME": "fintech_exchanges_info",
    "ICE": "fintech_exchanges_info",
    "NDAQ": "fintech_exchanges_info",
    "CBOE": "fintech_exchanges_info",
    "TW": "fintech_exchanges_info",
    "MKTX": "fintech_exchanges_info",
    "GPN": "fintech_exchanges_info",
    "FDS": "fintech_exchanges_info",
    "EFX": "fintech_exchanges_info",
    "TRU": "fintech_exchanges_info",
    "0388.HK": "fintech_exchanges_info",
    "MMC": "fintech_exchanges_info",
    "AJG": "fintech_exchanges_info",
    "AON": "fintech_exchanges_info",
    "AXP": "consumer_finance",
    "COF": "consumer_finance",
    "SYF": "consumer_finance",
    "BLK": "asset_wealth_managers",
    "KKR": "asset_wealth_managers",
    "BX": "asset_wealth_managers",
    "APO": "asset_wealth_managers",
    "ARES": "asset_wealth_managers",
    "TROW": "asset_wealth_managers",
    "BK": "asset_wealth_managers",
    "GS": "capital_markets_ib_brokers",
    "MS": "capital_markets_ib_brokers",
    "IBKR": "capital_markets_ib_brokers",
    "SCHW": "capital_markets_ib_brokers",
    "HOOD": "capital_markets_ib_brokers",
    "COIN": "capital_markets_ib_brokers",
    "AMZN": "ecommerce_travel_mobility",
    "MELI": "ecommerce_travel_mobility",
    "BKNG": "ecommerce_travel_mobility",
    "ABNB": "ecommerce_travel_mobility",
    "UBER": "ecommerce_travel_mobility",
    "DASH": "ecommerce_travel_mobility",
    "LYFT": "ecommerce_travel_mobility",
    "GRAB": "ecommerce_travel_mobility",
    "9988.HK": "ecommerce_travel_mobility",
    "3690.HK": "ecommerce_travel_mobility",
    "9618.HK": "ecommerce_travel_mobility",
    "9961.HK": "ecommerce_travel_mobility",
    "RCL": "restaurants_hospitality_leisure",
    "CCL": "restaurants_hospitality_leisure",
    "NCLH": "restaurants_hospitality_leisure",
    "2020.HK": "apparel_luxury_brands",
    "2331.HK": "apparel_luxury_brands",
    "EQIX": "reits_infra_digital",
    "DLR": "reits_infra_digital",
    "AMT": "reits_infra_digital",
    "CCI": "reits_infra_digital",
    "SBAC": "reits_infra_digital",
    "IRM": "reits_infra_digital",
    "PSA": "reits_residential_healthcare",
    "EXR": "reits_residential_healthcare",
    "CUBE": "reits_residential_healthcare",
    "NSA": "reits_residential_healthcare",
    "0700.HK": "digital_platforms_ads",
    "9888.HK": "digital_platforms_ads",
    "1024.HK": "digital_platforms_ads",
    "9999.HK": "streaming_gaming_media",
    "9626.HK": "streaming_gaming_media",
    "LIN": "materials_specialty_gases",
    "APD": "materials_specialty_gases",
    "SHW": "materials_specialty_gases",
    "ECL": "materials_specialty_gases",
    "CEG": "utilities_ipp_nuclear_renewables",
    "VST": "utilities_ipp_nuclear_renewables",
    "NRG": "utilities_ipp_nuclear_renewables",
    "ADP": "industrials_b2b_services_dist",
    "PAYX": "industrials_b2b_services_dist",
}

# Exhaustive ordered substring match rules covering ~145 official Yahoo Finance industry strings
_INDUSTRY_RULES: list[tuple[tuple[str, ...], str]] = [
    # Financials
    (("banks - ", "banks—", "banks-", "regional bank", "money center", "diversified bank"), "banks_depository"),
    (("credit services", "consumer finance", "mortgage finance"), "consumer_finance"),
    (("insurance brokers",), "fintech_exchanges_info"),
    (("insurance - life", "insurance—life", "life insurance"), "insurance_life_health"),
    (("insurance - property", "insurance—property", "insurance - reinsurance", "insurance—reinsurance", "insurance - specialty", "insurance—specialty", "insurance - diversified", "insurance—diversified", "insurance"), "insurance_pc_re"),
    (("financial data", "stock exchange", "exchanges", "payment"), "fintech_exchanges_info"),
    (("asset management", "wealth management"), "asset_wealth_managers"),
    (("capital markets", "investment banking", "brokerage", "financial conglomerates", "shell companies"), "capital_markets_ib_brokers"),

    # Real Estate (most specific REIT subtypes first!)
    (("reit - mortgage", "reit—mortgage", "mortgage reit"), "reits_mortgage"),
    (("reit - industrial", "reit—industrial", "data center", "tower"), "reits_infra_digital"),
    (("reit - residential", "reit—residential", "reit - healthcare", "reit—healthcare", "self-storage", "self storage"), "reits_residential_healthcare"),
    (("reit - ", "reit—", "reit"), "reits_retail_office_specialty"),
    (("real estate services", "real estate - development", "real estate—development", "real estate - diversified", "real estate—diversified", "real estate"), "real_estate_services_dev"),

    # Information Technology
    (("semiconductor equipment",), "semis_equipment_wfe"),
    (("semiconductor",), "semis_design_fabless"),
    (("solar", "clean energy", "fuel cell"), "cleantech_solar_energy_tech"),
    (("information technology services", "it services"), "it_services_consulting"),
    (("software - infrastructure", "software—infrastructure", "software - application", "software—application", "software"), "saas_cloud_software"),
    (("electronic components", "computer hardware", "communication equipment", "consumer electronics", "scientific & technical instruments", "electronics & computer distribution"), "tech_hardware_components"),

    # Communication Services
    (("telecom", "wireless", "cable"), "telecom_cable"),
    (("electronic gaming", "entertainment", "broadcasting", "publishing", "advertising agencies"), "streaming_gaming_media"),
    (("internet content", "interactive media"), "digital_platforms_ads"),

    # Health Care
    (("biotechnology",), "biotech_clinical"),  # dynamically refined to pharma_large_commercial if profitable & R&D <= 35%
    (("healthcare plans", "health care plans", "managed care"), "managed_care_health_insurers"),
    (("medical care facilities", "medical distribution", "pharmaceutical retailers"), "healthcare_providers_dist"),
    (("medical devices", "medical instruments", "diagnostics & research", "health information services"), "medtech_life_science_tools"),
    (("drug manufacturers", "pharmaceutical"), "pharma_large_commercial"),

    # Energy
    (("oil & gas midstream", "midstream", "pipelines"), "energy_midstream_pipelines"),
    (("oil & gas refining", "refining & marketing", "thermal coal", "uranium"), "energy_refining_downstream"),
    (("oil & gas equipment", "oilfield", "oil & gas drilling"), "energy_services_equipment"),
    (("oil & gas integrated", "oil & gas e&p", "oil & gas"), "energy_integrated_ep"),

    # Materials
    (("gold", "silver", "precious metals"), "materials_precious_metals"),
    (("specialty chemicals", "industrial gases", "coatings"), "materials_specialty_gases"),
    (("copper", "steel", "aluminum", "other industrial metals", "coking coal", "metals", "mining"), "materials_metals_mining"),
    (("building materials", "paper & paper products", "lumber & wood", "packaging & containers", "agricultural inputs", "chemicals"), "materials_aggregates_packaging"),

    # Industrials
    (("aerospace & defense", "aerospace", "defense"), "industrials_aero_defense"),
    (("airlines", "marine shipping", "airports & air services"), "industrials_airlines_shipping"),
    (("railroads", "trucking", "integrated freight & logistics", "freight"), "industrials_rail_truck_logistics"),
    (("engineering & construction", "infrastructure operations"), "industrials_engineering_const"),
    (("waste management", "industrial distribution", "specialty business services", "staffing & employment", "rental & leasing", "security & protection", "consulting", "business equipment", "pollution & treatment"), "industrials_b2b_services_dist"),
    (("specialty industrial machinery", "farm & heavy construction", "electrical equipment", "building products & equipment", "tools & accessories", "metal fabrication", "conglomerates", "industrial"), "industrials_machinery_electrical"),

    # Consumer Discretionary
    (("internet retail", "travel services"), "ecommerce_travel_mobility"),
    (("auto manufacturers", "auto parts", "auto & truck dealerships", "recreational vehicles"), "autos_ev_components"),
    (("residential construction", "furnishings, fixtures & appliances", "homebuilding"), "homebuilders_durables"),
    (("restaurants", "lodging", "resorts & casinos", "gambling", "leisure"), "restaurants_hospitality_leisure"),
    (("apparel manufacturing", "footwear & accessories", "luxury goods", "textile manufacturing"), "apparel_luxury_brands"),
    (("home improvement retail", "apparel retail", "specialty retail", "department stores", "personal services", "retail"), "retail_specialty_offprice"),

    # Consumer Staples
    (("grocery stores", "discount stores", "hypermarkets"), "staples_grocery_club_retail"),
    (("food distribution", "farm products", "agribusiness"), "staples_agribusiness_dist"),
    (("beverages", "household & personal products", "packaged foods", "confectioners", "tobacco", "education & training"), "staples_branded_cpg"),

    # Utilities
    (("utilities - independent power", "utilities—independent power", "utilities - renewable", "utilities—renewable", "independent power"), "utilities_ipp_nuclear_renewables"),
    (("utilities - regulated", "utilities—regulated", "utilities - diversified", "utilities—diversified", "utilities"), "utilities_regulated"),
]

_SECTOR_FALLBACK: dict[str, str] = {
    "financial services": "capital_markets_ib_brokers",
    "financials": "capital_markets_ib_brokers",
    "real estate": "reits_retail_office_specialty",
    "technology": "tech_hardware_components",
    "information technology": "tech_hardware_components",
    "communication services": "digital_platforms_ads",
    "healthcare": "pharma_large_commercial",
    "health care": "pharma_large_commercial",
    "energy": "energy_integrated_ep",
    "basic materials": "materials_metals_mining",
    "materials": "materials_metals_mining",
    "industrials": "industrials_machinery_electrical",
    "consumer cyclical": "retail_specialty_offprice",
    "consumer discretionary": "retail_specialty_offprice",
    "consumer defensive": "staples_branded_cpg",
    "consumer staples": "staples_branded_cpg",
    "utilities": "utilities_regulated",
}


def classify_archetype(
    ticker: str,
    sector: str | None,
    industry: str | None,
    operating_income: float | None = None,
    revenue: float | None = None,
    rd_expense: float | None = None,
    fcf: float | None = None,
) -> ArchetypeConfig:
    """Deterministically route any global stock to one of the 51 institutional archetypes."""
    t_clean = ticker.strip().upper()
    if t_clean in TICKER_ARCHETYPE_OVERRIDES:
        return ARCHETYPES[TICKER_ARCHETYPE_OVERRIDES[t_clean]]

    ind_l = (industry or "").strip().lower()
    sec_l = (sector or "").strip().lower()

    matched_id: str | None = None
    for keywords, arch_id in _INDUSTRY_RULES:
        if any(kw in ind_l for kw in keywords):
            matched_id = arch_id
            break

    if matched_id is None:
        matched_id = _SECTOR_FALLBACK.get(sec_l, "industrials_machinery_electrical")

    # Dynamic refinement: distinguish profitable commercial biotech (VRTX, REGN, AMGN)
    # from pre-profit / high-burn clinical-stage biotech (MRNA, clinical smid-caps)
    if matched_id == "biotech_clinical":
        rd_ratio = (
            abs(rd_expense) / revenue
            if (rd_expense is not None and revenue is not None and revenue > 0)
            else None
        )
        is_profitable = (
            operating_income is not None
            and operating_income > 0
            and (fcf is None or fcf > 0)
        )
        if is_profitable and (rd_ratio is None or rd_ratio <= 0.35):
            matched_id = "pharma_large_commercial"

    # Dynamic refinement: payment processors tagged under Credit Services -> fintech_exchanges_info
    if matched_id == "consumer_finance" and any(k in ind_l for k in ("payment", "transaction")):
        matched_id = "fintech_exchanges_info"

    return ARCHETYPES[matched_id]


def normalize_cross_section(
    df: pd.DataFrame,
    metric_col: str,
    archetype_col: str = "archetype_id",
    gics_col: str = "gics_sector",
    higher_is_better: bool = True,
    winsor_pct: tuple[float, float] = (0.025, 0.975),
    min_archetype_peers: int = 8,
    min_gics_peers: int = 5,
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Compute hierarchical peer-neutral winsorized Z-scores and Normal-CDF [0,1] scores.

    Hierarchy:
      1. Within `archetype_id` if valid peer count >= min_archetype_peers (8)
      2. Else within `gics_sector` if valid peer count >= min_gics_peers (5)
      3. Else across entire universe
    """
    raw = pd.to_numeric(df[metric_col], errors="coerce").replace([np.inf, -np.inf], np.nan)
    if not higher_is_better:
        raw = -raw

    z_out = pd.Series(np.nan, index=df.index, dtype=float)
    level_out = pd.Series("missing", index=df.index, dtype=object)

    valid_all = raw.dropna()
    if len(valid_all) < 2:
        cdf_out = pd.Series(0.5, index=df.index, dtype=float)
        return z_out, cdf_out, level_out

    def _winsor_z(series: pd.Series) -> pd.Series:
        s = series.dropna()
        if len(s) < 2:
            return pd.Series(0.0, index=series.index, dtype=float)
        lo = float(s.quantile(winsor_pct[0]))
        hi = float(s.quantile(winsor_pct[1]))
        clipped = series.clip(lower=lo, upper=hi)
        std = float(clipped.std(ddof=1))
        if not math.isfinite(std) or std < 1e-12:
            return pd.Series(0.0, index=series.index, dtype=float)
        mean = float(clipped.mean())
        return ((clipped - mean) / std).clip(-3.0, 3.0)

    univ_z = _winsor_z(raw)
    gics_z_map: dict[str, pd.Series] = {}
    if gics_col in df.columns:
        for sec, grp in df.groupby(gics_col):
            if raw.loc[grp.index].notna().sum() >= min_gics_peers:
                gics_z_map[str(sec)] = _winsor_z(raw.loc[grp.index])

    arch_z_map: dict[str, pd.Series] = {}
    if archetype_col in df.columns:
        for arch, grp in df.groupby(archetype_col):
            if raw.loc[grp.index].notna().sum() >= min_archetype_peers:
                arch_z_map[str(arch)] = _winsor_z(raw.loc[grp.index])

    for idx in df.index:
        if pd.isna(raw.loc[idx]):
            continue
        arch = str(df.at[idx, archetype_col]) if archetype_col in df.columns else ""
        sec = str(df.at[idx, gics_col]) if gics_col in df.columns else ""
        if arch in arch_z_map and pd.notna(arch_z_map[arch].loc[idx]):
            z_out.loc[idx] = float(arch_z_map[arch].loc[idx])
            level_out.loc[idx] = "archetype"
        elif sec in gics_z_map and pd.notna(gics_z_map[sec].loc[idx]):
            z_out.loc[idx] = float(gics_z_map[sec].loc[idx])
            level_out.loc[idx] = "gics_sector"
        else:
            z_out.loc[idx] = float(univ_z.loc[idx])
            level_out.loc[idx] = "universe"

    cdf_out = z_out.apply(
        lambda v: 0.5 * (1.0 + math.erf(v / math.sqrt(2.0))) if pd.notna(v) else np.nan
    ).clip(0.01, 0.99)
    return z_out, cdf_out, level_out


def compute_archetype_derived_metrics(row: dict[str, Any], cfg: ArchetypeConfig) -> dict[str, Any]:
    """Compute sector-specific derived ratios & warnings cleanly driven by `cfg.sector_family`."""
    out: dict[str, Any] = {}
    warnings: list[str] = []

    mcap = row.get("market_cap_usd")
    ev = row.get("enterprise_value_usd")
    rev = row.get("revenue_usd")
    gp = row.get("gross_profit_usd")
    ebit = row.get("ebit_usd")
    ni = row.get("net_income_usd")
    cfo = row.get("cfo_usd")
    capex = row.get("capex_usd")
    da = row.get("da_usd")
    fcf = row.get("statement_fcf_usd")
    true_fcf = row.get("true_fcf_ex_sbc_usd")
    tbv = row.get("tangible_book_value_usd")
    equity = row.get("stockholders_equity_usd")
    assets = row.get("total_assets_usd")
    cash = row.get("cash_and_sti_usd")
    debt = row.get("total_debt_usd")
    rd = row.get("rd_expense_usd")

    # Banks / Lenders / mREITs / Insurance metrics
    if mcap and mcap > 0 and tbv and tbv > 0:
        out["p_to_tbv"] = mcap / tbv
    if ni is not None and tbv and tbv > 0:
        out["rotce"] = ni / tbv
    if equity is not None and assets and assets > 0:
        out["equity_to_assets"] = equity / assets
    if cfg.sector_family in ("bank_lender", "reit_mortgage"):
        fdic_eff = row.get("fdic_efficiency_ratio")
        if fdic_eff is not None:
            out["efficiency_ratio"] = fdic_eff / 100.0 if fdic_eff > 2.0 else fdic_eff
        elif rev and rev > 0 and row.get("opex_usd") is not None:
            out["efficiency_ratio"] = abs(row["opex_usd"]) / rev

    # Equity REIT FFO / AFFO proxy & Implied Cap Rate
    if cfg.sector_family == "reit_equity":
        if ni is not None and da is not None:
            ffo_proxy = ni + abs(da)
            out["reit_ffo_proxy_usd"] = ffo_proxy
            if mcap and mcap > 0 and ffo_proxy > 0:
                out["reit_ffo_yield"] = ffo_proxy / mcap
                out["reit_p_ffo_proxy"] = mcap / ffo_proxy
            affo_proxy = ffo_proxy - (abs(capex) if capex is not None else 0.0)
            out["reit_affo_proxy_usd"] = affo_proxy
            if mcap and mcap > 0 and affo_proxy > 0:
                out["reit_affo_yield"] = affo_proxy / mcap
                out["reit_p_affo_proxy"] = mcap / affo_proxy
            div_paid = abs(row.get("dividends_paid_usd") or 0.0)
            if affo_proxy > 0 and div_paid > 0:
                out["reit_affo_payout"] = div_paid / affo_proxy
        if ebit is not None and da is not None and ev and ev > 0:
            noi_proxy = ebit + abs(da)
            if noi_proxy > 0:
                out["reit_implied_cap_rate"] = noi_proxy / ev
        if debt is not None and assets and assets > 0:
            gross_assets = assets + (abs(row.get("accum_depr_usd") or 0.0))
            out["reit_debt_to_gross_assets"] = debt / gross_assets
        out["proxy_tags"] = ["reit_ffo_affo_statement_proxy"]

    # SaaS / Digital Platforms / E-Commerce / Streaming metrics (Rule of 40, BVP Rule of X, EV/GP, Magic Number)
    if cfg.sector_family == "saas_platform":
        rev_g = row.get("rev_growth_yoy")
        true_fcf_m = (true_fcf / rev) if (true_fcf is not None and rev and rev > 0) else None
        raw_fcf_m = (fcf / rev) if (fcf is not None and rev and rev > 0) else None
        out["true_fcf_margin"] = true_fcf_m
        if rev_g is not None and true_fcf_m is not None:
            out["rule_of_40"] = (rev_g + true_fcf_m) * 100.0
            out["rule_of_x"] = (rev_g * 2.5 + true_fcf_m) * 100.0
        elif rev_g is not None and raw_fcf_m is not None:
            out["rule_of_40"] = (rev_g + raw_fcf_m) * 100.0
            out["rule_of_x"] = (rev_g * 2.5 + raw_fcf_m) * 100.0
        if ev and ev > 0 and gp and gp > 0:
            out["ev_to_gross_profit"] = ev / gp
        rev_prev = row.get("revenue_prev_usd")
        sm_prev = row.get("sm_expense_prev_usd")
        if rev and rev_prev and sm_prev and abs(sm_prev) > 0:
            out["saas_magic_number_proxy"] = (rev - rev_prev) / abs(sm_prev)
        if cfg.archetype_id == "saas_cloud_software":
            out.setdefault("proxy_tags", []).append("saas_rev_based_rule_of_x_no_nrr")

    # Cyclical Mid-Cycle Normalized Valuation
    if cfg.cyclical_mid_cycle:
        avg_ebit = row.get("avg_ebit_multi_yr_usd")
        avg_ebitda = row.get("avg_ebitda_multi_yr_usd")
        avg_cfo = row.get("avg_cfo_multi_yr_usd")
        if ev and ev > 0:
            if avg_ebit and avg_ebit > 0:
                out["mid_cycle_ebit_to_ev"] = avg_ebit / ev
            if avg_ebitda and avg_ebitda > 0:
                out["mid_cycle_ev_to_ebitda"] = ev / avg_ebitda
            if avg_cfo and avg_cfo > 0:
                out["mid_cycle_cfo_to_ev"] = avg_cfo / ev
        if debt is not None and cash is not None and avg_ebitda and avg_ebitda > 0:
            out["mid_cycle_nd_ebitda"] = (debt - cash) / avg_ebitda
        op_m = row.get("operating_margin")
        med_op_m = row.get("median_op_margin_multi_yr")
        if op_m is not None and med_op_m is not None and med_op_m > 0.03 and op_m > 1.35 * med_op_m:
            warnings.append(
                f"PEAK_CYCLE_MARGIN: current op_margin {op_m:.1%} > 1.35x multi-yr median {med_op_m:.1%}"
            )

    # Inventory / DSI inflection (Semis, Retail, Apparel, Autos, Homebuilders, Industrials)
    if cfg.inventory_sensitive:
        inv_g = row.get("inventory_growth_yoy")
        rev_g = row.get("rev_growth_yoy")
        if inv_g is not None and rev_g is not None:
            out["inv_minus_rev_growth"] = inv_g - rev_g
            threshold = 0.10 if cfg.archetype_id in ("semis_design_fabless", "semis_equipment_wfe", "cleantech_solar_energy_tech") else 0.05
            if inv_g - rev_g > threshold:
                warnings.append(
                    f"INVENTORY_BLOAT: Inv YoY ({inv_g:.1%}) outpaced Rev YoY ({rev_g:.1%}) by {(inv_g - rev_g):.1%}"
                )

    # Clinical Biotech Cash Runway & Negative EV / Net Cash
    if cfg.sector_family == "clinical_biotech":
        if cash is not None and fcf is not None and fcf < 0:
            q_burn = abs(fcf) / 4.0
            out["cash_runway_quarters"] = cash / q_burn if q_burn > 0 else 99.0
        elif cash is not None and cfo is not None and cfo < 0:
            q_burn = abs(cfo) / 4.0
            out["cash_runway_quarters"] = cash / q_burn if q_burn > 0 else 99.0
        elif cash is not None and cash > 0:
            out["cash_runway_quarters"] = 40.0
        if cash is not None and debt is not None and mcap and mcap > 0:
            out["net_cash_to_mcap"] = (cash - debt) / mcap
        if rd is not None and row.get("opex_usd") and abs(row["opex_usd"]) > 0:
            out["rd_to_opex"] = abs(rd) / abs(row["opex_usd"])

    # Inorganic M&A growth alert
    ag = row.get("total_asset_growth_1y")
    gw_eq = row.get("goodwill_to_equity")
    if ag is not None and ag > 0.25:
        warnings.append(f"INORGANIC_GROWTH_CHECK: 1Y Total Asset Growth {ag:.1%} (>25%; verify organic vs M&A)")
    if gw_eq is not None and gw_eq > 1.0 and not cfg.negative_book_buyback_normal:
        warnings.append(f"GOODWILL_BLOAT: Goodwill+Intangibles/Equity = {gw_eq:.2f}x (>1.0x)")

    out["archetype_warnings"] = warnings
    return out
