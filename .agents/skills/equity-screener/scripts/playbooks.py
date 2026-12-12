"""Layer 3A: Seven Pluggable Institutional Equity Screening Playbooks.

All playbooks operate on 100% open public data and adapt their metrics cleanly
using each stock's Layer 4 ArchetypeConfig:
  1. `compounder`            — ROIC/ROIIC, Moat Stability, Cash Conversion, GP/A, Reverse-DCF Gap
  2. `deep_value`            — Acquirer's Multiple (Mid-Cycle for Cyclicals), VC2, Piotroski F, 3P Shareholder Yield
  3. `garp_growth`           — Mohanram G-Score, EVEG, Total Return Hurdle, BVP Rule of X (SaaS/Platforms)
  4. `multifactor_rich_cheap`— Integrated Value + Quality + Residual Momentum + FIP ID + Damodaran OLS Residual
  5. `timing_catalyst`       — Minervini Stage 2 (8/8), 52W High, 30d/90d Estimate Revisions, EPS Surprise, Form 4/13D/Spin-Off
  6. `defensive_income`      — Dividend Growth + Anti-Sucker-Yield Exclusion + FCF Coverage + Vasicek BAB / Low-Vol
  7. `short_avoid`           — Chanos Melting Ice Cube + Montier/Forensic + Roll-Up + Dilution + Lazy Prices Watchlist
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any

import numpy as np
import pandas as pd

from sector_router import ARCHETYPES, ArchetypeConfig, normalize_cross_section


@dataclass
class PlaybookOutput:
    playbook_id: str
    display_name: str
    filter_passed: pd.Series     # bool indexed by df.index
    filter_reasons: dict[str, list[str]]
    z_score: pd.Series           # float [-3, +3]
    cdf_score: pd.Series         # float [0.01, 0.99]
    rank: pd.Series              # int 1..N (1 = highest)
    top_quartile: pd.Series      # bool (True if cdf_score >= 0.75)
    diagnostics: dict[str, dict[str, Any]] = field(default_factory=dict)


# =============================================================================
# Core Quantitative Primitives (Zero scipy dependency)
# =============================================================================

def solve_reverse_dcf_implied_cagr(
    ev_usd: float | None,
    base_fcf_usd: float | None,
    wacc: float = 0.095,
    terminal_g: float = 0.03,
    horizon_years: int = 5,
) -> float | None:
    """Bisection solver for market-implied N-year FCF CAGR baked into Enterprise Value."""
    if ev_usd is None or base_fcf_usd is None or ev_usd <= 0 or base_fcf_usd <= 0:
        return None
    wacc = max(0.065, min(0.15, wacc))
    if wacc <= terminal_g + 0.01:
        wacc = terminal_g + 0.02

    def _pv_of_growth(g: float) -> float:
        pv = 0.0
        fcf_t = base_fcf_usd
        for yr in range(1, horizon_years + 1):
            fcf_t *= 1.0 + g
            pv += fcf_t / ((1.0 + wacc) ** yr)
        tv = (fcf_t * (1.0 + terminal_g)) / (wacc - terminal_g)
        pv += tv / ((1.0 + wacc) ** horizon_years)
        return pv

    lo, hi = -0.40, 1.50
    if _pv_of_growth(lo) >= ev_usd:
        return lo
    if _pv_of_growth(hi) <= ev_usd:
        return hi

    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if _pv_of_growth(mid) < ev_usd:
            lo = mid
        else:
            hi = mid
    return round(0.5 * (lo + hi), 4)


def compute_piotroski_f_score(rec: dict[str, Any], cfg: ArchetypeConfig) -> int | None:
    """Piotroski (2000) exact 9-signal binary F-Score (using lagged/avg total assets)."""
    if cfg.exempt_piotroski_f:
        return None
    s = rec.get("_series") or {}
    ta = s.get("ta") or []
    ni = s.get("ni") or []
    cfo = s.get("cfo") or []
    ltd = s.get("lt_debt") or []
    ca = s.get("ca") or []
    cl = s.get("cl") or []
    rev = s.get("rev") or []
    gp = s.get("gp") or []
    shares = s.get("shares") or []

    if len(ta) < 2 or not ta[0] or not ta[1] or ta[0] <= 0 or ta[1] <= 0:
        return None

    score = 0
    ta_beg = ta[1]
    ta_avg = 0.5 * (ta[0] + ta[1])
    ta_prev_beg = ta[2] if (len(ta) >= 3 and ta[2] and ta[2] > 0) else ta[1]
    ta_prev_avg = 0.5 * (ta[1] + ta_prev_beg)

    # 1. F_ROA > 0
    roa0 = (ni[0] / ta_beg) if (len(ni) >= 1 and ni[0] is not None) else None
    if roa0 is not None and roa0 > 0:
        score += 1
    # 2. F_CFO > 0
    cfo0_r = (cfo[0] / ta_beg) if (len(cfo) >= 1 and cfo[0] is not None) else None
    if cfo0_r is not None and cfo0_r > 0:
        score += 1
    # 3. F_delta_ROA > 0
    roa1 = (ni[1] / ta_prev_beg) if (len(ni) >= 2 and ni[1] is not None) else None
    if roa0 is not None and roa1 is not None and roa0 > roa1:
        score += 1
    # 4. F_ACCRUAL (CFO > ROA)
    if cfo0_r is not None and roa0 is not None and cfo0_r > roa0:
        score += 1
    # 5. F_delta_LEVER < 0 (de-leveraging)
    if len(ltd) >= 2 and ltd[0] is not None and ltd[1] is not None:
        if (ltd[0] / ta_avg) <= (ltd[1] / ta_prev_avg):
            score += 1
    elif (rec.get("long_term_debt_usd") or 0.0) == 0:
        score += 1
    # 6. F_delta_LIQUID > 0
    if len(ca) >= 2 and len(cl) >= 2 and all(v and v > 0 for v in (ca[0], cl[0], ca[1], cl[1])):
        if (ca[0] / cl[0]) > (ca[1] / cl[1]):
            score += 1
    # 7. F_EQ_OFFER (no meaningful net dilution: diluted shares <= +1%)
    if len(shares) >= 2 and shares[0] and shares[1] and shares[1] > 0:
        if shares[0] <= shares[1] * 1.01:
            score += 1
    else:
        iss = rec.get("equity_issuance_usd") or 0.0
        mcap = rec.get("market_cap_usd") or 1e12
        if iss <= 0.01 * mcap:
            score += 1
    # 8. F_delta_MARGIN > 0
    if len(gp) >= 2 and len(rev) >= 2 and all(v is not None for v in (gp[0], gp[1], rev[0], rev[1])) and rev[0] > 0 and rev[1] > 0:
        if (gp[0] / rev[0]) > (gp[1] / rev[1]):
            score += 1
    # 9. F_delta_TURN > 0
    if len(rev) >= 2 and rev[0] is not None and rev[1] is not None:
        if (rev[0] / ta_beg) > (rev[1] / ta_prev_beg):
            score += 1

    return score


def enrich_cross_sectional_primitives(
    df: pd.DataFrame,
    risk_free_rate: float = 0.0425,
) -> pd.DataFrame:
    """Pre-compute cross-sectional signals shared by multiple playbooks:
    - Weighted RS Percentile (0-100) & full 8-rule Minervini Stage 2 score
    - Reverse-DCF Market-Implied FCF CAGR & Expectations Gap
    - Piotroski F-Score (0-9)
    - Mohanram G-Score (0-8, auto-renormalized from 7 GAAP signals when Advertising omitted)
    - Damodaran Cross-Sectional Rich/Cheap OLS Valuation Residuals
    """
    out = df.copy()

    # 1. IBD-style Relative Strength Percentile (0-100) + Full Minervini Stage 2 (0-8)
    rs_raw = pd.to_numeric(out.get("weighted_rs_raw"), errors="coerce")
    out["rs_percentile"] = rs_raw.rank(pct=True) * 100.0
    p_rules = pd.to_numeric(out.get("minervini_stage2_price_rules"), errors="coerce").fillna(0).astype(int)
    out["minervini_stage2_score"] = p_rules + (out["rs_percentile"] >= 70.0).astype(int)

    # 2. Reverse-DCF Implied FCF CAGR & Expectations Gap + Piotroski F-Score
    rdcf_cagr: list[float | None] = []
    exp_gap: list[float | None] = []
    piotroski_scores: list[int | None] = []
    roa_vars: list[float | None] = []
    sgr_vars: list[float | None] = []
    cfroa_vals: list[float | None] = []
    rd_int_vals: list[float | None] = []
    cap_int_vals: list[float | None] = []

    for idx, row in out.iterrows():
        rec = row.to_dict()
        cfg = ARCHETYPES[str(row["archetype_id"])]

        # WACC = rf + clipped_beta * 5% ERP
        beta = row.get("beta")
        b_eff = max(0.65, min(1.65, float(beta))) if pd.notna(beta) else 1.0
        wacc = risk_free_rate + b_eff * 0.05

        # Skip Reverse-DCF for balance-sheet financials & pre-profit clinical biotech where EV/FCF is undefined
        if cfg.exempt_nd_ebitda:
            implied = None
        else:
            # Prefer primary EDGAR FCF -> True FCF ex-SBC -> Statement FCF
            base_fcf = row.get("edgar_fcf_latest_fy")
            if pd.isna(base_fcf):
                base_fcf = row.get("true_fcf_ex_sbc_usd")
            if pd.isna(base_fcf) or (base_fcf is not None and base_fcf <= 0):
                base_fcf = row.get("statement_fcf_usd")

            implied = solve_reverse_dcf_implied_cagr(
                ev_usd=row.get("enterprise_value_usd") if pd.notna(row.get("enterprise_value_usd")) else None,
                base_fcf_usd=float(base_fcf) if pd.notna(base_fcf) else None,
                wacc=wacc,
            )
        rdcf_cagr.append(implied)

        # Fundamental growth anchor (blends 3Y Rev CAGR and forward FY1 rev growth, capped at 25% base-rate realism)
        g_hist = row.get("rev_cagr_3y") if pd.notna(row.get("rev_cagr_3y")) else row.get("rev_growth_yoy")
        g_fwd = row.get("fwd_rev_growth_fy1") if pd.notna(row.get("fwd_rev_growth_fy1")) else g_hist
        g_parts = [float(x) for x in (g_hist, g_fwd) if pd.notna(x)]
        if implied is not None and g_parts:
            g_anchor = max(-0.10, min(0.28, float(np.mean(g_parts))))
            exp_gap.append(round(g_anchor - implied, 4))
        else:
            exp_gap.append(None)

        piotroski_scores.append(compute_piotroski_f_score(rec, cfg))

        # Mohanram G-Score raw inputs
        s = rec.get("_series") or {}
        ta_s = s.get("ta") or []
        ni_s = s.get("ni") or []
        cfo_s = s.get("cfo") or []
        rev_s = s.get("rev") or []
        rd_s = s.get("rd") or []
        capex_s = s.get("capex") or []

        ta_beg = ta_s[1] if (len(ta_s) >= 2 and ta_s[1] and ta_s[1] > 0) else (ta_s[0] if (ta_s and ta_s[0] and ta_s[0] > 0) else None)
        cfroa_vals.append((cfo_s[0] / ta_beg) if (cfo_s and cfo_s[0] is not None and ta_beg) else None)
        rd_int_vals.append((abs(rd_s[0]) / ta_beg) if (rd_s and rd_s[0] is not None and ta_beg) else 0.0)
        cap_int_vals.append((abs(capex_s[0]) / ta_beg) if (capex_s and capex_s[0] is not None and ta_beg) else 0.0)

        roas = [ni_s[i] / ta_s[i] for i in range(min(len(ni_s), len(ta_s))) if ni_s[i] is not None and ta_s[i] and ta_s[i] > 0]
        roa_vars.append(float(np.var(roas, ddof=1)) if len(roas) >= 3 else None)
        sgrs = [
            (rev_s[i] / rev_s[i + 1]) - 1.0
            for i in range(len(rev_s) - 1)
            if rev_s[i] is not None and rev_s[i + 1] and rev_s[i + 1] > 0
        ]
        sgr_vars.append(float(np.var(sgrs, ddof=1)) if len(sgrs) >= 2 else None)

    out["reverse_dcf_implied_cagr"] = rdcf_cagr
    out["expectations_gap"] = exp_gap
    out["piotroski_f_score"] = piotroski_scores
    out["_cfroa"] = cfroa_vals
    out["_roa_var"] = roa_vars
    out["_sgr_var"] = sgr_vars
    out["_rd_int"] = rd_int_vals
    out["_cap_int"] = cap_int_vals

    # 3. Mohanram G-Score (7 GAAP signals peer-benchmarked within archetype/GICS, auto-scaled to 0-8)
    g_scores: list[float | None] = []
    # Precompute group medians (archetype if >= 5, else GICS sector, else universe)
    def _peer_median(col: str, idx_row: Any) -> float | None:
        arch = out.at[idx_row, "archetype_id"]
        sec = out.at[idx_row, "gics_sector"]
        sub_a = pd.to_numeric(out.loc[out["archetype_id"] == arch, col], errors="coerce").dropna()
        if len(sub_a) >= 5:
            return float(sub_a.median())
        sub_s = pd.to_numeric(out.loc[out["gics_sector"] == sec, col], errors="coerce").dropna()
        if len(sub_s) >= 4:
            return float(sub_s.median())
        sub_u = pd.to_numeric(out[col], errors="coerce").dropna()
        return float(sub_u.median()) if len(sub_u) >= 2 else None

    for idx, row in out.iterrows():
        cfg = ARCHETYPES[str(row["archetype_id"])]
        if cfg.sector_family in ("bank_lender", "insurance", "reit_equity", "reit_mortgage", "clinical_biotech"):
            g_scores.append(None)
            continue
        pts = 0
        denom = 0
        # G1: ROA > peer median
        m_roa = _peer_median("roa", idx)
        if pd.notna(row.get("roa")) and m_roa is not None:
            denom += 1
            pts += int(float(row["roa"]) > m_roa)
        # G2: CFROA > peer median
        m_cf = _peer_median("_cfroa", idx)
        if pd.notna(row.get("_cfroa")) and m_cf is not None:
            denom += 1
            pts += int(float(row["_cfroa"]) > m_cf)
        # G3: CFO > Net Income
        if pd.notna(row.get("cfo_usd")) and pd.notna(row.get("net_income_usd")):
            denom += 1
            pts += int(float(row["cfo_usd"]) > float(row["net_income_usd"]))
        # G4: ROA variance < peer median
        m_rv = _peer_median("_roa_var", idx)
        if pd.notna(row.get("_roa_var")) and m_rv is not None:
            denom += 1
            pts += int(float(row["_roa_var"]) < m_rv)
        # G5: Sales growth variance < peer median
        m_sv = _peer_median("_sgr_var", idx)
        if pd.notna(row.get("_sgr_var")) and m_sv is not None:
            denom += 1
            pts += int(float(row["_sgr_var"]) < m_sv)
        # G6: R&D intensity > peer median (when peers report R&D)
        m_rd = _peer_median("_rd_int", idx)
        if pd.notna(row.get("_rd_int")) and m_rd is not None and m_rd > 0:
            denom += 1
            pts += int(float(row["_rd_int"]) > m_rd)
        # G7: CapEx intensity > peer median
        m_cap = _peer_median("_cap_int", idx)
        if pd.notna(row.get("_cap_int")) and m_cap is not None:
            denom += 1
            pts += int(float(row["_cap_int"]) > m_cap)

        if denom >= 4:
            # Scale cleanly onto canonical 0-8 Mohanram scale
            g_scores.append(round(pts * (8.0 / denom), 2))
        else:
            g_scores.append(None)
    out["mohanram_g_score"] = g_scores

    # 4. Damodaran / Wilcox Cross-Sectional OLS Valuation Residual (positive = CHEAP vs fundamentals)
    resid_col = pd.Series(np.nan, index=out.index, dtype=float)
    fam_series = out["archetype_id"].map(lambda aid: ARCHETYPES[str(aid)].sector_family)
    fin_mask = fam_series.isin(["bank_lender", "insurance", "cap_markets_asset_mgmt", "reit_mortgage"])
    corp_mask = ~fin_mask & (fam_series != "clinical_biotech")

    def _fit_ols_residual(sub_idx: pd.Index, y_col: str, x_cols: list[str], log_y: bool = True) -> None:
        sub = out.loc[sub_idx, [y_col] + x_cols].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if log_y:
            sub = sub[sub[y_col] > 0.05]
        if len(sub) < max(6, len(x_cols) + 3):
            return
        y = np.log(sub[y_col].to_numpy()) if log_y else sub[y_col].to_numpy()
        X_raw = sub[x_cols].copy()
        for c in x_cols:
            lo, hi = X_raw[c].quantile(0.025), X_raw[c].quantile(0.975)
            X_raw[c] = X_raw[c].clip(lo, hi)
        X = np.column_stack([np.ones(len(sub)), X_raw.to_numpy()])
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        y_hat = X @ coef
        # Positive residual = predicted fair multiple > actual multiple (CHEAP!)
        res = pd.Series(y_hat - y, index=sub.index)
        resid_col.loc[sub.index] = res

    # Financials: log(P/TBV) ~ ROTCE + Beta (fallback log(P/B) ~ ROE + Beta)
    _fit_ols_residual(out.index[fin_mask], "p_to_tbv", ["rotce", "beta"], log_y=True)
    missing_fin = fin_mask & resid_col.isna()
    if missing_fin.sum() >= 6:
        _fit_ols_residual(out.index[missing_fin], "p_to_b", ["roe", "beta"], log_y=True)

    # Corporates: log(EV/Invested Capital) ~ ROIC + 3Y Rev CAGR + Operating Margin + Beta
    _fit_ols_residual(out.index[corp_mask], "ev_to_ic", ["roic", "rev_cagr_3y", "operating_margin", "beta"], log_y=True)
    out["damodaran_rich_cheap_resid"] = resid_col

    return out


# =============================================================================
# Helper: Weighted Archetype-Neutral Signal Combiner Inside a Playbook
# =============================================================================

def _combine_signals(
    df: pd.DataFrame,
    signals: list[tuple[str, float, bool]],
    archetype_col: str = "archetype_id",
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Combine (column, weight, higher_is_better) into standardized Z, CDF [0,1], and Rank 1..N.
    Re-normalizes weights per row across available (non-NaN) signals so missing optional metrics
    never collapse a ticker's score unfairly."""
    z_parts: dict[str, pd.Series] = {}
    weights: dict[str, float] = {}
    for col, w, hib in signals:
        if col not in df.columns:
            continue
        z, _, _ = normalize_cross_section(df, col, archetype_col=archetype_col, higher_is_better=hib)
        z_parts[col] = z
        weights[col] = w

    comp_z = pd.Series(np.nan, index=df.index, dtype=float)
    for idx in df.index:
        num = 0.0
        den = 0.0
        for col, w in weights.items():
            val = z_parts[col].loc[idx]
            if pd.notna(val):
                num += w * float(val)
                den += w
        if den > 0:
            comp_z.loc[idx] = max(-3.0, min(3.0, num / den))

    # Re-standardize final composite Z cleanly across surviving universe for cross-playbook comparability
    valid = comp_z.dropna()
    if len(valid) >= 2 and float(valid.std(ddof=1)) > 1e-12:
        comp_z = ((comp_z - float(valid.mean())) / float(valid.std(ddof=1))).clip(-3.0, 3.0)
    else:
        comp_z = comp_z.fillna(0.0)

    cdf = comp_z.apply(
        lambda v: 0.5 * (1.0 + math.erf(v / math.sqrt(2.0))) if pd.notna(v) else 0.5
    ).clip(0.01, 0.99)
    ranks = cdf.rank(ascending=False, method="min").fillna(len(df)).astype(int)
    return comp_z, cdf, ranks


