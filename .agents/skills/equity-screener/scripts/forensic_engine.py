"""Layer 2: Sector-Aware Forensic Accounting, Financial Distress & Governance Gate.

Implements primary-source-verified institutional forensic & solvency models:
  - Beneish M-Score (1999, 8-var & 5-var fallback)
  - Dechow F-Score (2011, Model 1 SEC AAER misstatement probability)
  - Montier C-Score (2008, 6-flag checklist with 2% materiality deadband)
  - Sloan (1996) Cash-Flow Accruals & Hirshleifer (2004) NOA Balance-Sheet Bloat
  - Altman Z (1968) & Z'' (1995) Bankruptcy Models
  - Ohlson O-Score (1980) 9-variable Logit (with FRED GNPDEF rebased 1968=100)
  - Bharath & Shumway (2008) Closed-Form Naive Merton Distance-to-Default (DD)
  - Campbell, Hilscher & Szilagyi (2008) CHS 12-Month Hybrid Failure Hazard
  - BIS Zombie / 12-Month Debt Liquidity Wall / SBC Dilution / Serial Roll-Up / Lazy Prices

Every model respects the ticker's Layer 4 ArchetypeConfig exemptions so banks,
insurers, REITs, SaaS, franchisors, utilities, and clinical biotechs are never
falsely rejected by incompatible industrial accounting formulas.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import re
from typing import Any, Literal

from sector_router import ArchetypeConfig


# Approximate S&P 500 total market cap in USD for CHS RSIZE scaling
_SP500_APPROX_CAP_USD = 52e12


def _get_pair(series: dict[str, list[float | None]], key: str) -> tuple[float | None, float | None]:
    vals = series.get(key) or []
    t0 = vals[0] if len(vals) >= 1 else None
    t1 = vals[1] if len(vals) >= 2 else None
    return t0, t1


def _safe_ratio(num: float | None, den: float | None, min_abs_den: float = 1e-6) -> float | None:
    if num is None or den is None or abs(den) < min_abs_den:
        return None
    val = num / den
    return val if math.isfinite(val) else None


def compute_beneish_m_score(rec: dict[str, Any], cfg: ArchetypeConfig) -> tuple[float | None, str]:
    """Beneish (1999) 8-variable M-Score (5-variable fallback if SGAI/LVGI/TATA unavailable)."""
    if cfg.exempt_beneish_m:
        return None, "exempt_archetype"
    s = rec.get("_series") or {}
    rev0, rev1 = _get_pair(s, "rev")
    gp0, gp1 = _get_pair(s, "gp")
    ar0, ar1 = _get_pair(s, "ar")
    ca0, ca1 = _get_pair(s, "ca")
    cl0, cl1 = _get_pair(s, "cl")
    ta0, ta1 = _get_pair(s, "ta")
    ppe0, ppe1 = _get_pair(s, "net_ppe")
    da0, da1 = _get_pair(s, "da")
    sga0, sga1 = _get_pair(s, "sga")
    ltd0, ltd1 = _get_pair(s, "lt_debt")
    ni0, _ = _get_pair(s, "ni")
    cfo0, _ = _get_pair(s, "cfo")

    # Core 5 indices
    dsri = _safe_ratio(_safe_ratio(ar0, rev0), _safe_ratio(ar1, rev1))
    gm0 = _safe_ratio(gp0, rev0)
    gm1 = _safe_ratio(gp1, rev1)
    gmi = _safe_ratio(gm1, gm0) if (gm0 and gm0 > 0.02 and gm1 and gm1 > 0.02) else None
    sgi = _safe_ratio(rev0, rev1) if (rev1 and rev1 > 0) else None

    aqi = None
    if all(v is not None for v in (ca0, ppe0, ta0, ca1, ppe1, ta1)) and ta0 > 0 and ta1 > 0:
        soft0 = 1.0 - ((ca0 + ppe0) / ta0)
        soft1 = 1.0 - ((ca1 + ppe1) / ta1)
        if soft1 > 0.02 and soft0 >= 0:
            aqi = soft0 / soft1
        else:
            aqi = 1.0

    depi = None
    if all(v is not None for v in (da0, ppe0, da1, ppe1)):
        d_rate0 = _safe_ratio(abs(da0), ppe0 + abs(da0))
        d_rate1 = _safe_ratio(abs(da1), ppe1 + abs(da1))
        if d_rate0 and d_rate1 and d_rate0 > 0.01:
            depi = d_rate1 / d_rate0

    if any(v is None for v in (dsri, gmi, aqi, sgi, depi)):
        return None, "insufficient_inputs"

    # Clamp extreme ratio outliers caused by tiny denominators so M-Score stays diagnostic
    dsri = max(0.2, min(4.0, dsri))
    gmi = max(0.2, min(4.0, gmi))
    aqi = max(0.2, min(4.0, aqi))
    sgi = max(0.2, min(4.0, sgi))
    depi = max(0.2, min(4.0, depi))

    # Optional 3 variables for full 8-var specification
    sgai = _safe_ratio(_safe_ratio(sga0, rev0), _safe_ratio(sga1, rev1))
    lvgi = None
    if all(v is not None for v in (cl0, ta0, cl1, ta1)) and ta0 > 0 and ta1 > 0:
        l0 = (cl0 + (ltd0 or 0.0)) / ta0
        l1 = (cl1 + (ltd1 or 0.0)) / ta1
        if l1 > 0.02:
            lvgi = l0 / l1
    tata = _safe_ratio((ni0 - cfo0) if (ni0 is not None and cfo0 is not None) else None, ta0)

    if sgai is not None and lvgi is not None and tata is not None:
        sgai = max(0.2, min(4.0, sgai))
        lvgi = max(0.2, min(4.0, lvgi))
        tata = max(-0.5, min(0.5, tata))
        m8 = (
            -4.84
            + 0.920 * dsri
            + 0.528 * gmi
            + 0.404 * aqi
            + 0.892 * sgi
            + 0.115 * depi
            - 0.172 * sgai
            + 4.679 * tata
            - 0.327 * lvgi
        )
        return round(m8, 4), "8_var"

    m5 = -6.065 + 0.823 * dsri + 0.906 * gmi + 0.593 * aqi + 0.717 * sgi + 0.107 * depi
    return round(m5, 4), "5_var"


def compute_dechow_f_score(rec: dict[str, Any], cfg: ArchetypeConfig) -> float | None:
    """Dechow, Ge, Larson & Sloan (2011) Model 1 Accounting Misstatement F-Score."""
    if cfg.exempt_dechow_f:
        return None
    s = rec.get("_series") or {}
    ta0, ta1 = _get_pair(s, "ta")
    ca0, ca1 = _get_pair(s, "ca")
    cl0, cl1 = _get_pair(s, "cl")
    cash0, cash1 = _get_pair(s, "cash")
    ar0, ar1 = _get_pair(s, "ar")
    inv0, inv1 = _get_pair(s, "inv")
    ppe0, _ = _get_pair(s, "net_ppe")
    rev0, rev1 = _get_pair(s, "rev")
    ni0, ni1 = _get_pair(s, "ni")
    tl0, tl1 = _get_pair(s, "tl")
    debt0, debt1 = _get_pair(s, "debt")
    iss_eq = (s.get("iss_eq") or [None])[0]
    iss_debt = (s.get("iss_debt") or [None])[0]

    if not all(v is not None for v in (ta0, ta1, cash0, ppe0, rev0, rev1, ni0, ni1)) or ta0 <= 0 or ta1 <= 0:
        return None
    avg_ta = 0.5 * (ta0 + ta1)

    # RSST comprehensive accruals via change in Net Operating Assets + Net Financial Assets proxy
    if all(v is not None for v in (tl0, tl1)):
        noa0 = (ta0 - cash0) - (tl0 - (debt0 or 0.0))
        noa1 = (ta1 - (cash1 or 0.0)) - (tl1 - (debt1 or 0.0))
        rsst = max(-1.0, min(1.0, (noa0 - noa1) / avg_ta))
    else:
        cfo0 = (s.get("cfo") or [None])[0]
        if cfo0 is None:
            return None
        rsst = max(-1.0, min(1.0, (ni0 - cfo0) / avg_ta))

    d_rec = ((ar0 - ar1) / avg_ta) if (ar0 is not None and ar1 is not None) else 0.0
    d_inv = ((inv0 - inv1) / avg_ta) if (inv0 is not None and inv1 is not None) else 0.0
    soft_assets = max(0.0, min(1.0, (ta0 - ppe0 - cash0) / ta0))

    # Delta Cash Sales (requires AR_{t-2} for exact lag; fallback to YoY sales adjusted for latest dAR)
    ar_vals = s.get("ar") or []
    if len(ar_vals) >= 3 and all(v is not None for v in ar_vals[:3]):
        cs0 = rev0 - (ar_vals[0] - ar_vals[1])
        cs1 = rev1 - (ar_vals[1] - ar_vals[2])
        d_cash_sales = ((cs0 / cs1) - 1.0) if cs1 > 0 else 0.0
    else:
        cs0 = rev0 - ((ar0 - ar1) if (ar0 is not None and ar1 is not None) else 0.0)
        d_cash_sales = ((cs0 / rev1) - 1.0) if rev1 > 0 else 0.0
    d_cash_sales = max(-1.0, min(3.0, d_cash_sales))

    # Delta ROA
    ta_vals = s.get("ta") or []
    avg_ta_prev = 0.5 * (ta1 + ta_vals[2]) if (len(ta_vals) >= 3 and ta_vals[2] and ta_vals[2] > 0) else ta1
    d_roa = (ni0 / avg_ta) - (ni1 / avg_ta_prev)
    d_roa = max(-1.0, min(1.0, d_roa))

    # Actual Issuance indicator (issued equity or debt > 1% of avg TA to avoid trivial option exercises)
    issued = 1.0 if ((iss_eq and abs(iss_eq) > 0.01 * avg_ta) or (iss_debt and abs(iss_debt) > 0.01 * avg_ta)) else 0.0

    logit = (
        -7.893
        + 0.790 * rsst
        + 2.518 * max(-0.5, min(0.5, d_rec))
        + 1.191 * max(-0.5, min(0.5, d_inv))
        + 1.979 * soft_assets
        + 0.171 * d_cash_sales
        - 0.932 * d_roa
        + 1.029 * issued
    )
    prob = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, logit))))
    return round(prob / 0.0037, 4)


def compute_montier_c_score(rec: dict[str, Any], cfg: ArchetypeConfig) -> int | None:
    """Montier (2008) 6-flag 'Cooking the Books' score with 2% materiality deadband."""
    if cfg.exempt_montier_c:
        return None
    s = rec.get("_series") or {}
    rev0, rev1 = _get_pair(s, "rev")
    ni0, ni1 = _get_pair(s, "ni")
    cfo0, cfo1 = _get_pair(s, "cfo")
    ar0, ar1 = _get_pair(s, "ar")
    inv0, inv1 = _get_pair(s, "inv")
    gp0, gp1 = _get_pair(s, "gp")
    oca0, oca1 = _get_pair(s, "oca")
    da0, da1 = _get_pair(s, "da")
    gppe0, gppe1 = _get_pair(s, "gross_ppe")
    ta0, ta1 = _get_pair(s, "ta")

    if rev0 is None or rev1 is None or ta0 is None or ta1 is None:
        return None

    score = 0
    # 1. Growing divergence between Net Income and CFO
    if all(v is not None for v in (ni0, cfo0, ni1, cfo1)) and ta0 > 0 and ta1 > 0:
        if (ni0 - cfo0) / ta0 > (ni1 - cfo1) / ta1 + 0.005 and cfo0 < ni0:
            score += 1
    # 2. Increasing DSO (> +2% relative deadband)
    if all(v is not None for v in (ar0, ar1)) and rev0 > 0 and rev1 > 0:
        dso0 = (ar0 / rev0) * 365.0
        dso1 = (ar1 / rev1) * 365.0
        if dso1 > 0 and dso0 > dso1 * 1.02:
            score += 1
    # 3. Increasing DIO (> +2% relative deadband)
    if all(v is not None for v in (inv0, inv1, gp0, gp1)):
        cogs0 = rev0 - gp0
        cogs1 = rev1 - gp1
        if cogs0 > 0 and cogs1 > 0:
            dio0 = (inv0 / cogs0) * 365.0
            dio1 = (inv1 / cogs1) * 365.0
            if dio1 > 0 and dio0 > dio1 * 1.02:
                score += 1
    # 4. Increasing Other Current Assets / Revenues (> +2% relative deadband)
    if all(v is not None for v in (oca0, oca1)) and rev0 > 0 and rev1 > 0:
        if (oca0 / rev0) > (oca1 / rev1) * 1.02 and (oca0 / rev0) > 0.01:
            score += 1
    # 5. Declining Depreciation / Gross PP&E (> 2% relative drop)
    if all(v is not None for v in (da0, da1, gppe0, gppe1)) and gppe0 > 0 and gppe1 > 0:
        dr0 = abs(da0) / gppe0
        dr1 = abs(da1) / gppe1
        if dr1 > 0 and dr0 < dr1 * 0.98:
            score += 1
    # 6. High Total Asset Growth (> 10%)
    if ta1 > 0 and ((ta0 / ta1) - 1.0) > 0.10:
        score += 1
    return score


def compute_accruals_and_noa(rec: dict[str, Any], cfg: ArchetypeConfig) -> tuple[float | None, float | None]:
    """Sloan (1996) CF-statement accruals & Hirshleifer (2004) NOA / Lagged Total Assets."""
    if cfg.exempt_noa_accruals:
        return None, None
    s = rec.get("_series") or {}
    ta0, ta1 = _get_pair(s, "ta")
    ni0, _ = _get_pair(s, "ni")
    cfo0, _ = _get_pair(s, "cfo")
    cash0, _ = _get_pair(s, "cash")
    tl0, _ = _get_pair(s, "tl")
    debt0, _ = _get_pair(s, "debt")

    sloan = None
    if all(v is not None for v in (ni0, cfo0, ta0, ta1)) and (ta0 + ta1) > 0:
        sloan = round((ni0 - cfo0) / (0.5 * (ta0 + ta1)), 4)

    noa_ratio = None
    if all(v is not None for v in (ta0, ta1, tl0)) and ta1 > 0:
        noa = (ta0 - (cash0 or 0.0)) - (tl0 - (debt0 or 0.0))
        noa_ratio = round(noa / ta1, 4)

    return sloan, noa_ratio


def compute_altman_z(rec: dict[str, Any], cfg: ArchetypeConfig) -> tuple[float | None, str]:
    """Altman Z (1968 public manufacturing) or Z'' (1995 non-manufacturing)."""
    if cfg.exempt_altman_z or cfg.negative_wc_normal or cfg.negative_book_buyback_normal:
        return None, "exempt_archetype"
    ta = rec.get("total_assets_usd")
    wc = rec.get("working_capital_usd")
    re = rec.get("retained_earnings_usd")
    ebit = rec.get("ebit_usd")
    tl = rec.get("total_liabilities_usd")
    mcap = rec.get("market_cap_usd")
    eq = rec.get("stockholders_equity_usd")
    rev = rec.get("revenue_usd")
    if not all(v is not None for v in (ta, wc, re, ebit, tl)) or ta <= 0 or tl <= 0:
        return None, "insufficient_inputs"

    x1 = wc / ta
    x2 = re / ta
    x3 = ebit / ta
    use_mfg = cfg.gics_sector in ("Industrials", "Materials", "Energy") or cfg.archetype_id in (
        "semis_design_fabless",
        "semis_equipment_wfe",
        "tech_hardware_components",
        "cleantech_solar_energy_tech",
        "pharma_large_commercial",
        "medtech_life_science_tools",
        "autos_ev_components",
        "homebuilders_durables",
    )
    if use_mfg and mcap is not None and rev is not None:
        x4 = mcap / tl
        x5 = rev / ta
        z = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 1.0 * x5
        return round(z, 3), "Z_mfg"
    if eq is not None:
        x4 = eq / tl
        z2 = 6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4
        return round(z2, 3), "Z2_non_mfg"
    return None, "insufficient_inputs"


def compute_ohlson_o_score(
    rec: dict[str, Any],
    cfg: ArchetypeConfig,
    gnp_deflator_1968: float = 625.0,
) -> float | None:
    """Ohlson (1980) 9-variable bankruptcy probability (0-1)."""
    if cfg.exempt_ohlson_o or cfg.negative_book_buyback_normal:
        return None
    ta = rec.get("total_assets_usd")
    tl = rec.get("total_liabilities_usd")
    wc = rec.get("working_capital_usd")
    ca = rec.get("current_assets_usd")
    cl = rec.get("current_liabilities_usd")
    ni = rec.get("net_income_usd")
    cfo = rec.get("cfo_usd")
    s = rec.get("_series") or {}
    ni0, ni1 = _get_pair(s, "ni")
    if not all(v is not None for v in (ta, tl, wc, ca, cl, ni, cfo)) or ta <= 0 or ca <= 0 or tl <= 0:
        return None
    if gnp_deflator_1968 <= 0:
        gnp_deflator_1968 = 625.0

    size_term = math.log(max(1.0, ta / gnp_deflator_1968))
    tlta = tl / ta
    wcta = wc / ta
    clca = min(10.0, cl / ca)
    oeneg = 1.0 if tl > ta else 0.0
    nita = ni / ta
    futl = max(-5.0, min(5.0, cfo / tl))
    intwo = 1.0 if (ni0 is not None and ni1 is not None and ni0 < 0 and ni1 < 0) else 0.0
    chin = 0.0
    if ni0 is not None and ni1 is not None and (abs(ni0) + abs(ni1)) > 0:
        chin = (ni0 - ni1) / (abs(ni0) + abs(ni1))

    o = (
        -1.32
        - 0.407 * size_term
        + 6.03 * tlta
        - 1.43 * wcta
        + 0.0757 * clca
        - 1.72 * oeneg
        - 2.37 * nita
        - 1.83 * futl
        + 0.285 * intwo
        - 0.521 * chin
    )
    return round(1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, o)))), 5)


def compute_naive_merton_dd(rec: dict[str, Any], cfg: ArchetypeConfig) -> float | None:
    """Bharath & Shumway (2008) Closed-Form Naive Merton Distance-to-Default."""
    if cfg.sector_family in ("bank_lender", "insurance", "cap_markets_asset_mgmt", "reit_mortgage"):
        return None
    e = rec.get("market_cap_usd")
    sig_e = rec.get("vol_252d")
    if not e or e <= 0 or not sig_e or sig_e <= 0:
        return None

    std = rec.get("current_debt_usd")
    ltd = rec.get("long_term_debt_usd")
    tot_debt = rec.get("total_debt_usd")
    if std is not None or ltd is not None:
        d = (std or 0.0) + 0.5 * (ltd or 0.0)
    elif tot_debt is not None:
        d = 0.65 * tot_debt
    else:
        d = 0.0

    if d <= 1e-6:
        return 20.0  # Debt-free fortress

    v = e + d
    sig_d = 0.05 + 0.25 * sig_e
    sig_a = (e / v) * sig_e + (d / v) * sig_d
    if sig_a <= 1e-6:
        return None
    ret_12m = rec.get("ret_12m")
    mu = max(-0.50, min(0.50, ret_12m)) if ret_12m is not None else 0.05
    dd = (math.log(v / d) + (mu - 0.5 * sig_a * sig_a)) / sig_a
    return round(max(-5.0, min(25.0, dd)), 3)


def compute_chs_failure_prob(rec: dict[str, Any], cfg: ArchetypeConfig) -> float | None:
    """Campbell, Hilscher & Szilagyi (2008) 12-Month Hybrid Distress Hazard Probability."""
    if cfg.exempt_chs_distress:
        return None
    me = rec.get("market_cap_usd")
    tl = rec.get("total_liabilities_usd")
    cash = rec.get("cash_and_sti_usd") or 0.0
    eq = rec.get("stockholders_equity_usd")
    sig_3m = rec.get("sigma_3m") or rec.get("vol_252d")
    exret = rec.get("chs_exretavg")
    px_usd = rec.get("price_usd")
    if not all(v is not None for v in (me, tl, sig_3m, exret, px_usd)) or me <= 0 or px_usd <= 0:
        return None
    mta = me + max(0.0, tl)
    if mta <= 0:
        return None

    # Geometrically decayed 4-quarter NI/MTA (fallback to annual NI/4/MTA for HKEX semi-annual)
    q_ni = [v for v in (rec.get("_series") or {}).get("q_ni", []) if v is not None]
    if len(q_ni) >= 4:
        phi = 2.0 ** (-1.0 / 3.0)
        ws = [phi ** k for k in range(4)]  # most recent highest weight
        w_sum = sum(ws)
        nimtaavg = sum(w * (q / mta) for w, q in zip(ws, q_ni[:4])) / w_sum
    elif rec.get("net_income_usd") is not None:
        nimtaavg = (rec["net_income_usd"] / 4.0) / mta
    else:
        return None
    nimtaavg = max(-0.5, min(0.5, nimtaavg))

    tlmta = max(0.0, min(1.0, tl / mta))
    cashmta = max(0.0, min(1.0, cash / mta))
    rsize = math.log(max(1e-9, me / _SP500_APPROX_CAP_USD))
    mb = max(0.1, min(100.0, me / eq)) if (eq and eq > 0) else 25.0
    price_c = math.log(min(px_usd, 15.0))
    sigma_c = min(3.0, sig_3m)

    chs = (
        -9.164
        - 20.264 * nimtaavg
        + 1.416 * tlmta
        - 7.129 * max(-0.5, min(0.5, exret))
        + 1.411 * sigma_c
        - 0.045 * rsize
        - 2.132 * cashmta
        + 0.075 * mb
        - 0.058 * price_c
    )
    return round(1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, chs)))), 5)


@dataclass
class ForensicResult:
    ticker: str
    archetype_id: str
    forensic_status: Literal["PASS", "WARN", "FAIL_HARD", "FAIL_TRIANGULATED"]
    hard_kill_reasons: list[str] = field(default_factory=list)
    triangulated_flags: list[str] = field(default_factory=list)
    data_quality_warnings: list[str] = field(default_factory=list)
    beneish_m_score: float | None = None
    beneish_variant: str = ""
    dechow_f_score: float | None = None
    montier_c_score: int | None = None
    sloan_accruals: float | None = None
    noa_to_lagged_ta: float | None = None
    altman_z_score: float | None = None
    altman_variant: str = ""
    ohlson_o_prob: float | None = None
    naive_merton_dd: float | None = None
    chs_12m_prob: float | None = None


def evaluate_forensics(
    rec: dict[str, Any],
    cfg: ArchetypeConfig,
    hard_filters: dict[str, Any] | None = None,
    macro: dict[str, float] | None = None,
    triangulation_fail_count: int = 3,
    enforce_hard_filters: bool = True,
) -> ForensicResult:
    """Run complete Layer 1 eligibility + Layer 2 forensic & solvency evaluation."""
    hf = hard_filters or {}
    gnp = (macro or {}).get("gnp_deflator_1968_base", 625.0)

    hard_kills: list[str] = []
    tri_flags: list[str] = []
    warnings: list[str] = list(rec.get("archetype_warnings") or [])

    ticker = rec["ticker"]

    # ---- Layer 1 Hard Eligibility Gates (fail-closed) ----
    if enforce_hard_filters:
        excl_tickers = {t.upper() for t in hf.get("excluded_tickers", [])}
        if ticker in excl_tickers or ticker.replace(".HK", "").lstrip("0") in {
            t.replace(".HK", "").lstrip("0") for t in excl_tickers if ".HK" in t or t.isdigit()
        }:
            hard_kills.append("excluded_ticker")

        excl_sectors = {s.lower() for s in hf.get("excluded_sectors", [])}
        if excl_sectors and (
            (rec.get("sector_raw") or "").lower() in excl_sectors
            or cfg.gics_sector.lower() in excl_sectors
            or cfg.archetype_id in excl_sectors
        ):
            hard_kills.append("excluded_sector_or_industry")

        min_mcap_m = hf.get("min_market_cap_usd_m")
        mcap_usd = rec.get("market_cap_usd")
        if min_mcap_m is not None:
            if mcap_usd is None or (mcap_usd / 1e6) < float(min_mcap_m):
                hard_kills.append("below_min_market_cap")

        min_adv_m = hf.get("min_avg_daily_dollar_vol_m")
        adv_usd = rec.get("adv_60d_median_usd")
        if min_adv_m is not None:
            if adv_usd is None or (adv_usd / 1e6) < float(min_adv_m):
                hard_kills.append("below_min_liquidity")

        max_beta = hf.get("max_beta")
        beta = rec.get("beta")
        if max_beta is not None:
            if beta is None:
                hard_kills.append("missing_beta")  # fail-closed!
            elif beta > float(max_beta):
                hard_kills.append(f"above_max_beta ({beta:.2f} > {max_beta})")

        # Archetype-aware leverage ceiling (e.g., REITs/Utilities <= 6.5x, Telecom <= 4.5x, Banks exempt, Visa NOT exempt)
        max_nd = hf.get("max_net_debt_to_ebitda")
        if max_nd is not None and not cfg.exempt_nd_ebitda:
            eff_max_nd = max(float(max_nd), cfg.max_nd_ebitda_override) if cfg.max_nd_ebitda_override else float(max_nd)
            nd_eb = rec.get("mid_cycle_nd_ebitda") if cfg.cyclical_mid_cycle and rec.get("mid_cycle_nd_ebitda") is not None else rec.get("net_debt_to_ebitda")
            if nd_eb is not None and nd_eb > eff_max_nd:
                hard_kills.append(f"above_max_leverage ({nd_eb:.2f}x > {eff_max_nd:.1f}x)")

        # Fail-closed Interest Coverage on debt-carrying non-exempt firms (debt-free firms get explicit debt_free_pass)
        min_icr = hf.get("min_interest_coverage")
        if min_icr is not None and not cfg.exempt_icr:
            eff_min_icr = min(float(min_icr), cfg.min_icr_override) if cfg.min_icr_override else float(min_icr)
            icr = rec.get("interest_coverage")
            icr_status = rec.get("interest_coverage_status")
            if icr_status == "debt_free_pass":
                pass
            elif icr is None:
                warnings.append("ICR_UNAVAILABLE: non-exempt debt-carrying issuer missing interest expense line")
            elif icr < eff_min_icr:
                hard_kills.append(f"below_min_interest_coverage ({icr:.2f}x < {eff_min_icr:.1f}x)")

        if hf.get("require_positive_fcf") and not cfg.exempt_fcf_positive:
            fcf_val = rec.get("edgar_fcf_latest_fy") if rec.get("edgar_fcf_latest_fy") is not None else rec.get("statement_fcf_usd")
            if fcf_val is None or fcf_val <= 0:
                hard_kills.append("negative_fcf")

    # ---- Compute All Layer 2 Forensic & Distress Scores ----
    m_score, m_var = compute_beneish_m_score(rec, cfg)
    f_score = compute_dechow_f_score(rec, cfg)
    c_score = compute_montier_c_score(rec, cfg)
    sloan, noa_ratio = compute_accruals_and_noa(rec, cfg)
    z_score, z_var = compute_altman_z(rec, cfg)
    o_prob = compute_ohlson_o_score(rec, cfg, gnp_deflator_1968=gnp)
    merton_dd = compute_naive_merton_dd(rec, cfg)
    chs_prob = compute_chs_failure_prob(rec, cfg)

    # ---- Layer 2 Hard Kill-Switches (Unambiguous Distress / Governance / Biotech Runway) ----
    if cfg.min_cash_runway_quarters is not None:
        runway = rec.get("cash_runway_quarters")
        if runway is not None and runway < cfg.min_cash_runway_quarters:
            hard_kills.append(f"biotech_short_cash_runway ({runway:.1f}Q < {cfg.min_cash_runway_quarters:.0f}Q)")

    # 12-Month Debt Liquidity Wall (non-financials)
    if not cfg.exempt_nd_ebitda:
        curr_debt = rec.get("current_debt_usd")
        cash = rec.get("cash_and_sti_usd") or 0.0
        icr = rec.get("interest_coverage")
        if curr_debt and curr_debt > cash * 1.5 and icr is not None and icr < 1.5:
            hard_kills.append(f"debt_liquidity_wall_12m (CurrDebt > 1.5x Cash & ICR {icr:.2f}x < 1.5x)")

    # Severe market-implied + hybrid distress confirmation
    if merton_dd is not None and merton_dd < 1.0 and chs_prob is not None and chs_prob > 0.025:
        hard_kills.append(f"severe_distress (Merton DD {merton_dd:.2f} < 1.0 & CHS {chs_prob:.1%} > 2.5%)")

    # EDGAR Pass-2 Audit Integrity hard alerts
    if rec.get("edgar_auditor_change_8k_12m"):
        warnings.append("EDGAR_8K_401: Auditor change filed in last 12m (verify resignation vs routine rotation)")
        tri_flags.append("auditor_change_8k_401")
    if rec.get("edgar_late_nt_filing_12m"):
        tri_flags.append("late_filing_nt_10k_10q")

    # ---- Layer 2 Triangulated Accounting & Quality Red Flags ----
    if m_score is not None and m_score > -1.78:
        tri_flags.append(f"beneish_m_score ({m_score:.2f} > -1.78)")
    if f_score is not None and f_score > 1.85:
        tri_flags.append(f"dechow_f_score ({f_score:.2f} > 1.85)")
    if c_score is not None and c_score >= 5:
        tri_flags.append(f"montier_c_score ({c_score}/6 >= 5)")
    if noa_ratio is not None and noa_ratio > 0.85:
        tri_flags.append(f"hirshleifer_noa_bloat (NOA/TA={noa_ratio:.2f} > 0.85)")
    if sloan is not None and sloan > 0.10:
        tri_flags.append(f"high_accruals (Sloan={sloan:.2f} > 0.10)")

    cfo_ni = rec.get("cfo_to_ni_3y")
    if cfo_ni is not None and cfo_ni < 0.70 and not cfg.exempt_fcf_positive:
        tri_flags.append(f"weak_cash_conversion_3y (CFO/NI={cfo_ni:.2f}x < 0.70x)")

    sbc_rev = rec.get("sbc_to_revenue")
    true_fcf = rec.get("true_fcf_ex_sbc_usd")
    if sbc_rev is not None and sbc_rev > 0.15 and true_fcf is not None and true_fcf < 0:
        tri_flags.append(f"phantom_fcf_sbc_trap (SBC/Rev={sbc_rev:.1%} & FCF-SBC < 0)")

    dil_g = rec.get("diluted_share_growth_1y")
    if dil_g is not None and dil_g > 0.05 and cfg.sector_family != "clinical_biotech":
        tri_flags.append(f"share_dilution ({dil_g:.1%}/yr > 5%)")

    ag = rec.get("total_asset_growth_1y")
    gw_eq = rec.get("goodwill_to_equity")
    if ag is not None and ag > 0.30 and gw_eq is not None and gw_eq > 1.0:
        tri_flags.append(f"serial_acquirer_rollup (AG={ag:.1%} & GW/Eq={gw_eq:.2f}x)")

    if z_score is not None:
        cutoff = 1.81 if z_var == "Z_mfg" else 1.10
        if z_score < cutoff:
            tri_flags.append(f"altman_{z_var}_distress ({z_score:.2f} < {cutoff})")
    if o_prob is not None and o_prob > 0.50:
        tri_flags.append(f"ohlson_distress (P={o_prob:.1%} > 50%)")
    if merton_dd is not None and merton_dd < 1.5:
        tri_flags.append(f"low_merton_dd ({merton_dd:.2f} < 1.5)")
    if chs_prob is not None and chs_prob > 0.015:
        tri_flags.append(f"elevated_chs_distress ({chs_prob:.1%} > 1.5%)")

    lp_cos = rec.get("lazy_prices_cosine_sim")
    if lp_cos is not None and lp_cos < 0.75:
        tri_flags.append(f"lazy_prices_10k_churn (CosineSim={lp_cos:.2f} < 0.75)")

    # ---- Data-Quality Warnings (Informational, never silent) ----
    if rec.get("fcf_feed_mismatch_warning"):
        warnings.append("YAHOO_FCF_MISMATCH: Yahoo summary FCF differs >20% from statement CFO-CapEx (using statement FCF)")
    if rec.get("edgar_vs_yahoo_fcf_divergence"):
        warnings.append("EDGAR_FCF_DIVERGENCE: Primary SEC 10-K FCF differs >25% from Yahoo statement FCF")
    if rec.get("currency_mismatch"):
        warnings.append(
            f"FX_ALIGNED: Financials in {rec.get('financial_currency')}, shares in {rec.get('trade_currency')} (converted to USD)"
        )
    if rec.get("statement_basis") == "FY_annual":
        warnings.append("ANNUAL_FY_BASIS: Quarterly cashflow unavailable (e.g. HKEX semi-annual); using latest annual FY")
    if rec.get("beta_1y_daily") is not None and rec.get("beta_5y_monthly") is not None:
        if abs(rec["beta_1y_daily"] - rec["beta_5y_monthly"]) > 0.35:
            warnings.append(
                f"BETA_BASIS_SPREAD: 5Y monthly beta={rec['beta_5y_monthly']:.2f} vs 1Y daily beta={rec['beta_1y_daily']:.2f}"
            )

    # Determine final Layer 2 verdict
    if hard_kills:
        status: Literal["PASS", "WARN", "FAIL_HARD", "FAIL_TRIANGULATED"] = "FAIL_HARD"
    elif len(tri_flags) >= triangulation_fail_count:
        status = "FAIL_TRIANGULATED"
    elif tri_flags:
        status = "WARN"
    else:
        status = "PASS"

    return ForensicResult(
        ticker=ticker,
        archetype_id=cfg.archetype_id,
        forensic_status=status,
        hard_kill_reasons=hard_kills,
        triangulated_flags=tri_flags,
        data_quality_warnings=warnings,
        beneish_m_score=m_score,
        beneish_variant=m_var,
        dechow_f_score=f_score,
        montier_c_score=c_score,
        sloan_accruals=sloan,
        noa_to_lagged_ta=noa_ratio,
        altman_z_score=z_score,
        altman_variant=z_var,
        ohlson_o_prob=o_prob,
        naive_merton_dd=merton_dd,
        chs_12m_prob=chs_prob,
    )


def _first_number(text: str) -> str | None:
    m = re.search(r"-?\d+(?:\.\d+)?%?", text)
    return m.group(0) if m else None


def explain_forensic_item(raw_text: str, severity: str = "DATA_WARNING") -> dict[str, str]:
    """Translate any Layer 2 hard-kill, forensic flag, or data-quality warning into plain English.

    Returns a structured dict: {code, severity, title, raw, implication, verify}.
    """
    code = raw_text.split(":")[0].split(" (")[0].strip()
    num = _first_number(raw_text)

    # ---- Triangulated Accounting & Distress Flags ----
    if code == "dechow_f_score":
        val_txt = f"A score of {num} implies roughly {num}x the average company's probability" if num else "Scores above 1.85 imply materially elevated probability"
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Dechow F-Score (SEC Misstatement Risk)",
            "raw": raw_text,
            "implication": (
                f"Scaled likelihood of an SEC-style material accounting misstatement (1.00 = average firm baseline; >1.85 = elevated risk; >2.45 = high risk). "
                f"{val_txt} of aggressive accounting, typically driven by rapid receivables/inventory buildup, rising non-cash 'soft' assets, falling cash-sales ratios, or fresh stock/debt issuance."
            ),
            "verify": "Check receivables/inventory growth vs. sales, revenue-recognition footnotes, and whether recent M&A or genuine order-backlog expansion temporarily inflated working capital.",
        }
    if code == "beneish_m_score":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Beneish M-Score (Earnings Manipulation Risk)",
            "raw": raw_text,
            "implication": (
                f"Composite of 8 manipulation ratios (typical clean firm ≈ -2.22; cutoff > -1.78). "
                f"Crossing -1.78 ({num or 'above cutoff'}) implies reported earnings may be pulled forward or boosted via faster receivables, shrinking gross margins, deferred expenses, slower depreciation, or high accruals."
            ),
            "verify": "Inspect Days Sales Outstanding (DSO) changes, capitalized-cost footnotes, depreciation useful-life changes, and CFO vs. Net Income divergence.",
        }
    if code == "montier_c_score":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Montier C-Score (6-Flag Cooking-the-Books Checklist)",
            "raw": raw_text,
            "implication": (
                f"Counts 6 discrete accounting red flags (cutoff >= 5/6; observed {num or '>=5'}/6): NI diverging from CFO, rising DSO, rising DIO, rising other current assets, falling depreciation rate, and rapid asset expansion. "
                "Hitting 5–6 simultaneously implies multiple independent working-capital and balance-sheet cracks."
            ),
            "verify": "Identify which specific flags fired (especially DSO/DIO jumps and 'other current assets') and check for channel stuffing or capitalized operating costs.",
        }
    if code == "hirshleifer_noa_bloat":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Hirshleifer Net Operating Asset (NOA) Bloat",
            "raw": raw_text,
            "implication": (
                f"Net Operating Assets / Lagged Total Assets ({num or '>0.85'} vs. cutoff >0.85) measures cumulative historical accounting profits parked on the balance sheet rather than converted into cash. "
                "Elevated NOA/TA historically predicts lower future returns and earnings mean reversion."
            ),
            "verify": "Confirm whether high NOA reflects bloated receivables/goodwill/capitalized costs or a benign capital-intensive / equity-accounted JV holding structure (common in HK/infrastructure groups).",
        }
    if code == "high_accruals":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Sloan High Cash-Flow Accruals",
            "raw": raw_text,
            "implication": (
                f"(Net Income - Operating Cash Flow) / Avg Total Assets exceeded 10% ({num or '>0.10'}), meaning a large chunk of reported profit is non-cash accounting accruals rather than cash collected—which historically reverses."
            ),
            "verify": "Inspect the cash-flow statement working-capital bridge to see whether cash was trapped in unpaid customer receivables or unsold inventory.",
        }
    if code == "weak_cash_conversion_3y":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Weak 3-Year Operating Cash Conversion (CFO/NI)",
            "raw": raw_text,
            "implication": (
                f"3-year Operating Cash Flow / Net Income ({num or '<0.70'}x vs. cutoff <0.70x) implies less than 70 cents of real operating cash reached the bank per dollar of reported earnings—a persistent earnings-quality warning."
            ),
            "verify": "Check if cash is consumed by rising working capital or if profits come mainly from equity-accounted JVs/associates (under IFRS/HKFRS, dividends from associates often sit in Investing Cash Flow, not CFO).",
        }
    if code == "phantom_fcf_sbc_trap":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Phantom FCF / Stock-Based Compensation (SBC) Trap",
            "raw": raw_text,
            "implication": (
                "Stock-based compensation exceeds 15% of revenue AND True FCF (Statement FCF minus SBC) is negative. "
                "Headline 'positive Free Cash Flow' is an accounting illusion sustained by paying staff in dilutive stock instead of cash."
            ),
            "verify": "Compare SBC expense against annual share buybacks and net diluted share count growth to measure real per-share economic cash flow.",
        }
    if code == "share_dilution":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Elevated Annual Share Dilution",
            "raw": raw_text,
            "implication": (
                f"Diluted share count expanded by {num or '>5%'} in one year (cutoff >5%/yr). "
                "Issuing stock at this pace directly erodes per-share earnings, FCF, and book-value compounding—especially damaging if issued at depressed multiples."
            ),
            "verify": "Check whether dilution came from a one-off accretive acquisition/restructuring (e.g., subsidiary buyout) or recurring equity raises / convertible debt / heavy SBC.",
        }
    if code == "serial_acquirer_rollup":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Serial Acquirer Roll-Up Risk",
            "raw": raw_text,
            "implication": (
                "1-year total asset growth exceeded 30% while Goodwill & Intangibles already exceed 1.0x stockholders' equity. "
                "Implies headline growth is being bought via aggressive M&A rather than organic demand, creating future goodwill-impairment and integration risk."
            ),
            "verify": "Disaggregate organic revenue growth from acquired revenue in MD&A and check acquisition purchase multiples and earn-out liabilities.",
        }
    if code in ("altman_Z_mfg_distress", "altman_Z2_distress"):
        zone = "manufacturing distress zone (<1.81; safe >2.99)" if code == "altman_Z_mfg_distress" else "non-manufacturing distress zone (<1.10; safe >2.60)"
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Altman Z-Score Balance-Sheet Distress",
            "raw": raw_text,
            "implication": (
                f"Score ({num or 'below cutoff'}) sits inside the {zone}, reflecting weak combinations of working capital, retained earnings, EBIT/Assets, and equity cushion relative to total liabilities."
            ),
            "verify": "Check debt maturities, interest coverage, and whether low working capital or thin margins are cyclical trough stress vs. structural negative-WC business models.",
        }
    if code == "ohlson_distress":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Ohlson O-Score Bankruptcy Probability",
            "raw": raw_text,
            "implication": (
                f"Macro-adjusted logistic failure probability ({num or '>50%'} vs. cutoff >50%) flags elevated 12-month financial-distress odds driven by leverage, low liquidity, or consecutive net losses."
            ),
            "verify": "Inspect debt covenants, unrestricted cash vs. near-term maturities, and whether book equity is distorted by share buybacks or non-cash write-downs.",
        }
    if code == "low_merton_dd":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Low Bharath-Shumway Merton Distance-to-Default",
            "raw": raw_text,
            "implication": (
                f"Distance-to-Default ({num or '<1.5'} sigma vs. cutoff <1.5; healthy large-caps typically >4.0) implies equity market value and stock volatility place asset value within {num or '<1.5'} standard deviations of debt default over 12 months."
            ),
            "verify": "Review debt maturity wall, credit spreads/bond yields, and whether temporary equity volatility spiked DD downward despite ample cash.",
        }
    if code == "elevated_chs_distress":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Elevated CHS 12-Month Failure Hazard",
            "raw": raw_text,
            "implication": (
                f"Campbell-Hilscher-Szilagyi hybrid failure probability ({num or '>1.5%'} vs. cutoff >1.5%; healthy firms typically <0.1%) puts the stock in the empirical high-distress tail based on losses, leverage, low cash, high volatility, and severe negative stock returns."
            ),
            "verify": "Check liquidity runway, operating loss trajectory, and creditor refinancing access before considering any contrarian entry.",
        }
    if code == "lazy_prices_10k_churn":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Lazy Prices 10-K Risk-Factor Churn",
            "raw": raw_text,
            "implication": (
                f"Year-over-year cosine similarity of SEC 10-K Item 1A Risk Factors dropped to {num or '<0.75'} (1.00 = unchanged; cutoff <0.75). "
                "Heavy annual risk-factor rewrites empirically precede negative earnings surprises, regulatory actions, or operational shocks."
            ),
            "verify": "Read the redlined Item 1A Risk Factors additions in the latest 10-K to pinpoint newly disclosed legal, customer, or liquidity threats.",
        }
    if code in ("auditor_change_8k_401", "EDGAR_8K_401"):
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "SEC Form 8-K Item 4.01 Auditor Change",
            "raw": raw_text,
            "implication": "The company changed external auditors within the last 12 months—one of the highest-signal governance and accounting-integrity alerts when an auditor resigns or cites disagreements.",
            "verify": "Open the Form 8-K Item 4.01 filing directly to confirm routine fee rotation vs. auditor resignation, reportable events, or internal-control material weaknesses.",
        }
    if code == "late_filing_nt_10k_10q":
        return {
            "code": code,
            "severity": "FORENSIC_FLAG",
            "title": "Late SEC Filing Notice (Form NT 10-K / NT 10-Q)",
            "raw": raw_text,
            "implication": "Management notified the SEC it could not file audited/reviewed financials on time, frequently signaling audit sign-off friction, restatement reviews, or internal-control failures.",
            "verify": "Read the NT filing explanation and check whether subsequent financial statements were filed cleanly without restatements.",
        }

    # ---- Hard Kill-Switches ----
    if code == "debt_liquidity_wall_12m":
        return {
            "code": code,
            "severity": "HARD_KILL",
            "title": "12-Month Debt Liquidity Wall",
            "raw": raw_text,
            "implication": "Short-term debt due within 12 months exceeds 1.5x cash & short-term investments while operating profit covers interest below 1.5x—signaling acute refinancing risk.",
            "verify": "Check undrawn revolving credit facilities and whether GAAP EBIT was distorted by non-cash fair-value write-downs (e.g., IFRS/HKFRS REIT property revaluations).",
        }
    if code == "biotech_short_cash_runway":
        return {
            "code": code,
            "severity": "HARD_KILL",
            "title": "Clinical Biotech Cash-Runway Cliff",
            "raw": raw_text,
            "implication": f"Estimated cash runway ({num or '<6'} quarters vs. minimum 6Q) implies the biotech will likely need dilutive secondary equity offerings before major clinical milestones.",
            "verify": "Check post-quarter cash raises, milestone payments, and R&D burn guidance in the latest 10-Q.",
        }
    if code == "severe_distress":
        return {
            "code": code,
            "severity": "HARD_KILL",
            "title": "Confirmed Severe Solvency Distress (Merton DD + CHS)",
            "raw": raw_text,
            "implication": "Both market-implied Distance-to-Default (<1.0 sigma) and the CHS 12M failure model (>2.5%) confirm extreme bankruptcy/restructuring risk.",
            "verify": "Avoid for long-only investment unless conducting specialized distressed-debt / restructuring analysis.",
        }
    if code == "negative_fcf":
        return {
            "code": code,
            "severity": "HARD_KILL",
            "title": "Negative Statement Free Cash Flow",
            "raw": raw_text,
            "implication": "Latest full-year statement FCF (CFO minus CapEx) is negative, failing the `--require-positive-fcf` gate.",
            "verify": "Distinguish deliberate growth-CapEx investment cycles (e.g., AI data centers or new factories with strong positive CFO) from structural operating cash burn (negative CFO).",
        }
    if code == "above_max_leverage":
        return {
            "code": code,
            "severity": "HARD_KILL",
            "title": "Above Archetype Net Debt / EBITDA Ceiling",
            "raw": raw_text,
            "implication": "Net leverage exceeds the active sector-adjusted ceiling, leaving narrower margin of safety if earnings contract.",
            "verify": "Check debt maturity schedule, fixed-vs-floating rate mix, and whether EBITDA is depressed at a cyclical trough.",
        }
    if code == "below_min_interest_coverage":
        return {
            "code": code,
            "severity": "HARD_KILL",
            "title": "Below Minimum Interest Coverage (ICR)",
            "raw": raw_text,
            "implication": "Operating income (EBIT) covers annual interest expense below the configured minimum threshold.",
            "verify": "Confirm whether EBIT includes one-off impairments or restructuring charges vs. core cash EBITDA coverage.",
        }
    if code in ("above_max_beta", "missing_beta"):
        return {
            "code": code,
            "severity": "HARD_KILL",
            "title": "Beta Risk Cap / Missing Return History",
            "raw": raw_text,
            "implication": "Stock volatility sensitivity exceeds the configured `--max-beta` ceiling (or lacks enough price history to pass fail-closed).",
            "verify": "Inspect recent listing date or structural volatility regime before relaxing `--max-beta`.",
        }
    if code in ("below_min_market_cap", "below_min_liquidity", "excluded_ticker", "excluded_sector"):
        return {
            "code": code,
            "severity": "HARD_KILL",
            "title": "Universe Eligibility Filter Exclusion",
            "raw": raw_text,
            "implication": f"Excluded deterministically by Layer 1 hard eligibility filter (`{code}`).",
            "verify": "Adjust CLI hard-filter thresholds if you intentionally want smaller, less liquid, or excluded names in scope.",
        }

    # ---- Non-Blocking Data-Quality & Cyclical Warnings ----
    if code == "PEAK_CYCLE_MARGIN":
        return {
            "code": code,
            "severity": "DATA_WARNING",
            "title": "Peak-Cycle Operating Margin Alert",
            "raw": raw_text,
            "implication": (
                "Current operating margin is more than 1.35x its multi-year historical median. "
                "For cyclical industries (mining, energy, semis, autos), trailing P/E and EV/EBIT look artificially cheap right before margins revert to mid-cycle."
            ),
            "verify": "Value the business on normalized mid-cycle margins (or commodity strip prices) rather than peak spot earnings.",
        }
    if code == "INVENTORY_BLOAT":
        return {
            "code": code,
            "severity": "DATA_WARNING",
            "title": "Inventory Growing Faster Than Revenue",
            "raw": raw_text,
            "implication": (
                "Inventory expanded materially faster than sales (>10% spread for Semis/Solar; >5% for Retail/Apparel/Hardware/Industrials), which can signal slowing end-demand, channel stuffing, or future gross-margin markdowns."
            ),
            "verify": "Check management's inventory breakdown (raw materials vs. finished goods) to separate genuine firm-order backlog / pre-launch stocking from unsold product buildup.",
        }
    if code == "INORGANIC_GROWTH_CHECK":
        return {
            "code": code,
            "severity": "DATA_WARNING",
            "title": "Rapid 1-Year Total Asset Expansion (>25%)",
            "raw": raw_text,
            "implication": (
                "Total assets grew over 25% in a single year. Rapid asset growth empirically drags future returns when funded by M&A or over-investment, and can mask sluggish organic demand."
            ),
            "verify": "Verify whether the asset jump came from accretive organic cash/CapEx build, a recent acquisition, or equity/debt issuance.",
        }
    if code == "GOODWILL_BLOAT":
        return {
            "code": code,
            "severity": "DATA_WARNING",
            "title": "Elevated Goodwill & Intangibles vs. Equity (>1.0x)",
            "raw": raw_text,
            "implication": (
                "Acquisition goodwill and intangibles exceed stockholders' equity, meaning book value relies heavily on historical M&A premiums and carries write-down risk if acquired units disappoint."
            ),
            "verify": "Check tangible ROIC (ex-goodwill) vs. total ROIC (incl. goodwill) and test whether acquired segments are earning above WACC.",
        }
    if code == "YAHOO_FCF_MISMATCH":
        return {
            "code": code,
            "severity": "DATA_WARNING",
            "title": "Yahoo Summary FCF vs. Statement CFO-CapEx Divergence",
            "raw": raw_text,
            "implication": (
                "Yahoo's pre-computed summary `freeCashflow` diverged >20% from cash-flow-statement `CFO - CapEx` (common on non-US/IFRS statements or lease-heavy firms). "
                "The screener automatically used statement `CFO - CapEx`, which is cleaner but still warrants a quick filing check."
            ),
            "verify": "Confirm operating cash flow, maintenance vs. growth CapEx, and capitalized development/lease outflows in the primary annual/interim report.",
        }
    if code == "EDGAR_FCF_DIVERGENCE":
        return {
            "code": code,
            "severity": "DATA_WARNING",
            "title": "Audited SEC 10-K vs. Yahoo FCF Divergence (>25%)",
            "raw": raw_text,
            "implication": "Primary audited SEC XBRL FCF diverged >25% from Yahoo's statement feed—typically due to TTM vs. latest FY timing, restatements, or CapEx taxonomy differences.",
            "verify": "Rely on the audited SEC 10-K/10-Q cash-flow statement directly before finalizing valuation.",
        }
    if code == "FX_ALIGNED":
        return {
            "code": code,
            "severity": "DATA_WARNING",
            "title": "Cross-Currency FX Normalization Applied",
            "raw": raw_text,
            "implication": "Financial statements are reported in a different currency than the stock's trading currency (e.g., CNY/USD financials vs. HKD share price); the engine converted both to USD using live FX rates so valuation multiples are apples-to-apples.",
            "verify": "Account for FX translation exposure when comparing historical multi-year trends.",
        }
    if code == "ANNUAL_FY_BASIS":
        return {
            "code": code,
            "severity": "DATA_WARNING",
            "title": "Annual Fiscal-Year Cash-Flow Basis (No Quarterly Feed)",
            "raw": raw_text,
            "implication": "Yahoo Finance lacks 4 trailing quarterly cash-flow rows for this issuer (standard for HKEX semi-annual reporters), so FCF and forensic ratios reflect the latest audited full fiscal year rather than intra-year TTM.",
            "verify": "Spot-check the latest interim (`1H`) report on the primary exchange (e.g., HKEXnews) to catch intra-year inflection points.",
        }
    if code == "BETA_BASIS_SPREAD":
        return {
            "code": code,
            "severity": "DATA_WARNING",
            "title": "5-Year vs. 1-Year Beta Regime Shift",
            "raw": raw_text,
            "implication": "5-year monthly beta and 1-year daily beta differ by >0.35, signaling that the stock's recent market sensitivity has shifted materially from its long-term average.",
            "verify": "Confirm whether recent volatility reflects a structural business/macro change or temporary idiosyncratic news.",
        }
    if code == "ICR_UNAVAILABLE":
        return {
            "code": code,
            "severity": "DATA_WARNING",
            "title": "Interest Expense Line Unavailable in Feed",
            "raw": raw_text,
            "implication": "The company carries debt on its balance sheet, but Yahoo Finance did not report a standalone Interest Expense line to compute EBIT/Interest coverage.",
            "verify": "Check finance-cost footnotes in the primary filing to verify comfortable interest coverage.",
        }

    return {
        "code": code,
        "severity": severity,
        "title": code,
        "raw": raw_text,
        "implication": raw_text,
        "verify": "Review the corresponding footnote in the latest primary regulatory filing.",
    }
