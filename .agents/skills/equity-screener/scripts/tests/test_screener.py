"""Deterministic offline unit test suite for the 4-layer, 51-archetype, multi-playbook screener."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

_SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from data_fetcher import SEC_USER_AGENT, normalize_dividend_yield
from ensemble_ranker import PRESETS, run_multi_playbook_fusion
from forensic_engine import (
    compute_beneish_m_score,
    compute_chs_failure_prob,
    compute_dechow_f_score,
    compute_montier_c_score,
    compute_naive_merton_dd,
    evaluate_forensics,
    explain_forensic_item,
)
from playbooks import (
    compute_piotroski_f_score,
    run_playbooks,
    solve_reverse_dcf_implied_cagr,
)
from sector_router import (
    ARCHETYPES,
    classify_archetype,
    compute_archetype_derived_metrics,
    normalize_cross_section,
)


def _make_clean_corp(
    ticker: str,
    sector: str = "Industrials",
    industry: str = "Specialty Industrial Machinery",
    region: str = "US",
    mcap: float = 50e9,
    rev: float = 10e9,
    ebit: float = 2.5e9,
    ni: float = 2.0e9,
    cfo: float = 2.4e9,
    capex: float = 0.4e9,
    sbc: float = 0.05e9,
    debt: float = 2e9,
    cash: float = 3e9,
    ta: float = 14e9,
    eq: float = 8e9,
    beta: float = 1.0,
    rev_growth: float = 0.15,
    fwd_pe: float = 18.0,
    stage2_rules: int = 6,
    weighted_rs: float = 0.25,
    div_yield: float = 0.015,
) -> dict:
    """Create a rich, realistic synthetic corporate ticker record."""
    ev = mcap + debt - cash
    gp = rev * 0.50
    fcf = cfo - capex
    true_fcf = fcf - sbc
    ebitda = ebit + 0.5e9
    ic = ta - max(0.0, cash - 0.02 * rev) - 2.0e9
    return {
        "ticker": ticker,
        "name": f"{ticker} Corp",
        "region": region,
        "sector_raw": sector,
        "industry_raw": industry,
        "trade_currency": "HKD" if region == "HK" else "USD",
        "financial_currency": "CNY" if region == "HK" else "USD",
        "currency_mismatch": region == "HK",
        "price_usd": 100.0,
        "market_cap_usd": mcap,
        "enterprise_value_usd": ev,
        "adv_60d_median_usd": 150e6,
        "beta": beta,
        "beta_5y_monthly": beta,
        "beta_1y_daily": beta,
        "vasicek_bab_beta": 0.6 * beta + 0.4,
        "vol_252d": 0.22,
        "sigma_3m": 0.22,
        "max_drawdown_5y": -0.22,
        "ret_12m": 0.20,
        "mom_12_1": 0.18,
        "residual_mom_12_1": 1.2,
        "fip_id": -0.12,
        "high_52w_proximity": 0.92,
        "low_52w_ratio": 1.45,
        "above_sma200": True,
        "minervini_stage2_price_rules": stage2_rules,
        "weighted_rs_raw": weighted_rs,
        "chs_exretavg": 0.012,
        "forward_pe": fwd_pe,
        "fwd_e_to_p": 1.0 / fwd_pe if fwd_pe > 0 else None,
        "dividend_yield": div_yield,
        "div_growth_streak_years": 12 if div_yield > 0 else 0,
        "div_cagr_5y": 0.08 if div_yield > 0 else None,
        "fcf_dividend_payout": (div_yield * mcap) / fcf if (div_yield > 0 and fcf > 0) else None,
        "fcf_dividend_coverage": fcf / (div_yield * mcap) if (div_yield > 0 and fcf > 0) else None,
        "revenue_usd": rev,
        "revenue_prev_usd": rev / (1.0 + rev_growth),
        "gross_profit_usd": gp,
        "ebit_usd": ebit,
        "ebitda_usd": ebitda,
        "net_income_usd": ni,
        "interest_expense_usd": 0.08e9,
        "interest_coverage": ebit / 0.08e9,
        "interest_coverage_status": "computed",
        "rd_expense_usd": 0.6e9,
        "sm_expense_usd": 1.0e9,
        "sm_expense_prev_usd": 0.9e9,
        "da_usd": 0.5e9,
        "cfo_usd": cfo,
        "capex_usd": capex,
        "statement_fcf_usd": fcf,
        "true_fcf_ex_sbc_usd": true_fcf,
        "sbc_usd": sbc,
        "sbc_to_revenue": sbc / rev,
        "total_assets_usd": ta,
        "current_assets_usd": 5.5e9,
        "current_liabilities_usd": 2.2e9,
        "cash_and_sti_usd": cash,
        "accounts_receivable_usd": 1.2e9,
        "inventory_usd": 0.8e9,
        "other_current_assets_usd": 0.2e9,
        "net_ppe_usd": 4.0e9,
        "gross_ppe_usd": 7.0e9,
        "goodwill_intangibles_usd": 1.5e9,
        "goodwill_to_equity": 1.5e9 / eq,
        "total_debt_usd": debt,
        "long_term_debt_usd": debt * 0.9,
        "current_debt_usd": debt * 0.1,
        "total_liabilities_usd": ta - eq,
        "stockholders_equity_usd": eq,
        "tangible_book_value_usd": eq - 1.5e9,
        "retained_earnings_usd": eq * 0.7,
        "working_capital_usd": 3.3e9,
        "net_debt_to_ebitda": (debt - cash) / ebitda if ebitda and ebitda > 0 else None,
        "gross_margin": 0.50,
        "gross_margin_std": 0.015,
        "operating_margin": ebit / rev,
        "median_op_margin_multi_yr": ebit / rev,
        "roe": ni / eq,
        "roa": ni / ta,
        "gp_to_assets": gp / ta,
        "invested_capital_usd": ic,
        "roic": (ebit * 0.79) / ic,
        "roiic_3y": 0.22,
        "ev_to_ic": ev / ic,
        "ev_to_ebit": ev / ebit if ebit and ebit > 0 else None,
        "ebit_to_ev": ebit / ev if ev and ev > 0 else None,
        "ev_to_ebitda": ev / ebitda if ebitda and ebitda > 0 else None,
        "cfo_to_ev": cfo / ev,
        "fcf_to_ev": fcf / ev,
        "fcf_yield": fcf / mcap,
        "true_fcf_yield": true_fcf / mcap,
        "sales_to_ev": rev / ev,
        "p_to_sales": mcap / rev,
        "p_to_b": mcap / eq,
        "b_to_p": eq / mcap,
        "rev_growth_yoy": rev_growth,
        "rev_cagr_3y": rev_growth,
        "fwd_rev_growth_fy1": rev_growth,
        "cfo_to_ni_3y": cfo / ni,
        "fcf_to_ni_3y": fcf / ni,
        "shareholder_yield_3p": div_yield + 0.025,
        "net_buyback_yield": 0.02,
        "total_asset_growth_1y": 0.08,
        "inventory_growth_yoy": rev_growth * 0.9,
        "diluted_share_growth_1y": -0.015,
        "eps_rev_breadth_30d_fy1": 0.25,
        "eps_rev_mag_90d_fy1": 0.04,
        "eps_surprise_avg_4q": 0.04,
        "analyst_count": 20,
        "avg_ebit_multi_yr_usd": ebit * 0.92,
        "avg_ebitda_multi_yr_usd": ebitda * 0.92,
        "avg_cfo_multi_yr_usd": cfo * 0.92,
        "_series": {
            "rev": [rev, rev / 1.15, rev / 1.32, rev / 1.50],
            "gp": [gp, gp / 1.16, gp / 1.34, gp / 1.52],
            "ebit": [ebit, ebit / 1.16, ebit / 1.35, ebit / 1.55],
            "ni": [ni, ni / 1.16, ni / 1.35, ni / 1.55],
            "sga": [rev * 0.15, (rev / 1.15) * 0.155],
            "rd": [0.6e9, 0.55e9],
            "da": [0.5e9, 0.48e9],
            "cfo": [cfo, cfo / 1.15, cfo / 1.30],
            "capex": [capex, capex / 1.10, capex / 1.20],
            "ta": [ta, ta / 1.08, ta / 1.16, ta / 1.25],
            "ca": [5.5e9, 5.0e9],
            "cl": [2.2e9, 2.15e9],
            "cash": [cash, cash * 0.95],
            "ar": [1.2e9, 1.08e9, 0.98e9],
            "inv": [0.8e9, 0.72e9],
            "oca": [0.2e9, 0.19e9],
            "net_ppe": [4.0e9, 3.8e9],
            "gross_ppe": [7.0e9, 6.7e9],
            "debt": [debt, debt * 1.05],
            "lt_debt": [debt * 0.9, debt * 0.96],
            "curr_debt": [debt * 0.1, debt * 0.09],
            "tl": [ta - eq, (ta / 1.08) - (eq / 1.10)],
            "eq": [eq, eq / 1.10, eq / 1.21, eq / 1.33],
            "shares": [500e6, 508e6, 516e6, 525e6],
            "iss_eq": [0.0, 0.0],
            "iss_debt": [0.0, 0.0],
            "q_ni": [ni / 4, ni / 4, ni / 4, ni / 4],
        },
    }


class TestLayer4SectorRouter(unittest.TestCase):
    def test_51_archetypes_registered(self):
        self.assertEqual(len(ARCHETYPES), 51)

    def test_all_51_archetypes_exhaustively_routed(self):
        # Every single one of the 51 archetypes must be accurately reachable via realistic inputs
        cases: list[tuple[str, str, str, str, dict]] = [
            # 1. Financials (7)
            ("JPM", "Financial Services", "Banks - Diversified", "banks_depository", {}),
            ("AXP", "Financial Services", "Credit Services", "consumer_finance", {}),
            ("PGR", "Financial Services", "Insurance - Property & Casualty", "insurance_pc_re", {}),
            ("MET", "Financial Services", "Insurance - Life", "insurance_life_health", {}),
            ("GS", "Financial Services", "Capital Markets", "capital_markets_ib_brokers", {}),
            ("BLK", "Financial Services", "Asset Management", "asset_wealth_managers", {}),
            ("V", "Financial Services", "Credit Services", "fintech_exchanges_info", {}),
            # 2. Real Estate (5)
            ("EQIX", "Real Estate", "REIT - Specialty", "reits_infra_digital", {}),
            ("PSA", "Real Estate", "REIT - Specialty", "reits_residential_healthcare", {}),
            ("O", "Real Estate", "REIT - Retail", "reits_retail_office_specialty", {}),
            ("NLY", "Real Estate", "REIT - Mortgage", "reits_mortgage", {}),
            ("CBRE", "Real Estate", "Real Estate Services", "real_estate_services_dev", {}),
            # 3. Information Technology (6)
            ("CRWD", "Technology", "Software - Infrastructure", "saas_cloud_software", {}),
            ("NVDA", "Technology", "Semiconductors", "semis_design_fabless", {}),
            ("KLAC", "Technology", "Semiconductor Equipment & Materials", "semis_equipment_wfe", {}),
            ("APH", "Technology", "Electronic Components", "tech_hardware_components", {}),
            ("ACN", "Technology", "Information Technology Services", "it_services_consulting", {}),
            ("FSLR", "Technology", "Solar", "cleantech_solar_energy_tech", {}),
            # 4. Communication Services (3)
            ("GOOGL", "Communication Services", "Internet Content & Information", "digital_platforms_ads", {}),
            ("NFLX", "Communication Services", "Entertainment", "streaming_gaming_media", {}),
            ("VZ", "Communication Services", "Telecom Services", "telecom_cable", {}),
            # 5. Health Care (5)
            ("MRNA", "Healthcare", "Biotechnology", "biotech_clinical", {"operating_income": -2e9, "revenue": 3e9, "rd_expense": 4e9, "fcf": -3e9}),
            ("VRTX", "Healthcare", "Biotechnology", "pharma_large_commercial", {"operating_income": 4e9, "revenue": 11e9, "rd_expense": 3.2e9, "fcf": 3.8e9}),
            ("ISRG", "Healthcare", "Medical Instruments & Supplies", "medtech_life_science_tools", {}),
            ("UNH", "Healthcare", "Healthcare Plans", "managed_care_health_insurers", {}),
            ("HCA", "Healthcare", "Medical Care Facilities", "healthcare_providers_dist", {}),
            # 6. Energy (4)
            ("XOM", "Energy", "Oil & Gas Integrated", "energy_integrated_ep", {}),
            ("EPD", "Energy", "Oil & Gas Midstream", "energy_midstream_pipelines", {}),
            ("MPC", "Energy", "Oil & Gas Refining & Marketing", "energy_refining_downstream", {}),
            ("SLB", "Energy", "Oil & Gas Equipment & Services", "energy_services_equipment", {}),
            # 7. Materials (4)
            ("LIN", "Basic Materials", "Specialty Chemicals", "materials_specialty_gases", {}),
            ("FCX", "Basic Materials", "Copper", "materials_metals_mining", {}),
            ("WPM", "Basic Materials", "Gold", "materials_precious_metals", {}),
            ("VMC", "Basic Materials", "Building Materials", "materials_aggregates_packaging", {}),
            # 8. Industrials (6)
            ("RTX", "Industrials", "Aerospace & Defense", "industrials_aero_defense", {}),
            ("CAT", "Industrials", "Farm & Heavy Construction Machinery", "industrials_machinery_electrical", {}),
            ("UNP", "Industrials", "Railroads", "industrials_rail_truck_logistics", {}),
            ("DAL", "Industrials", "Airlines", "industrials_airlines_shipping", {}),
            ("CTAS", "Industrials", "Specialty Business Services", "industrials_b2b_services_dist", {}),
            ("PWR", "Industrials", "Engineering & Construction", "industrials_engineering_const", {}),
            # 9. Consumer Discretionary (6)
            ("AMZN", "Consumer Cyclical", "Internet Retail", "ecommerce_travel_mobility", {}),
            ("HD", "Consumer Cyclical", "Home Improvement Retail", "retail_specialty_offprice", {}),
            ("2020.HK", "Consumer Cyclical", "Leisure", "apparel_luxury_brands", {}),
            ("MCD", "Consumer Cyclical", "Restaurants", "restaurants_hospitality_leisure", {}),
            ("TSLA", "Consumer Cyclical", "Auto Manufacturers", "autos_ev_components", {}),
            ("DHI", "Consumer Cyclical", "Residential Construction", "homebuilders_durables", {}),
            # 10. Consumer Staples (3)
            ("PG", "Consumer Defensive", "Household & Personal Products", "staples_branded_cpg", {}),
            ("COST", "Consumer Defensive", "Discount Stores", "staples_grocery_club_retail", {}),
            ("SYY", "Consumer Defensive", "Food Distribution", "staples_agribusiness_dist", {}),
            # 11. Utilities (2)
            ("NEE", "Utilities", "Utilities - Regulated Electric", "utilities_regulated", {}),
            ("CEG", "Utilities", "Utilities - Independent Power Producers", "utilities_ipp_nuclear_renewables", {}),
        ]
        seen: set[str] = set()
        for ticker, sector, industry, expected_id, kwargs in cases:
            cfg = classify_archetype(ticker, sector, industry, **kwargs)
            self.assertEqual(cfg.archetype_id, expected_id, f"Misrouted {ticker} ({sector} / {industry})")
            seen.add(cfg.archetype_id)
        self.assertEqual(seen, set(ARCHETYPES.keys()))

        # Extra edge-case override checks: Visa/HKEX non-exempt, cruise lines vs OTA, consulting services
        v_cfg = classify_archetype("V", "Financial Services", "Credit Services")
        self.assertFalse(v_cfg.exempt_nd_ebitda)
        self.assertFalse(v_cfg.exempt_icr)
        self.assertEqual(classify_archetype("0388.HK", "Financial Services", "Financial Data & Stock Exchanges").archetype_id, "fintech_exchanges_info")
        self.assertEqual(classify_archetype("RCL", "Consumer Cyclical", "Travel Services").archetype_id, "restaurants_hospitality_leisure")
        self.assertEqual(classify_archetype("BKNG", "Consumer Cyclical", "Travel Services").archetype_id, "ecommerce_travel_mobility")
        self.assertEqual(classify_archetype("BAH", "Industrials", "Consulting Services").archetype_id, "industrials_b2b_services_dist")

    def test_peer_neutralization_fallback_hierarchy(self):
        # 8 tickers in arch A -> archetype level; 5 in GICS B -> gics_sector; 2 in arch C -> universe
        rows = (
            [{"archetype_id": "a", "gics_sector": "Tech", "val": float(i)} for i in range(8)]
            + [{"archetype_id": "b1", "gics_sector": "Fin", "val": float(i)} for i in range(3)]
            + [{"archetype_id": "b2", "gics_sector": "Fin", "val": float(i + 10)} for i in range(3)]
            + [{"archetype_id": "c", "gics_sector": "Util", "val": float(i)} for i in range(2)]
        )
        df = pd.DataFrame(rows)
        z, cdf, lvl = normalize_cross_section(df, "val")
        self.assertTrue((lvl.iloc[:8] == "archetype").all())
        self.assertTrue((lvl.iloc[8:14] == "gics_sector").all())
        self.assertTrue((lvl.iloc[14:] == "universe").all())
        self.assertTrue(((cdf >= 0.01) & (cdf <= 0.99)).all())


class TestLayer2ForensicEngine(unittest.TestCase):
    def test_clean_industrial_passes_forensics(self):
        rec = _make_clean_corp("CLEAN")
        cfg = classify_archetype("CLEAN", rec["sector_raw"], rec["industry_raw"])
        fres = evaluate_forensics(rec, cfg, hard_filters={"max_beta": 1.5, "max_net_debt_to_ebitda": 3.5, "min_interest_coverage": 4.0})
        self.assertEqual(fres.forensic_status, "PASS")
        self.assertIsNotNone(fres.beneish_m_score)
        self.assertLess(fres.beneish_m_score, -1.78)
        self.assertIsNotNone(fres.naive_merton_dd)
        self.assertGreater(fres.naive_merton_dd, 4.0)
        self.assertLess(fres.chs_12m_prob, 0.01)

    def test_aggressive_manipulator_triggers_triangulated_fail(self):
        rec = _make_clean_corp("SHADY")
        # Inject aggressive channel stuffing, bloated soft assets, paper profits, high asset growth, SBC trap
        rec["cfo_to_ni_3y"] = 0.45
        rec["sbc_to_revenue"] = 0.22
        rec["true_fcf_ex_sbc_usd"] = -0.5e9
        rec["diluted_share_growth_1y"] = 0.09
        rec["total_asset_growth_1y"] = 0.40
        rec["goodwill_to_equity"] = 1.4
        rec["_series"]["ar"] = [3.5e9, 1.0e9, 0.95e9]
        rec["_series"]["inv"] = [2.0e9, 0.8e9]
        rec["_series"]["oca"] = [1.2e9, 0.2e9]
        rec["_series"]["da"] = [0.25e9, 0.60e9]
        rec["_series"]["gross_ppe"] = [7.5e9, 6.5e9]
        rec["_series"]["cfo"] = [0.2e9, 1.5e9]
        rec["_series"]["ni"] = [1.0e9, 2.2e9]  # deteriorating ROA masked by accruals & issuance
        rec["_series"]["net_ppe"] = [1.5e9, 3.8e9]
        rec["_series"]["cash"] = [0.5e9, 3.0e9]
        rec["_series"]["ta"] = [22e9, 14e9, 13e9]
        rec["_series"]["tl"] = [15e9, 6e9]
        rec["_series"]["debt"] = [4e9, 2e9]
        rec["_series"]["iss_eq"] = [2.0e9, 0.0]

        cfg = classify_archetype("SHADY", rec["sector_raw"], rec["industry_raw"])
        m_sc, _ = compute_beneish_m_score(rec, cfg)
        c_sc = compute_montier_c_score(rec, cfg)
        f_sc = compute_dechow_f_score(rec, cfg)
        self.assertGreater(m_sc, -1.78)
        self.assertGreaterEqual(c_sc, 5)
        self.assertGreater(f_sc, 1.85)

        fres = evaluate_forensics(rec, cfg, triangulation_fail_count=3)
        self.assertEqual(fres.forensic_status, "FAIL_TRIANGULATED")
        self.assertGreaterEqual(len(fres.triangulated_flags), 4)

    def test_fail_closed_beta_and_debt_free_icr_pass(self):
        rec = _make_clean_corp("NOBETA")
        rec["beta"] = None
        cfg = classify_archetype("NOBETA", rec["sector_raw"], rec["industry_raw"])
        fres = evaluate_forensics(rec, cfg, hard_filters={"max_beta": 1.75})
        self.assertEqual(fres.forensic_status, "FAIL_HARD")
        self.assertIn("missing_beta", fres.hard_kill_reasons)

        # Debt-free company passes ICR cleanly
        rec2 = _make_clean_corp("DEBTFREE", debt=0.0)
        rec2["interest_expense_usd"] = None
        rec2["interest_coverage"] = 99.0
        rec2["interest_coverage_status"] = "debt_free_pass"
        fres2 = evaluate_forensics(rec2, cfg, hard_filters={"min_interest_coverage": 4.0})
        self.assertEqual(fres2.forensic_status, "PASS")
        self.assertEqual(compute_naive_merton_dd(rec2, cfg), 20.0)

    def test_bank_exemptions_vs_visa_enforcement(self):
        jpm = _make_clean_corp("JPM", sector="Financial Services", industry="Banks - Diversified", debt=400e9, cash=50e9)
        jpm["net_debt_to_ebitda"] = 9.0
        jpm_cfg = classify_archetype("JPM", jpm["sector_raw"], jpm["industry_raw"])
        jpm_res = evaluate_forensics(jpm, jpm_cfg, hard_filters={"max_net_debt_to_ebitda": 3.5})
        self.assertEqual(jpm_res.forensic_status, "PASS")
        self.assertIsNone(jpm_res.beneish_m_score)
        self.assertIsNone(jpm_res.altman_z_score)

        # Visa with excessive leverage MUST be rejected (not bank-exempt!)
        v_bad = _make_clean_corp("V", sector="Financial Services", industry="Credit Services", debt=80e9, cash=5e9)
        v_bad["net_debt_to_ebitda"] = 5.0
        v_cfg = classify_archetype("V", v_bad["sector_raw"], v_bad["industry_raw"])
        v_res = evaluate_forensics(v_bad, v_cfg, hard_filters={"max_net_debt_to_ebitda": 3.5})
        self.assertEqual(v_res.forensic_status, "FAIL_HARD")
        self.assertTrue(any("above_max_leverage" in r for r in v_res.hard_kill_reasons))

    def test_mreit_vs_developer_and_utility_midstream_overrides(self):
        # Mortgage REIT (NLY) is leverage-exempt like a bank; Real Estate Services (CBRE) is corporate
        nly = _make_clean_corp("NLY", sector="Real Estate", industry="REIT - Mortgage", debt=70e9, cash=3e9)
        nly["net_debt_to_ebitda"] = 12.0
        nly_cfg = classify_archetype("NLY", nly["sector_raw"], nly["industry_raw"])
        self.assertEqual(nly_cfg.sector_family, "reit_mortgage")
        nly_res = evaluate_forensics(nly, nly_cfg, hard_filters={"max_net_debt_to_ebitda": 3.5})
        self.assertEqual(nly_res.forensic_status, "PASS")

        cbre = _make_clean_corp("CBRE", sector="Real Estate", industry="Real Estate Services", debt=30e9, cash=1e9)
        cbre["net_debt_to_ebitda"] = 5.5
        cbre_cfg = classify_archetype("CBRE", cbre["sector_raw"], cbre["industry_raw"])
        cbre_res = evaluate_forensics(cbre, cbre_cfg, hard_filters={"max_net_debt_to_ebitda": 3.5})
        self.assertEqual(cbre_res.forensic_status, "FAIL_HARD")

        # Midstream pipelines allow up to 5.0x ND/EBITDA (passes at 4.5x, fails at 5.5x)
        epd = _make_clean_corp("EPD", sector="Energy", industry="Oil & Gas Midstream")
        epd["net_debt_to_ebitda"] = 4.5
        epd_cfg = classify_archetype("EPD", epd["sector_raw"], epd["industry_raw"])
        self.assertEqual(evaluate_forensics(epd, epd_cfg, hard_filters={"max_net_debt_to_ebitda": 3.5}).forensic_status, "PASS")
        epd["net_debt_to_ebitda"] = 5.5
        self.assertEqual(evaluate_forensics(epd, epd_cfg, hard_filters={"max_net_debt_to_ebitda": 3.5}).forensic_status, "FAIL_HARD")

        # Regulated utilities allow negative FCF and 6.5x ND/EBITDA; IPP/nuclear requires positive FCF & <= 5.0x
        nee = _make_clean_corp("NEE", sector="Utilities", industry="Utilities - Regulated Electric", cfo=1.0e9, capex=2.0e9)
        nee["net_debt_to_ebitda"] = 5.8
        nee_cfg = classify_archetype("NEE", nee["sector_raw"], nee["industry_raw"])
        self.assertEqual(evaluate_forensics(nee, nee_cfg, hard_filters={"max_net_debt_to_ebitda": 3.5, "require_positive_fcf": True}).forensic_status, "PASS")

        ceg = _make_clean_corp("CEG", sector="Utilities", industry="Utilities - Independent Power Producers", cfo=1.0e9, capex=2.0e9)
        ceg["net_debt_to_ebitda"] = 5.8
        ceg_cfg = classify_archetype("CEG", ceg["sector_raw"], ceg["industry_raw"])
        ceg_res = evaluate_forensics(ceg, ceg_cfg, hard_filters={"max_net_debt_to_ebitda": 3.5, "require_positive_fcf": True})
        self.assertEqual(ceg_res.forensic_status, "FAIL_HARD")
        self.assertIn("negative_fcf", ceg_res.hard_kill_reasons)
        self.assertTrue(any("5.0x" in r for r in ceg_res.hard_kill_reasons))

    def test_biotech_cash_runway_kill_switch(self):
        bio = _make_clean_corp("BIOT", sector="Healthcare", industry="Biotechnology", ebit=-0.5e9, cfo=-0.5e9, capex=0.05e9, cash=0.5e9)
        bio["rd_expense_usd"] = 0.6e9
        bio["revenue_usd"] = 0.2e9
        cfg = classify_archetype("BIOT", bio["sector_raw"], bio["industry_raw"], operating_income=-0.5e9, revenue=0.2e9, rd_expense=0.6e9, fcf=-0.55e9)
        self.assertEqual(cfg.archetype_id, "biotech_clinical")
        bio.update(compute_archetype_derived_metrics(bio, cfg))
        self.assertLess(bio["cash_runway_quarters"], 4.0)
        fres = evaluate_forensics(bio, cfg)
        self.assertEqual(fres.forensic_status, "FAIL_HARD")
        self.assertTrue(any("biotech_short_cash_runway" in r for r in fres.hard_kill_reasons))

    def test_distressed_firm_chs_and_merton_dd(self):
        dist = _make_clean_corp("DIST", mcap=0.5e9, debt=4.0e9, cash=0.05e9, ni=-0.8e9, cfo=-0.5e9, eq=0.2e9, ta=5.0e9)
        dist["price_usd"] = 2.0
        dist["vol_252d"] = 1.15
        dist["sigma_3m"] = 1.20
        dist["ret_12m"] = -0.65
        dist["chs_exretavg"] = -0.18
        dist["_series"]["q_ni"] = [-0.2e9, -0.2e9, -0.2e9, -0.2e9]
        cfg = classify_archetype("DIST", dist["sector_raw"], dist["industry_raw"])
        dd = compute_naive_merton_dd(dist, cfg)
        chs = compute_chs_failure_prob(dist, cfg)
        self.assertLess(dd, 1.0)
        self.assertGreater(chs, 0.025)
        fres = evaluate_forensics(dist, cfg)
        self.assertEqual(fres.forensic_status, "FAIL_HARD")
        self.assertTrue(any("severe_distress" in r for r in fres.hard_kill_reasons))

    def test_plain_english_forensic_explainer(self):
        # Verify Dechow F = 2.12 explains baseline (1.00), relative odds (2.12x), and filing check
        ex = explain_forensic_item("dechow_f_score (2.12 > 1.85)", "FORENSIC_FLAG")
        self.assertEqual(ex["code"], "dechow_f_score")
        self.assertIn("2.12x", ex["implication"])
        self.assertIn("1.00", ex["implication"])
        self.assertTrue(len(ex["verify"]) > 20)

        # Verify all major flags, hard kills, and data warnings resolve to distinct rich explanations
        samples = [
            "beneish_m_score (-1.40 > -1.78)",
            "montier_c_score (5/6 >= 5)",
            "hirshleifer_noa_bloat (NOA/TA=0.97 > 0.85)",
            "high_accruals (Sloan=0.14 > 0.10)",
            "weak_cash_conversion_3y (CFO/NI=0.18x < 0.70x)",
            "phantom_fcf_sbc_trap (SBC/Rev=18.0% & FCF-SBC < 0)",
            "share_dilution (7.9%/yr > 5%)",
            "serial_acquirer_rollup (AG=35.0% & GW/Eq=1.20x)",
            "altman_Z_mfg_distress (1.61 < 1.81)",
            "ohlson_distress (P=62.0% > 50%)",
            "low_merton_dd (1.20 < 1.5)",
            "elevated_chs_distress (2.1% > 1.5%)",
            "lazy_prices_10k_churn (CosineSim=0.68 < 0.75)",
            "debt_liquidity_wall_12m (CurrDebt > 1.5x Cash & ICR -2.39x < 1.5x)",
            "negative_fcf",
            "PEAK_CYCLE_MARGIN: current op_margin 32.4% > 1.35x multi-yr median 14.8%",
            "INVENTORY_BLOAT: Inv YoY (47.9%) outpaced Rev YoY (20.3%) by 27.7%",
            "INORGANIC_GROWTH_CHECK: 1Y Total Asset Growth 29.2% (>25%)",
            "YAHOO_FCF_MISMATCH: Yahoo summary FCF differs >20%",
        ]
        for raw in samples:
            res = explain_forensic_item(raw)
            self.assertNotEqual(res["implication"], raw, f"Missing custom explanation for {raw}")
            self.assertNotEqual(res["title"], res["code"], f"Missing title for {raw}")
            self.assertTrue(len(res["verify"]) > 20)


class TestLayer3PlaybooksAndFusion(unittest.TestCase):
    def test_reverse_dcf_bisection_accuracy(self):
        # Construct exact PV for known 15% FCF CAGR at WACC=10%, terminal_g=3%, base FCF=100
        fcf0, g_true, wacc, tg = 100.0, 0.15, 0.10, 0.03
        pv = sum((fcf0 * (1 + g_true) ** t) / ((1 + wacc) ** t) for t in range(1, 6))
        tv = (fcf0 * (1 + g_true) ** 5 * (1 + tg)) / (wacc - tg)
        ev_true = pv + tv / ((1 + wacc) ** 5)
        solved = solve_reverse_dcf_implied_cagr(ev_true, fcf0, wacc=wacc, terminal_g=tg, horizon_years=5)
        self.assertIsNotNone(solved)
        self.assertAlmostEqual(solved, g_true, places=3)

    def test_piotroski_f_score_perfect_9(self):
        rec = _make_clean_corp("TURN")
        cfg = classify_archetype("TURN", rec["sector_raw"], rec["industry_raw"])
        # Ensure all 9 signals positive: ROA>0, CFO>0, dROA>0, CFO>ROA, dLev<0, dLiq>0, no dilution, dGM>0, dTurn>0
        rec["_series"]["rev"] = [12e9, 10e9, 9e9]
        rec["_series"]["gp"] = [6.6e9, 5.0e9]
        rec["_series"]["ni"] = [1.8e9, 1.2e9]
        rec["_series"]["cfo"] = [2.4e9, 1.5e9]
        rec["_series"]["ta"] = [11e9, 10.5e9, 10.4e9]
        rec["_series"]["lt_debt"] = [1.5e9, 2.2e9]
        rec["_series"]["ca"] = [5.0e9, 4.0e9]
        rec["_series"]["cl"] = [2.0e9, 2.1e9]
        rec["_series"]["shares"] = [490e6, 500e6]
        self.assertEqual(compute_piotroski_f_score(rec, cfg), 9)

    def test_multi_playbook_fusion_modes_and_diversity_caps(self):
        # Build 12 synthetic stocks across archetypes & regions (US + HK)
        recs = []
        # 3 semi names (to test max_per_archetype=1 deduplication!)
        recs.append(_make_clean_corp("KLAC", sector="Technology", industry="Semiconductor Equipment & Materials", mcap=100e9, ebit=4.0e9, ni=3.3e9, cfo=3.8e9, rev_growth=0.22, fwd_pe=16.0, stage2_rules=7, weighted_rs=0.45))
        recs.append(_make_clean_corp("AMAT", sector="Technology", industry="Semiconductor Equipment & Materials", mcap=95e9, ebit=3.9e9, ni=3.2e9, cfo=3.7e9, rev_growth=0.21, fwd_pe=16.5, stage2_rules=7, weighted_rs=0.44))
        recs.append(_make_clean_corp("LRCX", sector="Technology", industry="Semiconductor Equipment & Materials", mcap=85e9, ebit=3.1e9, ni=2.5e9, cfo=2.9e9, rev_growth=0.18, fwd_pe=19.0, stage2_rules=6, weighted_rs=0.35))
        # Balanced compounder + value + growth + timing star
        recs.append(_make_clean_corp("STAR", sector="Industrials", industry="Specialty Industrial Machinery", mcap=60e9, ebit=3.5e9, ni=2.8e9, cfo=3.4e9, rev_growth=0.20, fwd_pe=14.0, stage2_rules=7, weighted_rs=0.40))
        # HKEX consumer stock (to test region_min_quota={"HK": 1})
        recs.append(_make_clean_corp("2020.HK", sector="Consumer Cyclical", industry="Apparel Manufacturing", region="HK", mcap=30e9, ebit=1.8e9, ni=1.4e9, cfo=1.7e9, rev_growth=0.13, fwd_pe=13.5, stage2_rules=5, weighted_rs=0.20))
        # Expensive sucker-yield dividend trap
        trap = _make_clean_corp("TRAP", sector="Consumer Defensive", industry="Packaged Foods", mcap=20e9, ebit=1.0e9, ni=0.7e9, cfo=0.8e9, capex=0.3e9, rev_growth=0.01, fwd_pe=22.0, div_yield=0.075, stage2_rules=1, weighted_rs=-0.25)
        trap["ret_12m"] = -0.22
        trap["fcf_dividend_payout"] = 1.20
        recs.append(trap)
        # 6 more diversified peers so cross-sectional stats & OLS fit cleanly
        for idx, (sym, sec, ind, gr, pe) in enumerate([
            ("V", "Financial Services", "Credit Services", 0.14, 23.0),
            ("CRWD", "Technology", "Software - Infrastructure", 0.28, 45.0),
            ("LIN", "Basic Materials", "Specialty Chemicals", 0.10, 24.0),
            ("CAT", "Industrials", "Farm & Heavy Construction Machinery", 0.09, 15.0),
            ("COST", "Consumer Defensive", "Discount Stores", 0.09, 36.0),
            ("XOM", "Energy", "Oil & Gas Integrated", 0.05, 11.0),
        ]):
            recs.append(_make_clean_corp(sym, sector=sec, industry=ind, rev_growth=gr, fwd_pe=pe, stage2_rules=5, weighted_rs=0.10 + 0.03 * idx))

        # Attach archetype + derived metrics
        for r in recs:
            cfg = classify_archetype(r["ticker"], r["sector_raw"], r["industry_raw"])
            r["archetype_id"] = cfg.archetype_id
            r["gics_sector"] = cfg.gics_sector
            r["forensic_flag_count"] = 0
            r["sloan_accruals"] = -0.02
            r.update(compute_archetype_derived_metrics(r, cfg))

        df = pd.DataFrame(recs)
        all_pbs = ["compounder", "deep_value", "garp_growth", "multifactor_rich_cheap", "timing_catalyst", "defensive_income", "short_avoid"]
        scored_df, pb_out = run_playbooks(df, all_pbs)

        # Verify TRAP fails defensive_income sucker-yield filter
        trap_idx = scored_df.index[scored_df["ticker"] == "TRAP"][0]
        self.assertFalse(bool(pb_out["defensive_income"].filter_passed.loc[trap_idx]))

        # Test all 4 fusion modes execute cleanly
        weights = {"compounder": 0.35, "deep_value": 0.25, "garp_growth": 0.20, "timing_catalyst": 0.20}
        for mode in ("gated_ensemble", "integrated_cdf", "rrf", "weighted_z"):
            fres = run_multi_playbook_fusion(
                df=scored_df,
                playbook_results=pb_out,
                filter_playbooks=["compounder", "garp_growth"] if mode == "gated_ensemble" else [],
                rank_weights=weights,
                fusion_mode=mode,  # type: ignore[arg-type]
                min_filter_passes=1 if mode == "gated_ensemble" else None,
                max_per_archetype=1,
                region_min_quota={"HK": 1},
                top_n=5,
            )
            self.assertEqual(len(fres.finalists_df), 5)
            # Enforce max_per_archetype=1: at most 1 semis_equipment_wfe name in top 5!
            semi_cnt = (fres.finalists_df["archetype_id"] == "semis_equipment_wfe").sum()
            self.assertLessEqual(semi_cnt, 1)
            # Enforce HK region quota!
            self.assertIn("2020.HK", fres.finalists_df["ticker"].tolist())

    def test_managed_care_thin_margin_compounder_adapter(self):
        # Managed care (UNH) runs ~5% operating margin by design but high ROE & cash conversion
        recs = []
        unh = _make_clean_corp("UNH", sector="Healthcare", industry="Healthcare Plans", mcap=400e9, rev=380e9, ebit=20e9, ni=16e9, cfo=20e9, capex=2e9, eq=75e9, ta=250e9, debt=50e9, cash=25e9)
        unh["operating_margin"] = 20e9 / 380e9  # ~5.3%
        unh["roe"] = 16e9 / 75e9  # ~21.3%
        recs.append(unh)
        for i in range(4):
            recs.append(_make_clean_corp(f"PEER{i}", rev_growth=0.10 + 0.02 * i, fwd_pe=18.0 + i))
        for r in recs:
            cfg = classify_archetype(r["ticker"], r["sector_raw"], r["industry_raw"])
            r["archetype_id"] = cfg.archetype_id
            r["gics_sector"] = cfg.gics_sector
            r["forensic_flag_count"] = 0
            r["sloan_accruals"] = -0.01
            r.update(compute_archetype_derived_metrics(r, cfg))
        scored_df, pb_out = run_playbooks(pd.DataFrame(recs), ["compounder"])
        unh_idx = scored_df.index[scored_df["ticker"] == "UNH"][0]
        self.assertEqual(scored_df.at[unh_idx, "archetype_id"], "managed_care_health_insurers")
        self.assertTrue(bool(pb_out["compounder"].filter_passed.loc[unh_idx]))

    def test_presets_valid_and_complete(self):
        self.assertEqual(len(PRESETS), 6)
        for pid, pcfg in PRESETS.items():
            self.assertEqual(pid, pcfg.preset_id)
            self.assertGreater(sum(pcfg.rank_weights.values()), 0.99)

    def test_dividend_yield_normalization_and_sec_user_agent(self):
        # Sub-1% dividend stocks (e.g. GOOGL 0.33%, AAPL 0.32%) must NEVER become 33%/32%!
        googl_dy = normalize_dividend_yield({"dividendYield": 0.33, "trailingAnnualDividendYield": 0.00316, "dividendRate": 0.88}, 268.85)
        self.assertAlmostEqual(googl_dy, 0.88 / 268.85, places=5)
        self.assertLess(googl_dy, 0.01)

        # Fallback when dividendRate absent -> trailingAnnualDividendYield (decimal)
        fb1 = normalize_dividend_yield({"dividendYield": 0.33, "trailingAnnualDividendYield": 0.0032}, 268.85)
        self.assertAlmostEqual(fb1, 0.0032, places=5)

        # Fallback when only yfinance 1.8 dividendYield (percentage points) exists
        fb2 = normalize_dividend_yield({"dividendYield": 0.33}, 268.85)
        self.assertAlmostEqual(fb2, 0.0033, places=5)
        vz_dy = normalize_dividend_yield({"dividendYield": 5.9, "dividendRate": 2.83}, 47.93)
        self.assertAlmostEqual(vz_dy, 2.83 / 47.93, places=5)

        # Default SEC Fair Access User-Agent must contain an email-style contact for HTTP 200
        self.assertIn("@", SEC_USER_AGENT)


if __name__ == "__main__":
    unittest.main()