# =============================================================================
# The 7 Institutional Playbooks (Each with Archetype-Adapted Columns + Filters)
# =============================================================================

def run_playbook_compounder(df: pd.DataFrame) -> PlaybookOutput:
    """Playbook 1: Quality Compounders + Expectations Investing (Mauboussin / Fundsmith / Akre)."""
    work = df.copy()
    # Build unified archetype-adapted columns so Banks, REITs, SaaS, and Core Corporates score fairly
    eff_return = []
    eff_margin = []
    eff_cash_conv = []
    eff_val_disc = []
    passed = []
    reasons: dict[str, list[str]] = {}
    diags: dict[str, dict[str, Any]] = {}

    for idx, r in work.iterrows():
        t = str(r["ticker"])
        cfg = ARCHETYPES[str(r["archetype_id"])]
        fam = cfg.sector_family
        fail_r: list[str] = []

        if fam in ("bank_lender", "insurance", "cap_markets_asset_mgmt", "reit_mortgage"):
            ret = r.get("rotce") if pd.notna(r.get("rotce")) else r.get("roe")
            marg = (-r.get("efficiency_ratio")) if (fam in ("bank_lender", "reit_mortgage") and pd.notna(r.get("efficiency_ratio"))) else r.get("operating_margin")
            conv = r.get("roe")
            vdisc = r.get("damodaran_rich_cheap_resid")
            if pd.isna(ret) or float(ret) < 0.10:
                fail_r.append(f"low_rotce_roe ({ret:.1%})" if pd.notna(ret) else "missing_rotce_roe")
        elif fam == "reit_equity":
            ret = r.get("reit_implied_cap_rate")
            marg = r.get("operating_margin")
            conv = (-r.get("reit_affo_payout")) if pd.notna(r.get("reit_affo_payout")) else None
            vdisc = r.get("reit_affo_yield")
            if pd.notna(r.get("reit_affo_payout")) and float(r["reit_affo_payout"]) > 0.95:
                fail_r.append(f"high_affo_payout ({r['reit_affo_payout']:.0%})")
        elif fam == "clinical_biotech":
            # Pre-profit clinical biotechs are real-option catalyst plays, not mature quality compounders;
            # keep metrics on comparable [0,1] scale so runway quarters never create +3σ universe outliers.
            runway_q = r.get("cash_runway_quarters")
            ret = r.get("roic") if pd.notna(r.get("roic")) else -0.25
            marg = r.get("gross_margin")
            conv = min(1.0, float(runway_q) / 16.0) if pd.notna(runway_q) else None
            vdisc = r.get("net_cash_to_mcap")
            fail_r.append("pre_profit_clinical_biotech_not_compounder")
        elif fam == "managed_care":
            # Managed care plans run structurally thin 3-6% margins with high ROE and strong cash conversion
            ret = r.get("roe") if pd.notna(r.get("roe")) else r.get("roic")
            marg = r.get("operating_margin")
            conv = r.get("fcf_to_ni_3y") if pd.notna(r.get("fcf_to_ni_3y")) else r.get("cfo_to_ni_3y")
            vdisc = r.get("expectations_gap")
            if pd.isna(ret) or float(ret) < 0.12:
                fail_r.append(f"managed_care_roe_below_12pct ({ret:.1%})" if pd.notna(ret) else "missing_roe")
        else:
            ret = r.get("roic")
            marg = r.get("operating_margin") if cfg.thin_margin_high_turnover else r.get("gross_margin")
            conv = r.get("fcf_to_ni_3y") if pd.notna(r.get("fcf_to_ni_3y")) else r.get("cfo_to_ni_3y")
            vdisc = r.get("expectations_gap")
            if pd.isna(ret) or float(ret) < 0.12:
                fail_r.append(f"roic_below_12pct ({ret:.1%})" if pd.notna(ret) else "missing_roic")
            if pd.notna(conv) and float(conv) < 0.65:
                fail_r.append(f"weak_cash_conv ({conv:.2f}x < 0.65x)")
            rdcf = r.get("reverse_dcf_implied_cagr")
            if pd.notna(rdcf) and float(rdcf) > 0.35:
                fail_r.append(f"extreme_reverse_dcf_hurdle ({rdcf:.1%} > 35%)")

        eff_return.append(ret)
        eff_margin.append(marg)
        eff_cash_conv.append(conv)
        eff_val_disc.append(vdisc)
        passed.append(len(fail_r) == 0)
        reasons[t] = fail_r if fail_r else ["PASS"]
        diags[t] = {
            "roic_or_rotce": round(float(ret), 4) if pd.notna(ret) else None,
            "roiic_3y": round(float(r["roiic_3y"]), 4) if pd.notna(r.get("roiic_3y")) else None,
            "gp_to_assets": round(float(r["gp_to_assets"]), 4) if pd.notna(r.get("gp_to_assets")) else None,
            "reverse_dcf_cagr": round(float(r["reverse_dcf_implied_cagr"]), 4) if pd.notna(r.get("reverse_dcf_implied_cagr")) else None,
            "expectations_gap": round(float(r["expectations_gap"]), 4) if pd.notna(r.get("expectations_gap")) else None,
        }

    work["_c_ret"] = eff_return
    work["_c_marg"] = eff_margin
    work["_c_conv"] = eff_cash_conv
    work["_c_vdisc"] = eff_val_disc

    z, cdf, ranks = _combine_signals(
        work,
        [
            ("_c_ret", 0.28, True),
            ("roiic_3y", 0.12, True),
            ("_c_marg", 0.14, True),
            ("gross_margin_std", 0.10, False),
            ("_c_conv", 0.12, True),
            ("gp_to_assets", 0.10, True),
            ("_c_vdisc", 0.14, True),
        ],
    )
    return PlaybookOutput(
        playbook_id="compounder",
        display_name="Quality Compounders + Expectations",
        filter_passed=pd.Series(passed, index=df.index, dtype=bool),
        filter_reasons=reasons,
        z_score=z,
        cdf_score=cdf,
        rank=ranks,
        top_quartile=cdf >= 0.75,
        diagnostics=diags,
    )


