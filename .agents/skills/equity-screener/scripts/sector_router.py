"""Layer 4: Detailed 20-Archetype Institutional Sector Router & Metric Adapters.

Replaces coarse 11-sector buckets with 20 economically distinct sub-sector archetypes
that govern BOTH Layer 2 (forensic exemptions, solvency thresholds) AND Layer 3
(sector-specific valuation/quality/growth signal extraction and peer neutralization).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class ArchetypeConfig:
    archetype_id: str
    display_name: str
    gics_sector: str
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
    # Custom leverage/solvency ceilings (override generic hard-filter defaults when higher/specific)
    max_nd_ebitda_override: float | None = None
    min_icr_override: float | None = None
    min_cash_runway_quarters: float | None = None
    # Layer 3 preferred valuation / quality / growth lens tags
    valuation_lens: str = "ev_ebit"
    quality_lens: str = "roic_fcf"
    growth_lens: str = "organic_cagr"
    notes: str = ""


ARCHETYPES: dict[str, ArchetypeConfig] = {
    "banks_depository": ArchetypeConfig(
        archetype_id="banks_depository",
        display_name="Banks & Depository Institutions",
        gics_sector="Financials",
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
        notes="Debt/deposits are raw material; use P/TBV vs ROTCE, ROE, Efficiency Ratio, FDIC CET1/NIM/NPLs.",
    ),
    "consumer_finance": ArchetypeConfig(
        archetype_id="consumer_finance",
        display_name="Consumer Finance & Credit Card Lenders",
        gics_sector="Financials",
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
        notes="Balance-sheet lenders (AXP, COF, SYF); evaluate on P/TBV vs ROTCE, ROE, and buyback yield.",
    ),
    "insurance": ArchetypeConfig(
        archetype_id="insurance",
        display_name="Insurance (P&C, Life, Reinsurance)",
        gics_sector="Financials",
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
        notes="Policy reserves distort EV/EBITDA; use P/B vs ROE, 3Y BVPS CAGR, operating margin, ROE stability.",
    ),
    "capital_markets_brokers": ArchetypeConfig(
        archetype_id="capital_markets_brokers",
        display_name="Investment Banks, Asset/Alt Managers & Brokers",
        gics_sector="Financials",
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
        notes="Client cash/repo inflates balance sheets; use P/E, P/B vs ROE, operating margin, margin stability.",
    ),
    "fintech_exchanges_info": ArchetypeConfig(
        archetype_id="fintech_exchanges_info",
        display_name="Payments, Exchanges, Ratings & Insurance Brokers",
        gics_sector="Financials",
        exempt_nd_ebitda=False,
        exempt_icr=False,
        exempt_fcf_positive=False,
        exempt_altman_z=False,
        exempt_ohlson_o=False,
        exempt_beneish_m=True,  # minimal COGS/inventory/PP&E makes M-Score AQI/DEPI noisy
        exempt_dechow_f=False,
        exempt_montier_c=True,  # no inventory
        exempt_noa_accruals=False,
        exempt_piotroski_f=False,
        noa_use_total_assets_denom=True,
        negative_wc_normal=True,
        sbc_critical=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="Asset-light fee compounders (V, MA, CME, SPGI, 0388.HK, MMC); NOT leverage-exempt.",
    ),
    "reits": ArchetypeConfig(
        archetype_id="reits",
        display_name="REITs & Commercial Real Estate",
        gics_sector="Real Estate",
        exempt_nd_ebitda=False,
        exempt_icr=False,
        exempt_fcf_positive=True,  # heavy growth/development CapEx distorts standard FCF
        exempt_altman_z=True,
        exempt_ohlson_o=True,
        exempt_beneish_m=True,
        exempt_dechow_f=True,
        exempt_montier_c=True,
        exempt_noa_accruals=True,
        exempt_piotroski_f=True,
        max_nd_ebitda_override=6.5,
        min_icr_override=2.0,
        valuation_lens="reit_ffo_caprate",
        quality_lens="reit_affo_coverage",
        growth_lens="organic_cagr",
        notes="GAAP real-estate D&A crushes Net Income; use FFO/AFFO proxy, Implied Cap Rate, ND/EBITDA <= 6.5x.",
    ),
    "saas_cloud_software": ArchetypeConfig(
        archetype_id="saas_cloud_software",
        display_name="SaaS, Cloud Software, Cybersecurity & EDA",
        gics_sector="Technology",
        exempt_beneish_m=True,  # tiny PP&E blows up DEPI/AQI
        exempt_montier_c=True,  # zero inventory & tiny PP&E
        exempt_altman_z=True,   # upfront deferred revenue creates negative WC
        noa_use_total_assets_denom=True,
        negative_wc_normal=True,
        sbc_critical=True,
        valuation_lens="saas_rule_of_x",
        quality_lens="saas_true_fcf_gm",
        growth_lens="saas_rule_of_x",
        notes="Deferred revenue creates negative WC; enforce SBC/Rev & True FCF ex-SBC, Rule of 40/X, EV/GP.",
    ),
    "semis_wfe": ArchetypeConfig(
        archetype_id="semis_wfe",
        display_name="Semiconductors & Wafer-Fab Equipment",
        gics_sector="Technology",
        sbc_critical=True,
        cyclical_mid_cycle=True,
        inventory_sensitive=True,
        valuation_lens="mid_cycle_ev_ebit",
        quality_lens="roic_gm_rd",
        growth_lens="multi_year_cagr_dsi",
        notes="Avoid peak-cycle P/E trap; evaluate mid-cycle EV/EBIT, 3Y CAGR, Gross Margin stability, DSI rollover.",
    ),
    "tech_hardware_it": ArchetypeConfig(
        archetype_id="tech_hardware_it",
        display_name="Tech Hardware, Electronic Components & IT Services",
        gics_sector="Technology",
        sbc_critical=False,
        inventory_sensitive=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="Watch M&A inorganic growth spikes (Asset Growth/Goodwill) and working-capital conversion.",
    ),
    "digital_platforms_media": ArchetypeConfig(
        archetype_id="digital_platforms_media",
        display_name="Internet Platforms, E-Commerce, Media & Mobility",
        gics_sector="Communication Services",
        exempt_altman_z=True,   # negative WC platforms
        exempt_beneish_m=True,  # minimal inventory/COGS for ads/marketplaces
        exempt_montier_c=True,
        noa_use_total_assets_denom=True,
        negative_wc_normal=True,
        sbc_critical=True,
        valuation_lens="platform_ev_gp_fcf",
        quality_lens="saas_true_fcf_gm",
        growth_lens="saas_rule_of_x",
        notes="High-ROIC ad/marketplace/streaming platforms (GOOGL, META, AMZN, 0700.HK, 9988.HK); track True FCF ex-SBC.",
    ),
    "telecom_cable": ArchetypeConfig(
        archetype_id="telecom_cable",
        display_name="Telecom Carriers, Wireless & Broadband Cable",
        gics_sector="Communication Services",
        max_nd_ebitda_override=4.5,
        min_icr_override=2.5,
        valuation_lens="ev_ebitda_fcf",
        quality_lens="fcf_div_coverage",
        growth_lens="organic_cagr",
        notes="Capital-intensive recurring cash flows; allow ND/EBITDA up to 4.5x, enforce FCF dividend coverage.",
    ),
    "biotech_clinical": ArchetypeConfig(
        archetype_id="biotech_clinical",
        display_name="Clinical-Stage & Pre-Profit Biotech",
        gics_sector="Health Care",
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
        notes="Pre-profit/heavy-R&D clinical names; replace earnings/FCF gates with Cash Runway >= 6Q & Net Cash/MCap.",
    ),
    "pharma_medtech_hc": ArchetypeConfig(
        archetype_id="pharma_medtech_hc",
        display_name="Commercial Pharma, Biotech, MedTech & Managed Care",
        gics_sector="Health Care",
        noa_use_total_assets_denom=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_gm_rd",
        growth_lens="organic_cagr",
        notes="Profitable commercial healthcare (LLY, VRTX, ISRG, TMO, UNH); track R&D reinvestment & M&A goodwill bloat.",
    ),
    "energy_oil_gas": ArchetypeConfig(
        archetype_id="energy_oil_gas",
        display_name="Integrated Oil & Gas, Upstream E&P, Refining & Midstream",
        gics_sector="Energy",
        cyclical_mid_cycle=True,
        max_nd_ebitda_override=4.0,
        valuation_lens="mid_cycle_ev_cfo",
        quality_lens="energy_discipline_sy",
        growth_lens="shareholder_yield_fcf",
        notes="Mid-cycle EV/CFO (DACF proxy) & EV/EBITDA, 3-pillar Shareholder Yield, CapEx/CFO discipline.",
    ),
    "materials_specialty": ArchetypeConfig(
        archetype_id="materials_specialty",
        display_name="Industrial Gases, Coatings & Specialty Chemicals",
        gics_sector="Materials",
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="Asset-light/pricing-power compounders (LIN, SHW, APD, ECL); score as quality compounders, not miners.",
    ),
    "materials_mining_cyclical": ArchetypeConfig(
        archetype_id="materials_mining_cyclical",
        display_name="Metals, Mining, Steel, Aggregates & Commodity Chemicals",
        gics_sector="Materials",
        cyclical_mid_cycle=True,
        valuation_lens="mid_cycle_ev_ebit",
        quality_lens="mining_cost_curve_sy",
        growth_lens="shareholder_yield_fcf",
        notes="Mid-cycle EV/EBITDA, P/TBV, peer-relative Gross Margin cost-curve proxy, mid-cycle leverage.",
    ),
    "industrials_aero_transport": ArchetypeConfig(
        archetype_id="industrials_aero_transport",
        display_name="Industrials, Aero/Defense, Capital Goods, Transport & B2B Services",
        gics_sector="Industrials",
        inventory_sensitive=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="roic_fcf",
        growth_lens="organic_cagr",
        notes="Highest empirical reliability for Beneish M, Dechow F, Montier C, Altman Z, Piotroski F, and ROIC/ROIIC.",
    ),
    "consumer_disc_retail_auto": ArchetypeConfig(
        archetype_id="consumer_disc_retail_auto",
        display_name="Retail, Apparel, Restaurants, Hospitality & Autos/EV",
        gics_sector="Consumer Discretionary",
        inventory_sensitive=True,
        negative_book_buyback_normal=True,
        negative_wc_normal=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="retail_roic_dio",
        growth_lens="organic_cagr",
        notes="Watch DIO/inventory bloat vs sales; franchisors/buyback leaders (MCD, HD, LOW) can carry negative book equity.",
    ),
    "consumer_staples": ArchetypeConfig(
        archetype_id="consumer_staples",
        display_name="Consumer Staples (Beverages, Household, Food & Club Retail)",
        gics_sector="Consumer Staples",
        negative_wc_normal=True,
        negative_book_buyback_normal=True,
        valuation_lens="ev_ebit_fcf",
        quality_lens="staples_gm_fcf_div",
        growth_lens="organic_cagr",
        notes="Pricing-power gross margin stability, FCF/NI >= 90%, dividend growth without top-quartile yield traps.",
    ),
    "utilities_power": ArchetypeConfig(
        archetype_id="utilities_power",
        display_name="Regulated Utilities & Independent Power",
        gics_sector="Utilities",
        exempt_fcf_positive=True,   # heavy regulated rate-base CapEx makes FCF negative during grid buildout
        exempt_ohlson_o=True,
        exempt_altman_z=True,
        max_nd_ebitda_override=6.5,
        min_icr_override=2.0,
        valuation_lens="utility_pe_roe_div",
        quality_lens="fcf_div_coverage",
        growth_lens="eps_rev_growth",
        notes="Regulated rate-base assets carry 4.5x–6.5x ND/EBITDA; evaluate on Fwd P/E vs ROE, Div+Growth, stability.",
    ),
}

# Explicit ticker overrides for multi-business conglomerates or ambiguous Yahoo industry tags
TICKER_ARCHETYPE_OVERRIDES: dict[str, str] = {
    "BRK-B": "insurance",
    "BRK-A": "insurance",
    "V": "fintech_exchanges_info",
    "MA": "fintech_exchanges_info",
    "PYPL": "fintech_exchanges_info",
    "FIS": "fintech_exchanges_info",
    "TOST": "fintech_exchanges_info",
    "SPGI": "fintech_exchanges_info",
    "MCO": "fintech_exchanges_info",
    "MSCI": "fintech_exchanges_info",
    "VRSK": "fintech_exchanges_info",
    "CME": "fintech_exchanges_info",
    "ICE": "fintech_exchanges_info",
    "NDAQ": "fintech_exchanges_info",
    "0388.HK": "fintech_exchanges_info",
    "MMC": "fintech_exchanges_info",
    "AJG": "fintech_exchanges_info",
    "AXP": "consumer_finance",
    "COF": "consumer_finance",
    "SYF": "consumer_finance",
    "AMZN": "digital_platforms_media",
    "MELI": "digital_platforms_media",
    "BKNG": "digital_platforms_media",
    "ABNB": "digital_platforms_media",
    "UBER": "digital_platforms_media",
    "DASH": "digital_platforms_media",
    "9988.HK": "digital_platforms_media",
    "3690.HK": "digital_platforms_media",
    "9618.HK": "digital_platforms_media",
    "9961.HK": "digital_platforms_media",
    "0700.HK": "digital_platforms_media",
    "9999.HK": "digital_platforms_media",
    "1024.HK": "digital_platforms_media",
    "9888.HK": "digital_platforms_media",
    "9626.HK": "digital_platforms_media",
    "COIN": "capital_markets_brokers",
    "HOOD": "capital_markets_brokers",
    "IBKR": "capital_markets_brokers",
    "SCHW": "capital_markets_brokers",
    "LIN": "materials_specialty",
    "APD": "materials_specialty",
    "SHW": "materials_specialty",
    "ECL": "materials_specialty",
    "CEG": "utilities_power",
    "ADP": "industrials_aero_transport",
    "PAYX": "industrials_aero_transport",
}

# Ordered substring match rules against lowercased Yahoo Finance `industry` string
_INDUSTRY_RULES: list[tuple[tuple[str, ...], str]] = [
    (("banks - ", "banks—", "banks-", "regional bank", "money center", "diversified bank"), "banks_depository"),
    (("credit services", "consumer finance", "mortgage finance"), "consumer_finance"),
    (("insurance brokers",), "fintech_exchanges_info"),
    (("insurance", "reinsurance"), "insurance"),
    (("financial data", "stock exchange", "exchanges", "payment"), "fintech_exchanges_info"),
    (("capital markets", "asset management", "investment banking", "brokerage", "financial conglomerates"), "capital_markets_brokers"),
    (("reit", "real estate"), "reits"),
    (("semiconductor",), "semis_wfe"),
    (("software - infrastructure", "software—infrastructure", "software - application", "software—application", "software"), "saas_cloud_software"),
    (("electronic components", "computer hardware", "communication equipment", "consumer electronics", "information technology services", "scientific & technical instruments", "solar"), "tech_hardware_it"),
    (("internet content", "internet retail", "interactive media", "electronic gaming", "entertainment", "travel services", "publishing"), "digital_platforms_media"),
    (("telecom", "wireless", "cable"), "telecom_cable"),
    (("biotechnology",), "biotech_clinical"),  # refined dynamically below by profitability/R&D
    (("drug manufacturers", "pharmaceutical", "medical devices", "medical instruments", "diagnostics", "healthcare plans", "health information", "medical care", "medical distribution"), "pharma_medtech_hc"),
    (("oil & gas", "energy", "thermal coal", "uranium"), "energy_oil_gas"),
    (("specialty chemicals", "industrial gases", "coatings"), "materials_specialty"),
    (("copper", "gold", "silver", "steel", "aluminum", "metals", "mining", "building materials", "chemicals", "agricultural inputs", "lumber", "paper"), "materials_mining_cyclical"),
    (("aerospace", "defense", "industrial", "machinery", "electrical equipment", "railroads", "trucking", "airlines", "marine shipping", "integrated freight", "waste management", "staffing", "consulting", "rental", "engineering", "construction", "farm & heavy", "tools & accessories", "security & protection", "specialty business"), "industrials_aero_transport"),
    (("beverages", "household", "personal products", "packaged foods", "confectioners", "tobacco", "grocery", "discount stores", "food distribution", "farm products"), "consumer_staples"),
    (("utilities", "independent power", "regulated electric", "regulated gas", "regulated water", "renewable"), "utilities_power"),
    (("retail", "apparel", "footwear", "restaurants", "lodging", "resorts", "auto", "luxury", "leisure", "home improvement", "furnishings", "packaging", "textile", "gambling"), "consumer_disc_retail_auto"),
]

_SECTOR_FALLBACK: dict[str, str] = {
    "financial services": "capital_markets_brokers",
    "financials": "capital_markets_brokers",
    "real estate": "reits",
    "technology": "tech_hardware_it",
    "information technology": "tech_hardware_it",
    "communication services": "digital_platforms_media",
    "healthcare": "pharma_medtech_hc",
    "health care": "pharma_medtech_hc",
    "energy": "energy_oil_gas",
    "basic materials": "materials_mining_cyclical",
    "materials": "materials_mining_cyclical",
    "industrials": "industrials_aero_transport",
    "consumer cyclical": "consumer_disc_retail_auto",
    "consumer discretionary": "consumer_disc_retail_auto",
    "consumer defensive": "consumer_staples",
    "consumer staples": "consumer_staples",
    "utilities": "utilities_power",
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
    """Deterministically route a ticker to one of the 20 institutional archetypes."""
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
        matched_id = _SECTOR_FALLBACK.get(sec_l, "industrials_aero_transport")

    # Dynamic refinement: distinguish profitable commercial biotech (e.g., VRTX, REGN, AMGN)
    # from pre-profit / high-burn clinical-stage biotech (e.g., MRNA, clinical smid-caps)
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
            matched_id = "pharma_medtech_hc"

    # Dynamic refinement: profitable software/data tickers tagged under Consumer/Business Services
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

    Returns:
      (z_scores, cdf_scores, peer_group_level)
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

    # Pre-compute universe fallback z-scores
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

    # Normal CDF Phi(z) via math.erf — zero scipy dependency
    cdf_out = z_out.apply(
        lambda v: 0.5 * (1.0 + math.erf(v / math.sqrt(2.0))) if pd.notna(v) else np.nan
    ).clip(0.01, 0.99)
    return z_out, cdf_out, level_out


def compute_archetype_derived_metrics(row: dict[str, Any], cfg: ArchetypeConfig) -> dict[str, Any]:
    """Compute sector-specific derived ratios & warnings cleanly from standardized snapshot fields."""
    out: dict[str, Any] = {}
    warnings: list[str] = []

    mcap = row.get("market_cap_usd")
    ev = row.get("enterprise_value_usd")
    rev = row.get("revenue_usd")
    gp = row.get("gross_profit_usd")
    ebit = row.get("ebit_usd")
    ebitda = row.get("ebitda_usd")
    ni = row.get("net_income_usd")
    cfo = row.get("cfo_usd")
    capex = row.get("capex_usd")  # stored positive (cash outflow magnitude)
    da = row.get("da_usd")
    fcf = row.get("statement_fcf_usd")
    true_fcf = row.get("true_fcf_ex_sbc_usd")
    tbv = row.get("tangible_book_value_usd")
    equity = row.get("stockholders_equity_usd")
    assets = row.get("total_assets_usd")
    cash = row.get("cash_and_sti_usd")
    debt = row.get("total_debt_usd")
    rd = row.get("rd_expense_usd")
    sm = row.get("sm_expense_usd")

    # Banks / Consumer Finance / Insurance metrics
    if mcap and mcap > 0 and tbv and tbv > 0:
        out["p_to_tbv"] = mcap / tbv
    if ni is not None and tbv and tbv > 0:
        out["rotce"] = ni / tbv
    if equity is not None and assets and assets > 0:
        out["equity_to_assets"] = equity / assets
    # Bank Efficiency Ratio proxy: (Total Non-Interest Expense or OpEx) / Revenue
    if cfg.archetype_id in ("banks_depository", "consumer_finance"):
        fdic_eff = row.get("fdic_efficiency_ratio")
        if fdic_eff is not None:
            out["efficiency_ratio"] = fdic_eff / 100.0 if fdic_eff > 2.0 else fdic_eff
        elif rev and rev > 0 and row.get("opex_usd") is not None:
            out["efficiency_ratio"] = abs(row["opex_usd"]) / rev

    # REIT FFO / AFFO proxy & Implied Cap Rate
    if cfg.archetype_id == "reits":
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

    # SaaS / Cloud / Digital Platforms metrics (Rule of 40, BVP Rule of X, EV/GP, Magic Number)
    if cfg.archetype_id in ("saas_cloud_software", "digital_platforms_media"):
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
        # Annualized Magic Number proxy: (Rev_t - Rev_{t-1}) / S&M_{t-1}
        rev_prev = row.get("revenue_prev_usd")
        sm_prev = row.get("sm_expense_prev_usd")
        if rev and rev_prev and sm_prev and abs(sm_prev) > 0:
            out["saas_magic_number_proxy"] = (rev - rev_prev) / abs(sm_prev)
        if cfg.archetype_id == "saas_cloud_software":
            out.setdefault("proxy_tags", []).append("saas_rev_based_rule_of_x_no_nrr")

    # Cyclical Mid-Cycle Normalized Valuation (Semis/WFE, Energy, Mining)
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
        # Peak-cycle margin warning
        op_m = row.get("operating_margin")
        med_op_m = row.get("median_op_margin_multi_yr")
        if op_m is not None and med_op_m is not None and med_op_m > 0.03 and op_m > 1.35 * med_op_m:
            warnings.append(
                f"PEAK_CYCLE_MARGIN: current op_margin {op_m:.1%} > 1.35x multi-yr median {med_op_m:.1%}"
            )

    # Inventory / DSI inflection (Semis, Retail, Industrials)
    if cfg.inventory_sensitive:
        inv_g = row.get("inventory_growth_yoy")
        rev_g = row.get("rev_growth_yoy")
        if inv_g is not None and rev_g is not None:
            out["inv_minus_rev_growth"] = inv_g - rev_g
            threshold = 0.10 if cfg.archetype_id == "semis_wfe" else 0.05
            if inv_g - rev_g > threshold:
                warnings.append(
                    f"INVENTORY_BLOAT: Inv YoY ({inv_g:.1%}) outpaced Rev YoY ({rev_g:.1%}) by {(inv_g - rev_g):.1%}"
                )

    # Clinical Biotech Cash Runway & Negative EV / Net Cash
    if cfg.archetype_id == "biotech_clinical":
        if cash is not None and fcf is not None and fcf < 0:
            q_burn = abs(fcf) / 4.0
            out["cash_runway_quarters"] = cash / q_burn if q_burn > 0 else 99.0
        elif cash is not None and cfo is not None and cfo < 0:
            q_burn = abs(cfo) / 4.0
            out["cash_runway_quarters"] = cash / q_burn if q_burn > 0 else 99.0
        elif cash is not None and cash > 0:
            out["cash_runway_quarters"] = 40.0  # non-burning
        if cash is not None and debt is not None and mcap and mcap > 0:
            out["net_cash_to_mcap"] = (cash - debt) / mcap
        if rd is not None and row.get("opex_usd") and abs(row["opex_usd"]) > 0:
            out["rd_to_opex"] = abs(rd) / abs(row["opex_usd"])

    # Inorganic M&A growth alert (Tech Hardware, Pharma, Industrials)
    ag = row.get("total_asset_growth_1y")
    gw_eq = row.get("goodwill_to_equity")
    if ag is not None and ag > 0.25:
        warnings.append(f"INORGANIC_GROWTH_CHECK: 1Y Total Asset Growth {ag:.1%} (>25%; verify organic vs M&A)")
    if gw_eq is not None and gw_eq > 1.0 and not cfg.negative_book_buyback_normal:
        warnings.append(f"GOODWILL_BLOAT: Goodwill+Intangibles/Equity = {gw_eq:.2f}x (>1.0x)")

    out["archetype_warnings"] = warnings
    return out