def run_playbook_deep_value(df: pd.DataFrame) -> PlaybookOutput:
    """Playbook 2: Deep Value + Anti-Trap (Acquirer's Multiple + VC2 + Piotroski F + 3P Shareholder Yield)."""
    work = df.copy()
    primary_yield = []
    secondary_yield = []
    for _, r in work.iterrows():
        cfg = ARCHETYPES[str(r["archetype_id"])]
        fam = cfg.sector_family
        if fam in ("bank_lender", "insurance", "cap_markets_asset_mgmt", "reit_mortgage"):
            primary_yield.append((1.0 / r["p_to_tbv"]) if (pd.notna(r.get("p_to_tbv")) and r["p_to_tbv"] > 0) else r.get("b_to_p"))
            secondary_yield.append(r.get("damodaran_rich_cheap_resid"))
        elif fam == "reit_equity":
            primary_yield.append(r.get("reit_affo_yield") if pd.notna(r.get("reit_affo_yield")) else r.get("reit_ffo_yield"))
            secondary_yield.append(r.get("reit_implied_cap_rate"))
        elif fam == "clinical_biotech":
            primary_yield.append(r.get("net_cash_to_mcap"))
            secondary_yield.append(r.get("cash_runway_quarters"))
        elif cfg.cyclical_mid_cycle:
            primary_yield.append(r.get("mid_cycle_ebit_to_ev") if pd.notna(r.get("mid_cycle_ebit_to_ev")) else r.get("ebit_to_ev"))
            secondary_yield.append(r.get("mid_cycle_cfo_to_ev") if pd.notna(r.get("mid_cycle_cfo_to_ev")) else r.get("cfo_to_ev"))
        else:
            primary_yield.append(r.get("ebit_to_ev"))
            secondary_yield.append(r.get("fcf_to_ev") if pd.notna(r.get("fcf_to_ev")) else r.get("cfo_to_ev"))

    work["_dv_p1"] = primary_yield
    work["_dv_p2"] = secondary_yield

    z, cdf, ranks = _combine_signals(
        work,
        [
            ("_dv_p1", 0.28, True),
            ("_dv_p2", 0.18, True),
            ("fwd_e_to_p", 0.16, True),
            ("b_to_p", 0.10, True),
            ("shareholder_yield_3p", 0.14, True),
            ("piotroski_f_score", 0.14, True),
        ],
    )

    passed = []
    reasons: dict[str, list[str]] = {}
    diags: dict[str, dict[str, Any]] = {}
    for idx, r in work.iterrows():
        t = str(r["ticker"])
        cfg = ARCHETYPES[str(r["archetype_id"])]
        fail_r: list[str] = []
        f_sc = r.get("piotroski_f_score")
        if not cfg.exempt_piotroski_f and pd.notna(f_sc) and int(f_sc) < 6:
            fail_r.append(f"piotroski_f_below_6 ({int(f_sc)}/9)")
        if float(cdf.loc[idx]) < 0.45:
            fail_r.append(f"value_score_below_median ({cdf.loc[idx]:.2f})")
        passed.append(len(fail_r) == 0)
        reasons[t] = fail_r if fail_r else ["PASS"]
        diags[t] = {
            "ev_to_ebit": round(float(r["ev_to_ebit"]), 2) if pd.notna(r.get("ev_to_ebit")) else None,
            "piotroski_f": int(f_sc) if pd.notna(f_sc) else None,
            "shareholder_yield_3p": round(float(r["shareholder_yield_3p"]), 4) if pd.notna(r.get("shareholder_yield_3p")) else None,
        }

    return PlaybookOutput(
        playbook_id="deep_value",
        display_name="Deep Value + Piotroski F + Shareholder Yield",
        filter_passed=pd.Series(passed, index=df.index, dtype=bool),
        filter_reasons=reasons,
        z_score=z,
        cdf_score=cdf,
        rank=ranks,
        top_quartile=cdf >= 0.75,
        diagnostics=diags,
    )


def run_playbook_garp_growth(df: pd.DataFrame) -> PlaybookOutput:
    """Playbook 3: Growth Quality & GARP (Mohanram G-Score + EVEG + Total Return Hurdle + Rule of X)."""
    work = df.copy()
    g_core = []
    tr_hurdle = []
    eveg_vals = []
    eff_metric = []
    passed = []
    reasons: dict[str, list[str]] = {}
    diags: dict[str, dict[str, Any]] = {}

    for idx, r in work.iterrows():
        t = str(r["ticker"])
        arch = str(r["archetype_id"])
        fail_r: list[str] = []

        # Growth rate: prefer 3Y CAGR blended with forward FY1 revenue growth (prevents single-quarter cyclical spike!)
        rev_cagr = r.get("rev_cagr_3y") if pd.notna(r.get("rev_cagr_3y")) else r.get("rev_growth_yoy")
        fwd_g = r.get("fwd_rev_growth_fy1") if pd.notna(r.get("fwd_rev_growth_fy1")) else rev_cagr
        g_parts = [float(x) for x in (rev_cagr, fwd_g) if pd.notna(x)]
        g_blend = float(np.mean(g_parts)) if g_parts else None
        g_capped = max(-0.20, min(0.45, g_blend)) if g_blend is not None else None
        g_core.append(g_capped)

        # Total Return Hurdle = True FCF Yield + Growth
        tfcf_y = r.get("true_fcf_yield") if pd.notna(r.get("true_fcf_yield")) else r.get("fcf_yield")
        tr_hurdle.append((float(tfcf_y) + g_capped) if (pd.notna(tfcf_y) and g_capped is not None) else None)

        # EVEG (EV/EBITDA / (Growth%)), capped cleanly
        ev_eb = r.get("ev_to_ebitda")
        if pd.notna(ev_eb) and float(ev_eb) > 0 and g_capped is not None and g_capped > 0.03:
            eveg_vals.append(min(10.0, float(ev_eb) / (g_capped * 100.0)))
        else:
            eveg_vals.append(None)

        # Sector-specific growth quality metric
        cfg = ARCHETYPES[arch]
        if cfg.sector_family == "saas_platform":
            eff_metric.append(r.get("rule_of_x"))
        elif cfg.inventory_sensitive and cfg.cyclical_mid_cycle:
            inv_diff = r.get("inv_minus_rev_growth")
            eff_metric.append(-float(inv_diff) if pd.notna(inv_diff) else r.get("rd_to_sales"))
        else:
            eff_metric.append(r.get("operating_margin"))

        # Filter gate
        if g_blend is None or g_blend < 0.08:
            fail_r.append(f"growth_below_8pct ({g_blend:.1%})" if g_blend is not None else "missing_growth")
        g_sc = r.get("mohanram_g_score")
        if pd.notna(g_sc) and float(g_sc) < 4.0:
            fail_r.append(f"mohanram_g_below_4 ({g_sc:.1f}/8)")
        if cfg.sector_family == "saas_platform" and pd.notna(r.get("true_fcf_ex_sbc_usd")) and float(r["true_fcf_ex_sbc_usd"]) <= 0:
            fail_r.append("negative_true_fcf_ex_sbc")

        passed.append(len(fail_r) == 0)
        reasons[t] = fail_r if fail_r else ["PASS"]
        diags[t] = {
            "growth_blend": round(g_blend, 4) if g_blend is not None else None,
            "mohanram_g": float(g_sc) if pd.notna(g_sc) else None,
            "rule_of_x": round(float(r["rule_of_x"]), 1) if pd.notna(r.get("rule_of_x")) else None,
            "eveg": round(eveg_vals[-1], 2) if eveg_vals[-1] is not None else None,
        }

    work["_g_blend"] = g_core
    work["_g_tr"] = tr_hurdle
    work["_g_eveg"] = eveg_vals
    work["_g_eff"] = eff_metric

    z, cdf, ranks = _combine_signals(
        work,
        [
            ("_g_blend", 0.25, True),
            ("mohanram_g_score", 0.20, True),
            ("_g_tr", 0.20, True),
            ("_g_eveg", 0.15, False),
            ("_g_eff", 0.20, True),
        ],
    )
    return PlaybookOutput(
        playbook_id="garp_growth",
        display_name="GARP, Mohanram G-Score & Rule of X",
        filter_passed=pd.Series(passed, index=df.index, dtype=bool),
        filter_reasons=reasons,
        z_score=z,
        cdf_score=cdf,
        rank=ranks,
        top_quartile=cdf >= 0.75,
        diagnostics=diags,
    )


def run_playbook_multifactor_rich_cheap(df: pd.DataFrame) -> PlaybookOutput:
    """Playbook 4: Integrated Multi-Factor Quant (Value + Quality + Residual Mom + FIP ID + Damodaran OLS)."""
    work = df.copy()
    val_proxy = []
    qual_proxy = []
    for _, r in work.iterrows():
        fam = ARCHETYPES[str(r["archetype_id"])].sector_family
        if fam in ("bank_lender", "insurance", "cap_markets_asset_mgmt", "reit_mortgage"):
            val_proxy.append((1.0 / r["p_to_tbv"]) if (pd.notna(r.get("p_to_tbv")) and r["p_to_tbv"] > 0) else r.get("b_to_p"))
            qual_proxy.append(r.get("rotce") if pd.notna(r.get("rotce")) else r.get("roe"))
        else:
            val_proxy.append(r.get("cfo_to_ev") if pd.notna(r.get("cfo_to_ev")) else r.get("ebit_to_ev"))
            qual_proxy.append(r.get("gp_to_assets") if pd.notna(r.get("gp_to_assets")) else r.get("roic"))
    work["_mf_val"] = val_proxy
    work["_mf_qual"] = qual_proxy

    z, cdf, ranks = _combine_signals(
        work,
        [
            ("_mf_val", 0.16, True),
            ("fwd_e_to_p", 0.12, True),
            ("_mf_qual", 0.18, True),
            ("sloan_accruals", 0.10, False),
            ("residual_mom_12_1", 0.18, True),
            ("fip_id", 0.10, False),  # more negative ID = smoother Frog-in-the-Pan drift!
            ("damodaran_rich_cheap_resid", 0.16, True),
        ],
    )

    passed = (cdf >= 0.45).tolist()
    reasons: dict[str, list[str]] = {}
    diags: dict[str, dict[str, Any]] = {}
    for idx, r in work.iterrows():
        t = str(r["ticker"])
        ok = float(cdf.loc[idx]) >= 0.45
        reasons[t] = ["PASS"] if ok else [f"multifactor_cdf_below_0.45 ({cdf.loc[idx]:.2f})"]
        diags[t] = {
            "residual_mom": round(float(r["residual_mom_12_1"]), 2) if pd.notna(r.get("residual_mom_12_1")) else None,
            "fip_id": round(float(r["fip_id"]), 3) if pd.notna(r.get("fip_id")) else None,
            "damodaran_resid": round(float(r["damodaran_rich_cheap_resid"]), 3) if pd.notna(r.get("damodaran_rich_cheap_resid")) else None,
        }

    return PlaybookOutput(
        playbook_id="multifactor_rich_cheap",
        display_name="Integrated Multi-Factor + Damodaran Rich/Cheap",
        filter_passed=pd.Series(passed, index=df.index, dtype=bool),
        filter_reasons=reasons,
        z_score=z,
        cdf_score=cdf,
        rank=ranks,
        top_quartile=cdf >= 0.75,
        diagnostics=diags,
    )


def run_playbook_timing_catalyst(df: pd.DataFrame) -> PlaybookOutput:
    """Playbook 5: Timing, Estimate Revisions & Catalysts (Minervini Stage 2, 30d/90d Revisions, Form 4/13D/Spin-Off)."""
    work = df.copy()
    rev_breadth_avg = []
    rev_mag_avg = []
    catalyst_bonus = []
    passed = []
    reasons: dict[str, list[str]] = {}
    diags: dict[str, dict[str, Any]] = {}

    for idx, r in work.iterrows():
        t = str(r["ticker"])
        b_parts = [float(r[c]) for c in ("eps_rev_breadth_30d_fy1", "eps_rev_breadth_30d_fy2") if pd.notna(r.get(c))]
        m_parts = [float(r[c]) for c in ("eps_rev_mag_90d_fy1", "eps_rev_mag_90d_fy2") if pd.notna(r.get(c))]
        b_val = float(np.mean(b_parts)) if b_parts else None
        m_val = float(np.mean(m_parts)) if m_parts else None
        rev_breadth_avg.append(b_val)
        rev_mag_avg.append(m_val)

        # Smart-money / event catalyst score (0 to ~4)
        cat = 0.0
        n_ins = r.get("form4_cluster_buyers_60d")
        if pd.notna(n_ins) and int(n_ins) >= 2:
            cat += min(2.0, 0.75 * int(n_ins))
        if r.get("edgar_activist_13d_12m"):
            cat += 1.0
        if r.get("edgar_spinoff_form10_12m"):
            cat += 1.0
        if pd.notna(r.get("net_buyback_yield")) and float(r["net_buyback_yield"]) >= 0.03:
            cat += 0.5
        if pd.notna(r.get("analyst_count")) and float(r["analyst_count"]) <= 3:
            cat += 0.5  # Orphan / Neglected firm bonus
        catalyst_bonus.append(cat)

        st2 = int(r.get("minervini_stage2_score") or 0)
        above_200 = bool(r.get("above_sma200")) if pd.notna(r.get("above_sma200")) else False
        hi_prox = float(r["high_52w_proximity"]) if pd.notna(r.get("high_52w_proximity")) else 0.0
        ok = (st2 >= 5) or (above_200 and hi_prox >= 0.75) or (b_val is not None and b_val >= 0.15)
        passed.append(ok)
        reasons[t] = ["PASS"] if ok else [f"weak_trend_and_revisions (Stage2={st2}/8, 52W={hi_prox:.0%})"]
        diags[t] = {
            "stage2_score": st2,
            "rs_pct": round(float(r["rs_percentile"]), 1) if pd.notna(r.get("rs_percentile")) else None,
            "rev_breadth_30d": round(b_val, 3) if b_val is not None else None,
            "rev_mag_90d": round(m_val, 3) if m_val is not None else None,
            "eps_surprise_last_q": round(float(r["eps_surprise_last_q"]), 3) if pd.notna(r.get("eps_surprise_last_q")) else None,
            "form4_buyers_60d": int(n_ins) if pd.notna(n_ins) else 0,
            "catalyst_pts": round(cat, 2),
        }

    work["_tc_breadth"] = rev_breadth_avg
    work["_tc_mag"] = rev_mag_avg
    work["_tc_cat"] = catalyst_bonus

    z, cdf, ranks = _combine_signals(
        work,
        [
            ("minervini_stage2_score", 0.24, True),
            ("high_52w_proximity", 0.14, True),
            ("fip_id", 0.10, False),
            ("_tc_breadth", 0.20, True),
            ("_tc_mag", 0.12, True),
            ("eps_surprise_avg_4q", 0.10, True),
            ("_tc_cat", 0.10, True),
        ],
    )
    return PlaybookOutput(
        playbook_id="timing_catalyst",
        display_name="Timing, Revisions & Smart-Money Catalysts",
        filter_passed=pd.Series(passed, index=df.index, dtype=bool),
        filter_reasons=reasons,
        z_score=z,
        cdf_score=cdf,
        rank=ranks,
        top_quartile=cdf >= 0.75,
        diagnostics=diags,
    )


def run_playbook_defensive_income(df: pd.DataFrame) -> PlaybookOutput:
    """Playbook 6: Defensive Income & Low-Volatility (Anti-Sucker-Yield + Dividend Growth + BAB/Low-Vol)."""
    work = df.copy()
    dy_series = pd.to_numeric(work.get("dividend_yield"), errors="coerce")
    payers = dy_series[dy_series > 0.002]
    top25_yield_cutoff = float(payers.quantile(0.75)) if len(payers) >= 4 else 0.06

    safe_dy = []
    passed = []
    reasons: dict[str, list[str]] = {}
    diags: dict[str, dict[str, Any]] = {}

    for idx, r in work.iterrows():
        t = str(r["ticker"])
        dy = float(r["dividend_yield"]) if pd.notna(r.get("dividend_yield")) else 0.0
        payout = float(r["fcf_dividend_payout"]) if pd.notna(r.get("fcf_dividend_payout")) else None
        ret12 = float(r["ret_12m"]) if pd.notna(r.get("ret_12m")) else 0.0
        beta = float(r["vasicek_bab_beta"]) if pd.notna(r.get("vasicek_bab_beta")) else (float(r["beta"]) if pd.notna(r.get("beta")) else None)

        sucker_yield = (dy >= top25_yield_cutoff and dy > 0.03) and (
            (payout is not None and payout > 0.80) or ret12 < -0.10
        )
        safe_dy.append(0.0 if sucker_yield else min(dy, 0.08))

        fail_r: list[str] = []
        if sucker_yield:
            fail_r.append(f"sucker_yield_trap (DY={dy:.1%}, payout={payout}, ret12m={ret12:.1%})")
        if beta is not None and beta > 1.15:
            fail_r.append(f"high_beta_for_defensive ({beta:.2f} > 1.15)")

        passed.append(len(fail_r) == 0)
        reasons[t] = fail_r if fail_r else ["PASS"]
        diags[t] = {
            "div_yield": round(dy, 4),
            "div_streak_yrs": int(r.get("div_growth_streak_years") or 0),
            "sucker_yield_flag": sucker_yield,
            "bab_beta": round(beta, 2) if beta is not None else None,
            "vol_252d": round(float(r["vol_252d"]), 3) if pd.notna(r.get("vol_252d")) else None,
        }

    work["_di_safe_dy"] = safe_dy
    z, cdf, ranks = _combine_signals(
        work,
        [
            ("_di_safe_dy", 0.18, True),
            ("div_growth_streak_years", 0.16, True),
            ("fcf_dividend_coverage", 0.14, True),
            ("vasicek_bab_beta", 0.20, False),
            ("vol_252d", 0.18, False),
            ("max_drawdown_5y", 0.14, True),  # closer to 0 (less negative) is better!
        ],
    )
    return PlaybookOutput(
        playbook_id="defensive_income",
        display_name="Defensive Income (Anti-Sucker-Yield) & Low-Vol",
        filter_passed=pd.Series(passed, index=df.index, dtype=bool),
        filter_reasons=reasons,
        z_score=z,
        cdf_score=cdf,
        rank=ranks,
        top_quartile=cdf >= 0.75,
        diagnostics=diags,
    )


def run_playbook_short_avoid(df: pd.DataFrame) -> PlaybookOutput:
    """Playbook 7: Short / Avoid Watchlist (Chanos Melting Ice Cube + Forensic + Roll-Up + Dilution + Lazy Prices)."""
    work = df.copy()
    archetype_hits = []
    passed = []
    reasons: dict[str, list[str]] = {}
    diags: dict[str, dict[str, Any]] = {}

    for idx, r in work.iterrows():
        t = str(r["ticker"])
        hits: list[str] = []

        # 1. Chanos Melting Ice Cube
        rev_cagr = r.get("rev_cagr_3y")
        roic = r.get("roic")
        if pd.notna(rev_cagr) and float(rev_cagr) < 0.02 and pd.notna(roic) and float(roic) < 0.07:
            hits.append("melting_ice_cube")
        # 2. Accounting Cracks + Rich Valuation (Montier/Beneish/Dechow)
        ps = r.get("p_to_sales")
        tri_cnt = int(r.get("forensic_flag_count") or 0)
        if tri_cnt >= 2 and pd.notna(ps) and float(ps) > 2.0:
            hits.append(f"accounting_cracks_plus_rich_ps ({tri_cnt} flags, P/S={ps:.1f}x)")
        # 3. Debt-Fueled Serial Acquirer Roll-Up
        ag = r.get("total_asset_growth_1y")
        gw = r.get("goodwill_to_equity")
        nd = r.get("net_debt_to_ebitda")
        if pd.notna(ag) and float(ag) > 0.20 and pd.notna(gw) and float(gw) > 1.0 and pd.notna(nd) and float(nd) > 3.5:
            hits.append("serial_acquirer_rollup")
        # 4. Cash Incinerator / Dilution
        sbc_r = r.get("sbc_to_revenue")
        dil = r.get("diluted_share_growth_1y")
        tfcf = r.get("true_fcf_ex_sbc_usd")
        if (pd.notna(tfcf) and float(tfcf) < 0 and pd.notna(dil) and float(dil) > 0.05) or (pd.notna(sbc_r) and float(sbc_r) > 0.20):
            hits.append("cash_burn_or_heavy_dilution")
        # 5. Low Mohanram G-Score glamour blowup
        g_sc = r.get("mohanram_g_score")
        if pd.notna(g_sc) and float(g_sc) <= 2.0:
            hits.append(f"low_mohanram_g ({g_sc:.1f}/8)")
        # 6. Lazy Prices 10-K Risk-Factor churn
        lp = r.get("lazy_prices_cosine_sim")
        if pd.notna(lp) and float(lp) < 0.78:
            hits.append(f"lazy_prices_churn ({lp:.2f})")

        archetype_hits.append(len(hits))
        passed.append(len(hits) >= 2)
        reasons[t] = hits if hits else ["LOW_SHORT_SIGNAL"]
        # Squeeze overlay warnings
        si = r.get("short_pct_float")
        dtc = r.get("short_days_to_cover")
        squeeze_warn = bool((pd.notna(si) and float(si) > 0.15) or (pd.notna(dtc) and float(dtc) > 5.0))
        diags[t] = {
            "short_archetypes_hit": hits,
            "short_pct_float": round(float(si), 3) if pd.notna(si) else None,
            "days_to_cover": round(float(dtc), 1) if pd.notna(dtc) else None,
            "squeeze_risk_warning": squeeze_warn,
        }

    work["_sh_hits"] = archetype_hits
    z, cdf, ranks = _combine_signals(
        work,
        [
            ("_sh_hits", 0.30, True),
            ("forensic_flag_count", 0.20, True),
            ("p_to_sales", 0.12, True),
            ("rev_cagr_3y", 0.14, False),
            ("roic", 0.12, False),
            ("diluted_share_growth_1y", 0.12, True),
        ],
    )
    return PlaybookOutput(
        playbook_id="short_avoid",
        display_name="Short / Avoid Red-Flag Watchlist",
        filter_passed=pd.Series(passed, index=df.index, dtype=bool),
        filter_reasons=reasons,
        z_score=z,
        cdf_score=cdf,
        rank=ranks,
        top_quartile=cdf >= 0.75,
        diagnostics=diags,
    )


PLAYBOOK_REGISTRY = {
    "compounder": run_playbook_compounder,
    "deep_value": run_playbook_deep_value,
    "garp_growth": run_playbook_garp_growth,
    "multifactor_rich_cheap": run_playbook_multifactor_rich_cheap,
    "timing_catalyst": run_playbook_timing_catalyst,
    "defensive_income": run_playbook_defensive_income,
    "short_avoid": run_playbook_short_avoid,
}


def run_playbooks(
    df: pd.DataFrame,
    playbook_ids: list[str],
    risk_free_rate: float = 0.0425,
) -> tuple[pd.DataFrame, dict[str, PlaybookOutput]]:
    """Enrich cross-sectional primitives once, then evaluate all requested playbooks."""
    enriched_df = enrich_cross_sectional_primitives(df, risk_free_rate=risk_free_rate)
    outputs: dict[str, PlaybookOutput] = {}
    for pid in playbook_ids:
        fn = PLAYBOOK_REGISTRY.get(pid)
        if fn is None:
            raise ValueError(f"Unknown playbook '{pid}'. Available: {sorted(PLAYBOOK_REGISTRY)}")
        outputs[pid] = fn(enriched_df)
    return enriched_df, outputs
