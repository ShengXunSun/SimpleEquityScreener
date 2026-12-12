"""Layer 1 & Pluggable Data Provider: 100% Free Open Public Data Engine.

Primary sources (all $0 / open public access):
  - yfinance 1.8.0: Global (US + HKEX) 4-5Y annual + quarterly statements, 5Y OHLCV,
    20-30Y dividends, 30d/90d FY1/FY2 estimate revisions/trends, 4Q EPS surprises,
    analyst count, and US short interest.
  - SEC EDGAR (data.sec.gov): 10-16Y audited 10-K XBRL CompanyFacts (US), Form 4
    opportunistic insider clusters, SC 13D activist alerts, Form 10 spin-offs,
    Form 8-K Item 4.01 auditor changes, Form NT late filings, and 10-K Item 1A
    "Lazy Prices" textual similarity diffs.
  - FDIC BankFind API (banks.data.fdic.gov/api): Official US bank Call Report
    CET1 (IDT1CER), NIM (NIMY), Efficiency Ratio (EEFFR), and NPL % (NCLNLSR).
  - FRED (fred.stlouisfed.org): GNPDEF (rebased 1968=100 for Ohlson O-Score) and
    DGS10 (10Y Treasury yield for Reverse-DCF WACC).

Architected around an abstract `DataProvider` so retail paid APIs (EODHD, FMP,
Sharadar, Fiscal.ai, ORTEX) can be plugged in later without touching Layers 2-4.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import json
import math
import os
from pathlib import Path
import re
import threading
import time
from typing import Any
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
import numpy as np
import pandas as pd
import requests
import warnings
import yfinance as yf

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)


SEC_USER_AGENT = os.environ.get(
    "SEC_EDGAR_USER_AGENT",
    "SimpleEquityScreener/1.0 (research@simpleequityscreener.org)",
)

# Representative FDIC CERT mappings for major US depository bank holding companies
US_BANK_FDIC_CERTS: dict[str, int] = {
    "JPM": 628,
    "BAC": 3510,
    "WFC": 3511,
    "C": 7213,
    "USB": 6548,
    "PNC": 6384,
    "TFC": 9846,
    "COF": 4297,
    "FITB": 6672,
    "KEY": 17534,
    "MTB": 588,
    "RF": 12368,
    "HBAN": 6560,
    "CFG": 57957,
    "STT": 14,
    "BK": 639,
    "SCHW": 57450,
}

# Compact Loughran-McDonald (2011) high-signal Negative / Litigious / Uncertainty lexicons
_LM_NEGATIVE_LITIGIOUS = frozenset({
    "adverse", "adversely", "allegation", "allegations", "allege", "alleged",
    "bankruptcy", "breach", "catastrophic", "claims", "class-action", "complaint",
    "contingent", "cyberattack", "cybersecurity", "default", "defaults", "defendant",
    "deficiency", "deficit", "delinquency", "deteriorate", "deterioration", "dispute",
    "downturn", "enforcement", "fine", "fines", "fraud", "impair", "impairment",
    "indictment", "infringement", "insolvency", "investigation", "investigations",
    "lawsuit", "lawsuits", "liability", "litigation", "loss", "losses", "material",
    "misstatement", "noncompliance", "penalty", "penalties", "recall", "regulatory",
    "restatement", "sanction", "sanctions", "sec", "settlement", "shortage",
    "subpoena", "suspension", "tariff", "tariffs", "termination", "uncertain",
    "uncertainty", "unfavorable", "violation", "violations", "volatile", "volatility",
    "weakness", "weaknesses", "writedown", "writeoff",
})


def _safe_float(val: Any) -> float | None:
    if val is None:
        return None
    try:
        f = float(val)
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None


def _region_from_ticker(ticker: str) -> str:
    t = ticker.upper().strip()
    if t.endswith(".HK"):
        return "HK"
    if t.endswith(".T"):
        return "JP"
    if t.endswith(".L"):
        return "UK"
    if "." in t and not any(t.endswith(s) for s in (".A", ".B")):
        return t.split(".")[-1]
    return "US"


def _row_series(df: pd.DataFrame | None, candidates: list[str]) -> list[float | None]:
    """Return ordered values [most_recent, t-1, t-2, ...] for the first matching row label."""
    if df is None or df.empty:
        return []
    # Ensure columns sorted descending by date (most recent first)
    cols = sorted(df.columns, reverse=True)
    idx_map = {str(k).strip().lower(): k for k in df.index}
    for name in candidates:
        key = idx_map.get(name.strip().lower())
        if key is not None:
            vals = [_safe_float(df.at[key, c]) for c in cols]
            if any(v is not None for v in vals):
                return vals
    return []


def _ttm_or_latest(
    q_df: pd.DataFrame | None,
    a_df: pd.DataFrame | None,
    candidates: list[str],
    is_flow: bool = True,
) -> tuple[float | None, str]:
    """Sum 4 most recent quarters for flow items (or take latest quarter for balance sheet),
    cleanly falling back to latest annual statement (essential for HKEX semi-annual reporters)."""
    if is_flow:
        q_vals = _row_series(q_df, candidates)
        valid_q = [v for v in q_vals[:4] if v is not None]
        if len(valid_q) == 4:
            return float(sum(valid_q)), "TTM_quarterly"
        a_vals = _row_series(a_df, candidates)
        if a_vals and a_vals[0] is not None:
            return float(a_vals[0]), "FY_annual"
        return None, "missing"
    else:
        q_vals = _row_series(q_df, candidates)
        if q_vals and q_vals[0] is not None:
            return float(q_vals[0]), "MRQ"
        a_vals = _row_series(a_df, candidates)
        if a_vals and a_vals[0] is not None:
            return float(a_vals[0]), "FY_annual"
        return None, "missing"


def _cagr(latest: float | None, earlier: float | None, years: int) -> float | None:
    if latest is None or earlier is None or years <= 0:
        return None
    if latest <= 0 or earlier <= 0:
        return None
    try:
        return (latest / earlier) ** (1.0 / years) - 1.0
    except (ValueError, ZeroDivisionError, OverflowError):
        return None


class _RateLimiter:
    def __init__(self, max_per_sec: float = 8.0) -> None:
        self._min_interval = 1.0 / max_per_sec
        self._lock = threading.Lock()
        self._last = 0.0

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            sleep_s = self._min_interval - (now - self._last)
            if sleep_s > 0:
                time.sleep(sleep_s)
            self._last = time.monotonic()


def normalize_dividend_yield(info: dict[str, Any], price_native: float | None) -> float | None:
    """Return dividend yield reliably as a decimal (e.g., 0.0033 for 0.33%).

    yfinance 1.8+ reports `dividendYield` in percentage points (0.33 = 0.33%, 5.9 = 5.9%),
    whereas `trailingAnnualDividendYield` is a decimal and `dividendRate / price` is exact.
    """
    div_rate = _safe_float(info.get("dividendRate"))
    if div_rate is not None and div_rate >= 0.0 and price_native is not None and price_native > 0.0:
        return div_rate / price_native

    trail_dy = _safe_float(info.get("trailingAnnualDividendYield"))
    if trail_dy is not None and 0.0 <= trail_dy < 0.50:
        return trail_dy

    raw_dy = _safe_float(info.get("dividendYield"))
    if raw_dy is None:
        return None
    if raw_dy <= 0.0:
        return 0.0
    # yfinance 1.8+ percentage points (e.g., 0.33 -> 0.0033, 5.9 -> 0.059)
    return raw_dy / 100.0


class DataProvider(ABC):
    """Abstract provider interface enabling seamless future swap to paid APIs
    (EODHD, FMP, Sharadar, Fiscal.ai, ORTEX) without touching Layers 2-4."""

    @abstractmethod
    def get_macro_context(self) -> dict[str, float]:
        ...

    @abstractmethod
    def fetch_universe(
        self,
        tickers: list[str],
        benchmark: str = "SPY",
        max_workers: int = 8,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        ...

    @abstractmethod
    def enrich_contenders_pass2(
        self,
        records: list[dict[str, Any]],
        max_contenders: int = 25,
    ) -> list[dict[str, Any]]:
        ...


class FreePublicProvider(DataProvider):
    """100% Free Open Public Data Provider (yfinance + SEC EDGAR + FDIC + FRED)."""

    def __init__(
        self,
        cache_dir: Path | str = Path(".cache/equity-screener"),
        snapshot_ttl_hours: float = 12.0,
        edgar_ttl_days: float = 7.0,
        use_cache: bool = True,
    ) -> None:
        self.cache_dir = Path(cache_dir)
        self.snapshot_ttl = timedelta(hours=snapshot_ttl_hours)
        self.edgar_ttl = timedelta(days=edgar_ttl_days)
        self.use_cache = use_cache
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        (self.cache_dir / "snapshots").mkdir(parents=True, exist_ok=True)
        (self.cache_dir / "edgar").mkdir(parents=True, exist_ok=True)
        self._sec_limiter = _RateLimiter(max_per_sec=7.5)
        self._fx_cache: dict[str, float] = {"USD": 1.0}
        self._cik_map: dict[str, str] | None = None

    # ---- Cache helpers ----
    def _read_cache(self, path: Path, ttl: timedelta) -> dict[str, Any] | None:
        if not self.use_cache or not path.exists():
            return None
        try:
            mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
            if datetime.now(timezone.utc) - mtime > ttl:
                return None
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def _write_cache(self, path: Path, payload: dict[str, Any]) -> None:
        if not self.use_cache:
            return
        try:
            path.write_text(json.dumps(payload, default=str), encoding="utf-8")
        except Exception:
            pass

    # ---- Macro (FRED free CSV) ----
    def get_macro_context(self) -> dict[str, float]:
        cache_file = self.cache_dir / "macro_fred.json"
        cached = self._read_cache(cache_file, timedelta(days=3))
        if cached:
            return cached

        # Defaults if FRED unreachable: 10Y UST ~4.25%, GNPDEF rebased 1968=100 (~625)
        macro = {"risk_free_10y": 0.0425, "gnp_deflator_1968_base": 625.0}
        try:
            r = requests.get(
                "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10", timeout=8
            )
            if r.status_code == 200:
                lines = [ln for ln in r.text.strip().splitlines()[1:] if not ln.endswith(".")]
                if lines:
                    val = _safe_float(lines[-1].split(",")[-1])
                    if val is not None and 0.1 < val < 20.0:
                        macro["risk_free_10y"] = val / 100.0
        except Exception:
            pass

        try:
            r = requests.get(
                "https://fred.stlouisfed.org/graph/fredgraph.csv?id=GNPDEF", timeout=8
            )
            if r.status_code == 200:
                rows = [ln.split(",") for ln in r.text.strip().splitlines()[1:] if len(ln.split(",")) == 2]
                base_1968 = [_safe_float(v) for d, v in rows if d.startswith("1968")]
                base_1968 = [v for v in base_1968 if v is not None]
                latest_vals = [_safe_float(v) for _, v in rows[-6:] if _safe_float(v) is not None]
                if base_1968 and latest_vals:
                    base_avg = sum(base_1968) / len(base_1968)
                    macro["gnp_deflator_1968_base"] = (latest_vals[-1] / base_avg) * 100.0
        except Exception:
            pass

        self._write_cache(cache_file, macro)
        return macro

    # ---- FX Conversion ----
    def get_fx_to_usd(self, currency: str | None) -> float:
        if not currency:
            return 1.0
        cur = currency.strip().upper()
        if cur in self._fx_cache:
            return self._fx_cache[cur]
        # Static conservative fallback table if Yahoo FX lookup blips
        fallbacks = {
            "USD": 1.0, "HKD": 0.1282, "CNY": 0.138, "RMB": 0.138,
            "EUR": 1.08, "GBP": 1.27, "GBp": 0.0127, "JPY": 0.0065,
            "TWD": 0.031, "KRW": 0.00072, "CAD": 0.72, "CHF": 1.13,
            "AUD": 0.65, "SGD": 0.74, "SEK": 0.095, "DKK": 0.145,
        }
        if cur == "RMB":
            cur = "CNY"
        rate = fallbacks.get(cur, 1.0)
        try:
            pair = f"{cur}USD=X"
            hist = yf.Ticker(pair).history(period="5d")
            if hist is not None and not hist.empty:
                val = _safe_float(hist["Close"].dropna().iloc[-1])
                if val is not None and val > 0:
                    rate = val
        except Exception:
            pass
        self._fx_cache[cur] = rate
        return rate

    # ---- Benchmark Series ----
    def _fetch_benchmark_history(self, benchmark: str) -> pd.Series:
        cache_file = self.cache_dir / f"bench_{benchmark.replace('^', '')}.json"
        cached = self._read_cache(cache_file, self.snapshot_ttl)
        if cached and "prices" in cached:
            s = pd.Series(cached["prices"], dtype=float)
            s.index = pd.to_datetime(s.index)
            return s.sort_index()
        hist = yf.Ticker(benchmark).history(period="5y", auto_adjust=True)
        if hist is None or hist.empty:
            return pd.Series(dtype=float)
        close = hist["Close"].dropna()
        close.index = pd.to_datetime(close.index).tz_localize(None)
        self._write_cache(
            cache_file,
            {"prices": {d.strftime("%Y-%m-%d"): float(v) for d, v in close.items()}},
        )
        return close

    # ---- Price & Technical / Momentum Analytics ----
    def _compute_price_analytics(
        self,
        hist: pd.DataFrame | None,
        bench_close: pd.Series,
        trade_fx_to_usd: float,
    ) -> dict[str, Any]:
        out: dict[str, Any] = {}
        if hist is None or hist.empty or "Close" not in hist.columns:
            return out
        df = hist.copy()
        df.index = pd.to_datetime(df.index).tz_localize(None)
        close = df["Close"].dropna()
        vol = df["Volume"].reindex(close.index).fillna(0.0) if "Volume" in df.columns else pd.Series(0.0, index=close.index)
        if len(close) < 60:
            return out

        cur_px = float(close.iloc[-1])
        out["price_native"] = cur_px
        out["price_usd"] = cur_px * trade_fx_to_usd
        out["trading_days_5y"] = int(len(close))

        # 60-day median Average Daily Dollar Volume (USD)
        dollar_vol = close * vol * trade_fx_to_usd
        out["adv_60d_median_usd"] = float(dollar_vol.tail(60).median())
        out["adv_60d_mean_usd"] = float(dollar_vol.tail(60).mean())

        # Daily log & simple returns
        rets = close.pct_change().dropna()
        log_rets = np.log(close / close.shift(1)).dropna()

        # 252d and 3M realized annualized volatility
        if len(rets) >= 120:
            out["vol_252d"] = float(rets.tail(252).std(ddof=1) * math.sqrt(252))
        if len(rets) >= 40:
            out["sigma_3m"] = float(rets.tail(63).std(ddof=1) * math.sqrt(252))

        # 5Y Max Drawdown
        running_max = close.cummax()
        dd = (close / running_max) - 1.0
        out["max_drawdown_5y"] = float(dd.min())

        # 52-week High / Low proximity & Minervini Stage 2 (rules 1-7; rule 8 RS added cross-sectionally)
        c_252 = close.tail(252)
        hi_52w = float(c_252.max())
        lo_52w = float(c_252.min())
        out["high_52w_proximity"] = cur_px / hi_52w if hi_52w > 0 else None
        out["low_52w_ratio"] = cur_px / lo_52w if lo_52w > 0 else None

        sma50 = float(close.tail(50).mean()) if len(close) >= 50 else None
        sma150 = float(close.tail(150).mean()) if len(close) >= 150 else None
        sma200 = float(close.tail(200).mean()) if len(close) >= 200 else None
        sma200_1m_ago = float(close.iloc[-221:-21].mean()) if len(close) >= 225 else None

        stage2_rules = 0
        if sma50 and sma150 and sma200:
            if cur_px > sma150 and cur_px > sma200:
                stage2_rules += 1
            if sma150 > sma200:
                stage2_rules += 1
            if sma200_1m_ago is not None and sma200 > sma200_1m_ago:
                stage2_rules += 1
            if sma50 > sma150 and sma50 > sma200:
                stage2_rules += 1
            if cur_px > sma50:
                stage2_rules += 1
            if lo_52w > 0 and cur_px >= 1.30 * lo_52w:
                stage2_rules += 1
            if hi_52w > 0 and cur_px >= 0.75 * hi_52w:
                stage2_rules += 1
            out["above_sma200"] = bool(cur_px > sma200)
        else:
            out["above_sma200"] = None
        out["minervini_stage2_price_rules"] = stage2_rules  # out of 7 (rule 8 = RS >= 70)

        # Classic 12-1, 6-1, 1Y total returns & O'Neil weighted RS raw score (40/20/20/20)
        if len(close) >= 252:
            p_t1m = float(close.iloc[-22])
            p_t12m = float(close.iloc[-252])
            p_t6m = float(close.iloc[-126])
            out["mom_12_1"] = (p_t1m / p_t12m) - 1.0 if p_t12m > 0 else None
            out["mom_6_1"] = (p_t1m / p_t6m) - 1.0 if p_t6m > 0 else None
            out["ret_12m"] = (cur_px / p_t12m) - 1.0 if p_t12m > 0 else None

            # Weighted RS (IBD style: 40% latest Q + 20% each prior 3Q)
            q1 = (cur_px / float(close.iloc[-63])) - 1.0
            q2 = (float(close.iloc[-63]) / float(close.iloc[-126])) - 1.0
            q3 = (float(close.iloc[-126]) / float(close.iloc[-189])) - 1.0
            q4 = (float(close.iloc[-189]) / p_t12m) - 1.0
            out["weighted_rs_raw"] = 0.40 * q1 + 0.20 * q2 + 0.20 * q3 + 0.20 * q4

            # Frog-in-the-Pan Information Discreteness (Da, Gurun & Warachka 2014) over 12-1 window
            r_12_1 = rets.iloc[-252:-21]
            if len(r_12_1) >= 120 and out["mom_12_1"] is not None:
                pct_neg = float((r_12_1 < 0).mean())
                pct_pos = float((r_12_1 > 0).mean())
                sgn = 1.0 if out["mom_12_1"] >= 0 else -1.0
                out["fip_id"] = sgn * (pct_neg - pct_pos)

        # Benchmark-aligned Betas, Vasicek BAB Beta, Residual Momentum, and CHS EXRETAVG
        if bench_close is not None and not bench_close.empty:
            aligned = pd.DataFrame({"s": close, "m": bench_close}).dropna()
            if len(aligned) >= 120:
                dr = aligned.pct_change().dropna()
                # 1Y daily beta
                dr_1y = dr.tail(252)
                var_m = float(dr_1y["m"].var(ddof=1))
                if var_m > 1e-12:
                    out["beta_1y_daily"] = float(dr_1y["s"].cov(dr_1y["m"]) / var_m)

                # Monthly series (for 5Y monthly beta, Residual Momentum, and CHS EXRETAVG)
                m_px = aligned.resample("ME").last().dropna()
                m_ret = m_px.pct_change().dropna()
                if len(m_ret) >= 24:
                    vm_m = float(m_ret["m"].var(ddof=1))
                    if vm_m > 1e-12:
                        out["beta_5y_monthly"] = float(m_ret["s"].cov(m_ret["m"]) / vm_m)

                # Frazzini & Pedersen (2014) BAB Beta: 1Y daily vol + 5Y 3-day log corr + Vasicek shrinkage
                lr = np.log(aligned / aligned.shift(1)).dropna()
                if len(lr) >= 252:
                    sig_s = float(lr["s"].tail(252).std(ddof=1))
                    sig_m = float(lr["m"].tail(252).std(ddof=1))
                    lr3 = lr.rolling(3).sum().dropna()
                    rho = float(lr3["s"].corr(lr3["m"])) if len(lr3) >= 60 else None
                    if rho is not None and math.isfinite(rho) and sig_m > 1e-12:
                        beta_ts = rho * (sig_s / sig_m)
                        out["vasicek_bab_beta"] = 0.6 * beta_ts + 0.4 * 1.0

                # Blitz, Huij & Martens (2011) Residual Momentum (rolling 36M market-model residuals, 12-1 sum / std)
                if len(m_ret) >= 24:
                    win = m_ret.tail(36)
                    X = np.column_stack([np.ones(len(win)), win["m"].to_numpy()])
                    y = win["s"].to_numpy()
                    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
                    resid = y - X @ coef
                    if len(resid) >= 13:
                        r_12_1 = resid[-12:-1]
                        r_std = float(np.std(r_12_1, ddof=1))
                        if r_std > 1e-12:
                            out["residual_mom_12_1"] = float(np.sum(r_12_1) / r_std)

                # Campbell, Hilscher & Szilagyi (2008) EXRETAVG (12M geometrically decayed monthly log excess return)
                if len(m_ret) >= 12:
                    m_log_ex = np.log((1.0 + m_ret["s"].tail(12)) / (1.0 + m_ret["m"].tail(12))).to_numpy()
                    phi = 2.0 ** (-1.0 / 3.0)
                    weights = np.array([phi ** k for k in range(11, -1, -1)])
                    weights = weights / weights.sum()
                    out["chs_exretavg"] = float(np.dot(weights, m_log_ex))

        return out

    # ---- Dividend Streak Calculation (20-30Y history free in yfinance) ----
    def _compute_dividend_streak(self, divs: pd.Series | None) -> dict[str, Any]:
        out: dict[str, Any] = {"div_growth_streak_years": 0, "div_cagr_5y": None}
        if divs is None or divs.empty:
            return out
        s = divs.copy()
        s.index = pd.to_datetime(s.index).tz_localize(None)
        annual = s.groupby(s.index.year).sum()
        # Drop current partial calendar year when counting completed annual streaks
        cur_year = datetime.now(timezone.utc).year
        completed = annual[annual.index < cur_year].sort_index()
        if len(completed) < 2:
            return out
        vals = completed.to_numpy()
        years = completed.index.to_numpy()
        streak = 0
        for i in range(len(vals) - 1, 0, -1):
            if years[i] - years[i - 1] == 1 and vals[i] >= vals[i - 1] * 0.995 and vals[i] > 0:
                streak += 1
            else:
                break
        out["div_growth_streak_years"] = streak
        if len(completed) >= 6:
            out["div_cagr_5y"] = _cagr(float(vals[-1]), float(vals[-6]), 5)
        return out

    # ---- Estimates & Revisions (yfinance 1.8.0) ----
    def _extract_estimates(self, tk: yf.Ticker) -> dict[str, Any]:
        out: dict[str, Any] = {}
        try:
            ee = tk.earnings_estimate
            if ee is not None and not ee.empty:
                if "0y" in ee.index:
                    out["analyst_count"] = _safe_float(ee.at["0y", "numberOfAnalysts"])
                    out["fwd_eps_fy1"] = _safe_float(ee.at["0y", "avg"])
                    out["fwd_eps_growth_fy1"] = _safe_float(ee.at["0y", "growth"])
                if "+1y" in ee.index:
                    out["fwd_eps_fy2"] = _safe_float(ee.at["+1y", "avg"])
                    out["fwd_eps_growth_fy2"] = _safe_float(ee.at["+1y", "growth"])
        except Exception:
            pass

        try:
            re_df = tk.revenue_estimate
            if re_df is not None and not re_df.empty:
                if "0y" in re_df.index:
                    out["fwd_rev_growth_fy1"] = _safe_float(re_df.at["0y", "growth"])
                    if out.get("analyst_count") is None:
                        out["analyst_count"] = _safe_float(re_df.at["0y", "numberOfAnalysts"])
                if "+1y" in re_df.index:
                    out["fwd_rev_growth_fy2"] = _safe_float(re_df.at["+1y", "growth"])
        except Exception:
            pass

        try:
            er = tk.eps_revisions
            if er is not None and not er.empty:
                n_an = out.get("analyst_count")
                for period, tag in (("0y", "fy1"), ("+1y", "fy2")):
                    if period in er.index:
                        up30 = _safe_float(er.at[period, "upLast30days"]) or 0.0
                        # Handle casing difference observed in yfinance 1.8.0 ('downLast30days' / 'downLast7Days')
                        dn30_col = next((c for c in er.columns if c.lower() == "downlast30days"), None)
                        dn30 = _safe_float(er.at[period, dn30_col]) if dn30_col else 0.0
                        dn30 = dn30 or 0.0
                        denom = n_an if (n_an and n_an >= 3) else max(up30 + dn30, 1.0)
                        if (n_an and n_an >= 3) or (up30 + dn30 > 0):
                            out[f"eps_rev_breadth_30d_{tag}"] = (up30 - dn30) / denom
        except Exception:
            pass

        try:
            et = tk.eps_trend
            if et is not None and not et.empty:
                for period, tag in (("0y", "fy1"), ("+1y", "fy2")):
                    if period in et.index:
                        cur = _safe_float(et.at[period, "current"])
                        d30 = _safe_float(et.at[period, "30daysAgo"])
                        d90 = _safe_float(et.at[period, "90daysAgo"])
                        if cur is not None and d30 is not None and abs(d30) > 1e-6:
                            out[f"eps_rev_mag_30d_{tag}"] = (cur - d30) / abs(d30)
                        if cur is not None and d90 is not None and abs(d90) > 1e-6:
                            out[f"eps_rev_mag_90d_{tag}"] = (cur - d90) / abs(d90)
        except Exception:
            pass

        try:
            eh = tk.earnings_history
            if eh is not None and not eh.empty and "surprisePercent" in eh.columns:
                surps = [_safe_float(v) for v in eh["surprisePercent"].dropna().tolist()]
                if surps:
                    out["eps_surprise_last_q"] = surps[-1]
                    out["eps_surprise_avg_4q"] = float(np.mean(surps[-4:]))
                    out["eps_beat_count_4q"] = int(sum(1 for x in surps[-4:] if x > 0))
        except Exception:
            pass

        return out

    # ---- Single-Ticker Pass-1 Snapshot ----
    def fetch_single_ticker(self, ticker: str, bench_close: pd.Series) -> dict[str, Any]:
        safe_name = ticker.replace("/", "_").replace("^", "")
        cache_file = self.cache_dir / "snapshots" / f"{safe_name}.json"
        cached = self._read_cache(cache_file, self.snapshot_ttl)
        if cached:
            return cached

        tk = yf.Ticker(ticker)
        info = tk.info or {}
        if not info or (info.get("regularMarketPrice") is None and info.get("currentPrice") is None and info.get("previousClose") is None):
            raise RuntimeError(f"No valid quote/info returned for {ticker}")

        trade_cur = (info.get("currency") or "USD").upper()
        fin_cur = (info.get("financialCurrency") or trade_cur).upper()
        trade_fx = self.get_fx_to_usd(trade_cur)
        fin_fx = self.get_fx_to_usd(fin_cur)

        inc_a = tk.income_stmt
        inc_q = tk.quarterly_income_stmt
        bs_a = tk.balance_sheet
        bs_q = tk.quarterly_balance_sheet
        cf_a = tk.cashflow
        cf_q = tk.quarterly_cashflow
        hist = tk.history(period="5y", auto_adjust=True)
        divs = tk.dividends

        rec: dict[str, Any] = {
            "ticker": ticker.upper(),
            "name": info.get("shortName") or info.get("longName") or ticker.upper(),
            "region": _region_from_ticker(ticker),
            "sector_raw": info.get("sector"),
            "industry_raw": info.get("industry"),
            "trade_currency": trade_cur,
            "financial_currency": fin_cur,
            "currency_mismatch": bool(trade_cur != fin_cur),
            "trade_fx_to_usd": trade_fx,
            "fin_fx_to_usd": fin_fx,
            "data_source": "yfinance",
        }

        # Price analytics
        rec.update(self._compute_price_analytics(hist, bench_close, trade_fx))
        rec.update(self._compute_dividend_streak(divs))
        rec.update(self._extract_estimates(tk))

        # Market Cap & Enterprise Value normalized strictly to USD
        mcap_native = _safe_float(info.get("marketCap"))
        rec["market_cap_usd"] = mcap_native * trade_fx if mcap_native is not None else None
        rec["yahoo_beta"] = _safe_float(info.get("beta"))
        rec["beta"] = rec.get("beta_5y_monthly") if rec.get("beta_5y_monthly") is not None else rec.get("yahoo_beta")

        # Forward / Market-derived multiples & short interest from info
        rec["forward_pe"] = _safe_float(info.get("forwardPE"))
        rec["trailing_pe"] = _safe_float(info.get("trailingPE"))
        price_for_dy = (
            rec.get("price_native")
            or _safe_float(info.get("currentPrice"))
            or _safe_float(info.get("regularMarketPrice"))
            or _safe_float(info.get("previousClose"))
        )
        rec["dividend_yield"] = normalize_dividend_yield(info, price_for_dy)
        rec["short_pct_float"] = _safe_float(info.get("shortPercentOfFloat"))
        rec["short_days_to_cover"] = _safe_float(info.get("shortRatio"))
        rec["insider_ownership_pct"] = _safe_float(info.get("heldPercentInsiders"))
        rec["inst_ownership_pct"] = _safe_float(info.get("heldPercentInstitutions"))
        rec["consensus_target_native"] = _safe_float(info.get("targetMeanPrice"))

        # Helper to extract & scale statement items to USD
        def _flow(q_df, a_df, keys):
            val, basis = _ttm_or_latest(q_df, a_df, keys, is_flow=True)
            return (val * fin_fx if val is not None else None), basis

        def _stock(q_df, a_df, keys):
            val, basis = _ttm_or_latest(q_df, a_df, keys, is_flow=False)
            return (val * fin_fx if val is not None else None), basis

        def _annual_series_usd(a_df, keys):
            return [v * fin_fx if v is not None else None for v in _row_series(a_df, keys)]

        # Core current flow & balance sheet items (USD)
        rev, rev_basis = _flow(inc_q, inc_a, ["Total Revenue", "Operating Revenue"])
        gp, _ = _flow(inc_q, inc_a, ["Gross Profit"])
        ebit, _ = _flow(inc_q, inc_a, ["Operating Income", "Total Operating Income As Reported", "EBIT"])
        ebitda, _ = _flow(inc_q, inc_a, ["EBITDA", "Normalized EBITDA"])
        ni, _ = _flow(inc_q, inc_a, ["Net Income", "Net Income From Continuing Operation Net Minority Interest", "Net Income Common Stockholders"])
        int_exp, _ = _flow(inc_q, inc_a, ["Interest Expense", "Interest Expense Non Operating"])
        tax_prov, _ = _flow(inc_q, inc_a, ["Tax Provision"])
        pretax_inc, _ = _flow(inc_q, inc_a, ["Pretax Income"])
        rd, _ = _flow(inc_q, inc_a, ["Research And Development"])
        sga, _ = _flow(inc_q, inc_a, ["Selling General And Administration"])
        sm, _ = _flow(inc_q, inc_a, ["Selling And Marketing Expense"])
        opex, _ = _flow(inc_q, inc_a, ["Operating Expense", "Other Non Interest Expense"])
        da, _ = _flow(cf_q, cf_a, ["Depreciation And Amortization", "Depreciation Amortization Depletion"])
        if da is None:
            da, _ = _flow(inc_q, inc_a, ["Reconciled Depreciation"])

        cfo, cf_basis = _flow(cf_q, cf_a, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"])
        capex_raw, _ = _flow(cf_q, cf_a, ["Capital Expenditure", "Purchase Of PPE"])
        capex = abs(capex_raw) if capex_raw is not None else None
        sbc, _ = _flow(cf_q, cf_a, ["Stock Based Compensation"])
        div_paid_raw, _ = _flow(cf_q, cf_a, ["Cash Dividends Paid", "Common Stock Dividend Paid"])
        buyback_raw, _ = _flow(cf_q, cf_a, ["Repurchase Of Capital Stock", "Common Stock Payments"])
        issuance_raw, _ = _flow(cf_q, cf_a, ["Issuance Of Capital Stock", "Common Stock Issuance"])

        # Statement-derived FCF (fixes Yahoo summary freeCashflow distortion!)
        stmt_fcf = (cfo - capex) if (cfo is not None and capex is not None) else None
        if stmt_fcf is None and cfo is not None:
            # Banks/software occasionally omit CapEx row when ~0
            stmt_fcf = cfo
        true_fcf_ex_sbc = (stmt_fcf - abs(sbc)) if (stmt_fcf is not None and sbc is not None) else stmt_fcf

        yahoo_fcf_raw = _safe_float(info.get("freeCashflow"))
        yahoo_fcf_usd = yahoo_fcf_raw * fin_fx if yahoo_fcf_raw is not None else None
        fcf_mismatch = False
        if stmt_fcf is not None and yahoo_fcf_usd is not None and abs(stmt_fcf) > 1e6:
            if abs(stmt_fcf - yahoo_fcf_usd) / abs(stmt_fcf) > 0.20:
                fcf_mismatch = True

        # Balance Sheet (latest MRQ or FY)
        ta, bs_basis = _stock(bs_q, bs_a, ["Total Assets"])
        ca, _ = _stock(bs_q, bs_a, ["Current Assets"])
        cl, _ = _stock(bs_q, bs_a, ["Current Liabilities"])
        cash, _ = _stock(bs_q, bs_a, ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"])
        ar, _ = _stock(bs_q, bs_a, ["Accounts Receivable", "Receivables"])
        inv, _ = _stock(bs_q, bs_a, ["Inventory"])
        oca, _ = _stock(bs_q, bs_a, ["Other Current Assets"])
        net_ppe, _ = _stock(bs_q, bs_a, ["Net PPE"])
        gross_ppe, _ = _stock(bs_q, bs_a, ["Gross PPE"])
        accum_depr, _ = _stock(bs_q, bs_a, ["Accumulated Depreciation"])
        gw, _ = _stock(bs_q, bs_a, ["Goodwill"])
        intang, _ = _stock(bs_q, bs_a, ["Other Intangible Assets"])
        gw_intang, _ = _stock(bs_q, bs_a, ["Goodwill And Other Intangible Assets"])
        if gw_intang is None and (gw is not None or intang is not None):
            gw_intang = (gw or 0.0) + (intang or 0.0)
        debt, _ = _stock(bs_q, bs_a, ["Total Debt"])
        lt_debt, _ = _stock(bs_q, bs_a, ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"])
        curr_debt, _ = _stock(bs_q, bs_a, ["Current Debt", "Current Debt And Capital Lease Obligation"])
        tl, _ = _stock(bs_q, bs_a, ["Total Liabilities Net Minority Interest", "Total Liabilities"])
        equity, _ = _stock(bs_q, bs_a, ["Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"])
        tbv, _ = _stock(bs_q, bs_a, ["Tangible Book Value"])
        if tbv is None and equity is not None:
            tbv = equity - (gw_intang or 0.0)
        ret_earn, _ = _stock(bs_q, bs_a, ["Retained Earnings"])
        wc, _ = _stock(bs_q, bs_a, ["Working Capital"])
        if wc is None and ca is not None and cl is not None:
            wc = ca - cl
        pref_stock, _ = _stock(bs_q, bs_a, ["Preferred Stock", "Preferred Stock Equity"])
        min_int, _ = _stock(bs_q, bs_a, ["Minority Interest"])

        # Recompute currency-consistent Enterprise Value in USD!
        mcap_usd = rec["market_cap_usd"]
        ev_usd = None
        if mcap_usd is not None:
            ev_usd = mcap_usd + (debt or 0.0) + (pref_stock or 0.0) + (min_int or 0.0) - (cash or 0.0)
        if ev_usd is None or ev_usd <= 0:
            raw_ev = _safe_float(info.get("enterpriseValue"))
            if raw_ev is not None and raw_ev > 0:
                ev_usd = raw_ev * trade_fx

        rec.update({
            "statement_basis": cf_basis if cf_basis != "missing" else rev_basis,
            "bs_basis": bs_basis,
            "enterprise_value_usd": ev_usd,
            "revenue_usd": rev,
            "gross_profit_usd": gp,
            "ebit_usd": ebit,
            "ebitda_usd": ebitda if ebitda is not None else ((ebit + abs(da)) if (ebit is not None and da is not None) else None),
            "net_income_usd": ni,
            "interest_expense_usd": abs(int_exp) if int_exp is not None else None,
            "rd_expense_usd": abs(rd) if rd is not None else None,
            "sga_expense_usd": abs(sga) if sga is not None else None,
            "sm_expense_usd": abs(sm) if sm is not None else None,
            "opex_usd": abs(opex) if opex is not None else None,
            "da_usd": abs(da) if da is not None else None,
            "cfo_usd": cfo,
            "capex_usd": capex,
            "statement_fcf_usd": stmt_fcf,
            "yahoo_fcf_usd": yahoo_fcf_usd,
            "fcf_feed_mismatch_warning": fcf_mismatch,
            "sbc_usd": abs(sbc) if sbc is not None else None,
            "true_fcf_ex_sbc_usd": true_fcf_ex_sbc,
            "dividends_paid_usd": abs(div_paid_raw) if div_paid_raw is not None else 0.0,
            "buybacks_usd": abs(buyback_raw) if buyback_raw is not None else 0.0,
            "equity_issuance_usd": abs(issuance_raw) if issuance_raw is not None else 0.0,
            "total_assets_usd": ta,
            "current_assets_usd": ca,
            "current_liabilities_usd": cl,
            "cash_and_sti_usd": cash,
            "accounts_receivable_usd": ar,
            "inventory_usd": inv,
            "other_current_assets_usd": oca,
            "net_ppe_usd": net_ppe,
            "gross_ppe_usd": gross_ppe,
            "accum_depr_usd": abs(accum_depr) if accum_depr is not None else None,
            "goodwill_usd": gw,
            "goodwill_intangibles_usd": gw_intang,
            "total_debt_usd": debt,
            "long_term_debt_usd": lt_debt,
            "current_debt_usd": curr_debt,
            "total_liabilities_usd": tl,
            "stockholders_equity_usd": equity,
            "tangible_book_value_usd": tbv,
            "retained_earnings_usd": ret_earn,
            "working_capital_usd": wc,
        })

        # ---- Multi-Year Annual Series (4-5 years from yfinance) ----
        rev_s = _annual_series_usd(inc_a, ["Total Revenue", "Operating Revenue"])
        gp_s = _annual_series_usd(inc_a, ["Gross Profit"])
        ebit_s = _annual_series_usd(inc_a, ["Operating Income", "Total Operating Income As Reported", "EBIT"])
        ebitda_s = _annual_series_usd(inc_a, ["EBITDA", "Normalized EBITDA"])
        ni_s = _annual_series_usd(inc_a, ["Net Income", "Net Income From Continuing Operation Net Minority Interest"])
        sga_s = _annual_series_usd(inc_a, ["Selling General And Administration"])
        sm_s = _annual_series_usd(inc_a, ["Selling And Marketing Expense"])
        rd_s = _annual_series_usd(inc_a, ["Research And Development"])
        da_s = _annual_series_usd(cf_a, ["Depreciation And Amortization", "Depreciation Amortization Depletion"])
        if not da_s:
            da_s = _annual_series_usd(inc_a, ["Reconciled Depreciation"])
        cfo_s = _annual_series_usd(cf_a, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"])
        capex_s = [abs(v) if v is not None else None for v in _annual_series_usd(cf_a, ["Capital Expenditure", "Purchase Of PPE"])]
        shares_s = _row_series(inc_a, ["Diluted Average Shares", "Basic Average Shares"])
        if not shares_s:
            shares_s = _row_series(bs_a, ["Ordinary Shares Number", "Share Issued"])

        ta_s = _annual_series_usd(bs_a, ["Total Assets"])
        ca_s = _annual_series_usd(bs_a, ["Current Assets"])
        cl_s = _annual_series_usd(bs_a, ["Current Liabilities"])
        cash_s = _annual_series_usd(bs_a, ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"])
        ar_s = _annual_series_usd(bs_a, ["Accounts Receivable", "Receivables"])
        inv_s = _annual_series_usd(bs_a, ["Inventory"])
        oca_s = _annual_series_usd(bs_a, ["Other Current Assets"])
        net_ppe_s = _annual_series_usd(bs_a, ["Net PPE"])
        gross_ppe_s = _annual_series_usd(bs_a, ["Gross PPE"])
        debt_s = _annual_series_usd(bs_a, ["Total Debt"])
        lt_debt_s = _annual_series_usd(bs_a, ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"])
        curr_debt_s = _annual_series_usd(bs_a, ["Current Debt", "Current Debt And Capital Lease Obligation"])
        tl_s = _annual_series_usd(bs_a, ["Total Liabilities Net Minority Interest", "Total Liabilities"])
        eq_s = _annual_series_usd(bs_a, ["Stockholders Equity", "Common Stock Equity"])
        gw_s = _annual_series_usd(bs_a, ["Goodwill And Other Intangible Assets", "Goodwill"])
        iss_eq_s = _annual_series_usd(cf_a, ["Issuance Of Capital Stock", "Common Stock Issuance"])
        iss_debt_s = _annual_series_usd(cf_a, ["Issuance Of Debt", "Long Term Debt Issuance"])

        # Effective cash tax rate (bounded 10% - 35% for NOPAT stability)
        eff_tax = 0.21
        if tax_prov is not None and pretax_inc is not None and pretax_inc > 0:
            raw_tax = tax_prov / pretax_inc
            if 0.0 <= raw_tax <= 0.45:
                eff_tax = raw_tax
        rec["effective_tax_rate"] = eff_tax

        # Ratios & Margins
        rec["gross_margin"] = (gp / rev) if (gp is not None and rev and rev > 0) else None
        rec["operating_margin"] = (ebit / rev) if (ebit is not None and rev and rev > 0) else None
        rec["roe"] = (ni / equity) if (ni is not None and equity and equity > 0) else _safe_float(info.get("returnOnEquity"))
        rec["roa"] = (ni / ta) if (ni is not None and ta and ta > 0) else None
        rec["gp_to_assets"] = (gp / ta) if (gp is not None and ta and ta > 0) else None  # Novy-Marx (2013)
        rec["sbc_to_revenue"] = (abs(sbc) / rev) if (sbc is not None and rev and rev > 0) else None
        rec["capex_to_sales"] = (capex / rev) if (capex is not None and rev and rev > 0) else None
        rec["rd_to_sales"] = (abs(rd) / rev) if (rd is not None and rev and rev > 0) else None

        # Leverage & Coverage
        net_debt = (debt or 0.0) - (cash or 0.0)
        rec["net_debt_usd"] = net_debt
        eff_ebitda = rec["ebitda_usd"]
        rec["net_debt_to_ebitda"] = (net_debt / eff_ebitda) if (eff_ebitda and eff_ebitda > 0) else None
        if rec["interest_expense_usd"] is not None and rec["interest_expense_usd"] > 0 and ebit is not None:
            rec["interest_coverage"] = ebit / rec["interest_expense_usd"]
            rec["interest_coverage_status"] = "computed"
        elif (debt is None or debt <= 0) or (net_debt < 0 and (rec["interest_expense_usd"] is None or rec["interest_expense_usd"] == 0)):
            rec["interest_coverage"] = 99.0
            rec["interest_coverage_status"] = "debt_free_pass"
        else:
            rec["interest_coverage"] = None
            rec["interest_coverage_status"] = "unavailable"

        # Valuation ratios (all USD-consistent!)
        rec["ebit_to_ev"] = (ebit / ev_usd) if (ebit is not None and ev_usd and ev_usd > 0) else None
        rec["ev_to_ebit"] = (ev_usd / ebit) if (ebit and ebit > 0 and ev_usd and ev_usd > 0) else None
        rec["ev_to_ebitda"] = (ev_usd / eff_ebitda) if (eff_ebitda and eff_ebitda > 0 and ev_usd and ev_usd > 0) else None
        rec["cfo_to_ev"] = (cfo / ev_usd) if (cfo is not None and ev_usd and ev_usd > 0) else None
        rec["fcf_to_ev"] = (stmt_fcf / ev_usd) if (stmt_fcf is not None and ev_usd and ev_usd > 0) else None
        rec["true_fcf_yield"] = (true_fcf_ex_sbc / mcap_usd) if (true_fcf_ex_sbc is not None and mcap_usd and mcap_usd > 0) else None
        rec["fcf_yield"] = (stmt_fcf / mcap_usd) if (stmt_fcf is not None and mcap_usd and mcap_usd > 0) else None
        rec["sales_to_ev"] = (rev / ev_usd) if (rev is not None and ev_usd and ev_usd > 0) else None
        rec["p_to_sales"] = (mcap_usd / rev) if (mcap_usd and rev and rev > 0) else None
        rec["p_to_b"] = (mcap_usd / equity) if (mcap_usd and equity and equity > 0) else None
        rec["b_to_p"] = (equity / mcap_usd) if (mcap_usd and mcap_usd > 0 and equity is not None) else None
        rec["fwd_e_to_p"] = (1.0 / rec["forward_pe"]) if (rec["forward_pe"] and rec["forward_pe"] > 0) else None

        # Operating Invested Capital (Mauboussin 2022 Operating Approach) & ROIC / 3Y ROIIC
        def _invested_cap(idx_y: int) -> float | None:
            ta_i = ta_s[idx_y] if idx_y < len(ta_s) else None
            cash_i = cash_s[idx_y] if idx_y < len(cash_s) else 0.0
            cl_i = cl_s[idx_y] if idx_y < len(cl_s) else None
            cd_i = curr_debt_s[idx_y] if idx_y < len(curr_debt_s) else 0.0
            rev_i = rev_s[idx_y] if idx_y < len(rev_s) else 0.0
            if ta_i is None or cl_i is None:
                return None
            nibcl = max(0.0, cl_i - (cd_i or 0.0))
            op_cash = 0.02 * (rev_i or 0.0)
            excess_cash = max(0.0, (cash_i or 0.0) - op_cash)
            ic = ta_i - excess_cash - nibcl
            return ic if ic > 0 else None

        ic_now = _invested_cap(0)
        if ic_now is None and ta is not None and cl is not None:
            nibcl_now = max(0.0, cl - (curr_debt or 0.0))
            ex_c_now = max(0.0, (cash or 0.0) - 0.02 * (rev or 0.0))
            ic_now = ta - ex_c_now - nibcl_now if (ta - ex_c_now - nibcl_now) > 0 else None
        nopat_now = ebit * (1.0 - eff_tax) if ebit is not None else None
        rec["invested_capital_usd"] = ic_now
        rec["nopat_usd"] = nopat_now
        rec["roic"] = (nopat_now / ic_now) if (nopat_now is not None and ic_now and ic_now > 0) else None
        rec["ev_to_ic"] = (ev_usd / ic_now) if (ev_usd and ic_now and ic_now > 0) else None

        # 3Y ROIIC & Reinvestment Rate
        if len(ebit_s) >= 4 and ebit_s[0] is not None and ebit_s[3] is not None:
            ic_0 = _invested_cap(0)
            ic_3 = _invested_cap(3)
            if ic_0 and ic_3 and abs(ic_0 - ic_3) > 0.05 * max(ic_0, ic_3):
                d_nopat = (ebit_s[0] - ebit_s[3]) * (1.0 - eff_tax)
                d_ic = ic_0 - ic_3
                if d_ic > 0:
                    rec["roiic_3y"] = max(-1.0, min(2.0, d_nopat / d_ic))
            if ic_0 and ic_3:
                tot_nopat_3y = sum((ebit_s[k] or 0.0) * (1.0 - eff_tax) for k in range(3))
                if tot_nopat_3y > 0:
                    rec["reinvestment_rate_3y"] = max(-0.5, min(1.5, (ic_0 - ic_3) / tot_nopat_3y))

        # Multi-Year Growth, Margin Stability, Mid-Cycle Averages & Cash Conversion
        if len(rev_s) >= 2 and rev_s[0] and rev_s[1] and rev_s[1] > 0:
            rec["rev_growth_yoy"] = (rev_s[0] / rev_s[1]) - 1.0
            rec["revenue_prev_usd"] = rev_s[1]
        else:
            rec["rev_growth_yoy"] = _safe_float(info.get("revenueGrowth"))
        if len(sm_s) >= 2:
            rec["sm_expense_prev_usd"] = abs(sm_s[1]) if sm_s[1] is not None else None
        if len(rev_s) >= 4:
            rec["rev_cagr_3y"] = _cagr(rev_s[0], rev_s[3], 3)
        elif len(rev_s) >= 3:
            rec["rev_cagr_3y"] = _cagr(rev_s[0], rev_s[2], 2)

        fcf_s = [
            (cfo_s[i] - capex_s[i]) if (i < len(cfo_s) and i < len(capex_s) and cfo_s[i] is not None and capex_s[i] is not None) else None
            for i in range(min(len(cfo_s), len(capex_s)))
        ]
        if len(fcf_s) >= 4:
            rec["fcf_cagr_3y"] = _cagr(fcf_s[0], fcf_s[3], 3)
        elif len(fcf_s) >= 3:
            rec["fcf_cagr_3y"] = _cagr(fcf_s[0], fcf_s[2], 2)

        # 3Y Cumulative Cash Conversion (CFO/NI and FCF/NI)
        cfo_3 = [v for v in cfo_s[:3] if v is not None]
        fcf_3 = [v for v in fcf_s[:3] if v is not None]
        ni_3 = [v for v in ni_s[:3] if v is not None]
        if len(cfo_3) >= 2 and len(ni_3) >= 2 and sum(ni_3) > 0:
            rec["cfo_to_ni_3y"] = sum(cfo_3[: len(ni_3)]) / sum(ni_3)
        if len(fcf_3) >= 2 and len(ni_3) >= 2 and sum(ni_3) > 0:
            rec["fcf_to_ni_3y"] = sum(fcf_3[: len(ni_3)]) / sum(ni_3)

        # Margin Stability & Multi-Year Mid-Cycle Averages
        gm_hist = [
            gp_s[i] / rev_s[i]
            for i in range(min(len(gp_s), len(rev_s)))
            if gp_s[i] is not None and rev_s[i] and rev_s[i] > 0
        ]
        opm_hist = [
            ebit_s[i] / rev_s[i]
            for i in range(min(len(ebit_s), len(rev_s)))
            if ebit_s[i] is not None and rev_s[i] and rev_s[i] > 0
        ]
        if len(gm_hist) >= 3:
            rec["gross_margin_std"] = float(np.std(gm_hist, ddof=1))
        if len(opm_hist) >= 3:
            rec["op_margin_std"] = float(np.std(opm_hist, ddof=1))
            rec["median_op_margin_multi_yr"] = float(np.median(opm_hist))

        ebit_valid = [v for v in ebit_s if v is not None]
        ebitda_valid = [v for v in ebitda_s if v is not None]
        cfo_valid = [v for v in cfo_s if v is not None]
        if ebit_valid:
            rec["avg_ebit_multi_yr_usd"] = float(np.mean(ebit_valid))
        if ebitda_valid:
            rec["avg_ebitda_multi_yr_usd"] = float(np.mean(ebitda_valid))
        if cfo_valid:
            rec["avg_cfo_multi_yr_usd"] = float(np.mean(cfo_valid))

        # 3-Pillar Shareholder Yield (Div + Net Buyback + Net Debt Paydown)
        if mcap_usd and mcap_usd > 0:
            dy = (rec["dividends_paid_usd"] / mcap_usd) if rec["dividends_paid_usd"] else (rec["dividend_yield"] or 0.0)
            net_bb = (rec["buybacks_usd"] - rec["equity_issuance_usd"]) / mcap_usd
            net_debt_paydown = 0.0
            if len(debt_s) >= 2 and debt_s[0] is not None and debt_s[1] is not None:
                net_debt_paydown = -(debt_s[0] - debt_s[1]) / mcap_usd
            rec["net_buyback_yield"] = net_bb
            rec["net_debt_paydown_yield"] = net_debt_paydown
            rec["shareholder_yield_3p"] = dy + net_bb + net_debt_paydown
            if rec["dividends_paid_usd"] > 0 and stmt_fcf is not None and stmt_fcf > 0:
                rec["fcf_dividend_payout"] = rec["dividends_paid_usd"] / stmt_fcf
                rec["fcf_dividend_coverage"] = stmt_fcf / rec["dividends_paid_usd"]

        # Growth / Bloat / Dilution metrics
        if len(ta_s) >= 2 and ta_s[0] and ta_s[1] and ta_s[1] > 0:
            rec["total_asset_growth_1y"] = (ta_s[0] / ta_s[1]) - 1.0
        if len(inv_s) >= 2 and inv_s[0] is not None and inv_s[1] and inv_s[1] > 0:
            rec["inventory_growth_yoy"] = (inv_s[0] / inv_s[1]) - 1.0
        if len(shares_s) >= 2 and shares_s[0] and shares_s[1] and shares_s[1] > 0:
            rec["diluted_share_growth_1y"] = (shares_s[0] / shares_s[1]) - 1.0
        if gw_intang is not None and equity and equity > 0:
            rec["goodwill_to_equity"] = gw_intang / equity

        # BVPS 3Y CAGR (for Insurance)
        if len(eq_s) >= 4 and len(shares_s) >= 4 and all(x and x > 0 for x in (eq_s[0], eq_s[3], shares_s[0], shares_s[3])):
            rec["bvps_cagr_3y"] = _cagr(eq_s[0] / shares_s[0], eq_s[3] / shares_s[3], 3)

        # Store raw multi-year arrays needed by Forensic Engine, Piotroski F, and Mohanram G
        rec["_series"] = {
            "rev": rev_s,
            "gp": gp_s,
            "ebit": ebit_s,
            "ni": ni_s,
            "sga": sga_s,
            "rd": rd_s,
            "da": da_s,
            "cfo": cfo_s,
            "capex": capex_s,
            "ta": ta_s,
            "ca": ca_s,
            "cl": cl_s,
            "cash": cash_s,
            "ar": ar_s,
            "inv": inv_s,
            "oca": oca_s,
            "net_ppe": net_ppe_s,
            "gross_ppe": gross_ppe_s,
            "debt": debt_s,
            "lt_debt": lt_debt_s,
            "curr_debt": curr_debt_s,
            "tl": tl_s,
            "eq": eq_s,
            "shares": shares_s,
            "iss_eq": iss_eq_s,
            "iss_debt": iss_debt_s,
            "q_ni": _annual_series_usd(inc_q, ["Net Income", "Net Income From Continuing Operation Net Minority Interest"])[:4],
        }

        self._write_cache(cache_file, rec)
        return rec

    def fetch_universe(
        self,
        tickers: list[str],
        benchmark: str = "SPY",
        max_workers: int = 8,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        bench_close = self._fetch_benchmark_history(benchmark)
        # Pre-warm common FX pairs sequentially to avoid race conditions
        for cur in ("HKD", "CNY"):
            self.get_fx_to_usd(cur)

        records: list[dict[str, Any]] = []
        errors: list[dict[str, Any]] = []

        def _worker(t: str) -> tuple[str, dict[str, Any] | None, str | None]:
            try:
                return t, self.fetch_single_ticker(t, bench_close), None
            except Exception as exc:
                return t, None, str(exc)

        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futs = [pool.submit(_worker, t) for t in tickers]
            for fut in as_completed(futs):
                t, rec, err = fut.result()
                if rec is not None:
                    records.append(rec)
                else:
                    errors.append({"ticker": t, "error": err})

        # Preserve input ticker ordering for deterministic reporting
        order = {t.upper(): i for i, t in enumerate(tickers)}
        records.sort(key=lambda r: order.get(r["ticker"], 999999))
        return records, errors

    # =========================================================================
    # PASS 2: SEC EDGAR (XBRL, Form 4, 13D, 8-K, Form 10, Lazy Prices) + FDIC
    # =========================================================================
    def _load_sec_cik_map(self) -> dict[str, str]:
        if self._cik_map is not None:
            return self._cik_map
        cache_file = self.cache_dir / "edgar" / "company_tickers.json"
        cached = self._read_cache(cache_file, self.edgar_ttl)
        if cached:
            self._cik_map = cached
            return cached
        mapping: dict[str, str] = {}
        try:
            self._sec_limiter.wait()
            r = requests.get(
                "https://www.sec.gov/files/company_tickers.json",
                headers={"User-Agent": SEC_USER_AGENT},
                timeout=15,
            )
            if r.status_code == 200:
                raw = r.json()
                for entry in raw.values():
                    sym = str(entry.get("ticker", "")).upper().strip()
                    cik = str(entry.get("cik_str", "")).zfill(10)
                    if sym and cik:
                        mapping[sym] = cik
                        # Handle BRK-B <-> BRK.B lookup
                        mapping[sym.replace("-", ".")] = cik
                        mapping[sym.replace(".", "-")] = cik
                self._write_cache(cache_file, mapping)
        except Exception:
            pass
        self._cik_map = mapping
        return mapping

    def _sec_get(self, url: str) -> requests.Response | None:
        self._sec_limiter.wait()
        try:
            r = requests.get(url, headers={"User-Agent": SEC_USER_AGENT}, timeout=15)
            return r if r.status_code == 200 else None
        except Exception:
            return None

    def _extract_xbrl_10k_series(self, gaap: dict[str, Any], tags: list[str]) -> list[tuple[str, float]]:
        """Extract annual 10-K values [(end_date, value), ...] sorted most recent first."""
        for tag in tags:
            units = gaap.get(tag, {}).get("units", {})
            rows = units.get("USD") or units.get("shares") or []
            if not rows:
                continue
            by_end: dict[str, tuple[str, float]] = {}
            for item in rows:
                if item.get("form") not in ("10-K", "10-K/A"):
                    continue
                val = _safe_float(item.get("val"))
                end = item.get("end")
                start = item.get("start")
                filed = item.get("filed") or ""
                if val is None or not end:
                    continue
                # For duration tags, filter strictly to full-year (~330-385 days)
                if start:
                    try:
                        d0 = datetime.strptime(start, "%Y-%m-%d")
                        d1 = datetime.strptime(end, "%Y-%m-%d")
                        if not (320 <= (d1 - d0).days <= 395):
                            continue
                    except ValueError:
                        continue
                prev = by_end.get(end)
                if prev is None or filed >= prev[0]:
                    by_end[end] = (filed, val)
            if by_end:
                return [(end, v[1]) for end, v in sorted(by_end.items(), reverse=True)]
        return []

    def _compute_lazy_prices_diff(self, cik_num: str, ten_k_docs: list[tuple[str, str]]) -> dict[str, Any]:
        """Cohen, Malloy & Nguyen (2020) 10-K Item 1A Risk-Factor text similarity."""
        if len(ten_k_docs) < 2:
            return {}

        def _extract_item1a_tokens(acc: str, doc: str) -> list[str]:
            url = f"https://www.sec.gov/Archives/edgar/data/{int(cik_num)}/{acc.replace('-', '')}/{doc}"
            r = self._sec_get(url)
            if r is None:
                return []
            # Strip inline XBRL hidden headers/styles before parsing so Item 1A prose isn't crowded out
            raw_html = re.sub(r"<ix:header[\s\S]*?</ix:header>", " ", r.text, flags=re.IGNORECASE)
            raw_html = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", raw_html, flags=re.IGNORECASE)
            soup = BeautifulSoup(raw_html[:4_500_000], "lxml")
            text = soup.get_text(" ", strip=True)
            # Locate Item 1A ... Item 1B / Item 2 (skipping short TOC match)
            matches = list(re.finditer(r"item\s+1a[\.\:\-\s]+risk\s+factors", text, re.IGNORECASE))
            segment = ""
            for m in matches:
                start_i = m.start()
                tail = text[start_i : start_i + 150_000]
                end_m = re.search(r"item\s+(1b|2)[\.\:\-\s]+", tail[2000:], re.IGNORECASE)
                chunk = tail[: 2000 + end_m.start()] if end_m else tail[:100_000]
                if len(chunk) > len(segment):
                    segment = chunk
            if len(segment) < 1500:
                return []
            return re.findall(r"[a-z]{3,}", segment.lower())

        tok_cur = _extract_item1a_tokens(*ten_k_docs[0])
        tok_prev = _extract_item1a_tokens(*ten_k_docs[1])
        if len(tok_cur) < 200 or len(tok_prev) < 200:
            return {}

        c1, c2 = Counter(tok_cur), Counter(tok_prev)
        vocab = set(c1) | set(c2)
        dot = sum(c1[w] * c2[w] for w in vocab)
        n1 = math.sqrt(sum(v * v for v in c1.values()))
        n2 = math.sqrt(sum(v * v for v in c2.values()))
        cos_sim = dot / (n1 * n2) if (n1 > 0 and n2 > 0) else None

        s1, s2 = set(c1), set(c2)
        jaccard = len(s1 & s2) / len(s1 | s2) if (s1 | s2) else None

        lm_cur = sum(c1[w] for w in _LM_NEGATIVE_LITIGIOUS) / len(tok_cur)
        lm_prev = sum(c2[w] for w in _LM_NEGATIVE_LITIGIOUS) / len(tok_prev)
        return {
            "lazy_prices_cosine_sim": round(cos_sim, 4) if cos_sim is not None else None,
            "lazy_prices_jaccard_sim": round(jaccard, 4) if jaccard is not None else None,
            "lazy_prices_lm_neg_delta_bps": round((lm_cur - lm_prev) * 10_000, 1),
        }

    def _parse_form4_cluster_buys(
        self, cik_num: str, form4_entries: list[tuple[str, str, str]]
    ) -> dict[str, Any]:
        """Parse recent Form 4 XMLs for open-market Code 'P' cluster buys."""
        buyers: set[str] = set()
        total_buy_usd = 0.0
        cutoff_date = (datetime.now(timezone.utc) - timedelta(days=60)).strftime("%Y-%m-%d")

        for fdate, acc, doc in form4_entries[:15]:
            if fdate < cutoff_date:
                continue
            # Strip XSL stylesheet prefix (e.g., 'xslF345X05/form4.xml' -> 'form4.xml')
            clean_doc = doc.split("/")[-1]
            if not clean_doc.lower().endswith(".xml"):
                continue
            url = f"https://www.sec.gov/Archives/edgar/data/{int(cik_num)}/{acc.replace('-', '')}/{clean_doc}"
            r = self._sec_get(url)
            if r is None:
                continue
            try:
                root = ET.fromstring(r.content)
                owner_name = (root.findtext(".//rptOwnerName") or "").strip().upper()
                is_officer_dir = (
                    (root.findtext(".//isDirector") in ("1", "true", "True"))
                    or (root.findtext(".//isOfficer") in ("1", "true", "True"))
                )
                if not is_officer_dir:
                    continue
                for tx in root.findall(".//nonDerivativeTransaction"):
                    code = (tx.findtext(".//transactionCoding/transactionCode") or "").strip().upper()
                    if code != "P":
                        continue
                    shares = _safe_float(tx.findtext(".//transactionAmounts/transactionShares/value")) or 0.0
                    px = _safe_float(tx.findtext(".//transactionAmounts/transactionPricePerShare/value")) or 0.0
                    if shares > 0 and px > 0:
                        buyers.add(owner_name or acc)
                        total_buy_usd += shares * px
            except Exception:
                continue

        return {
            "form4_cluster_buyers_60d": len(buyers),
            "form4_cluster_buy_usd_60d": round(total_buy_usd, 2),
        }

    def _fetch_fdic_bank_metrics(self, ticker: str) -> dict[str, Any]:
        cert = US_BANK_FDIC_CERTS.get(ticker.upper())
        if cert is None:
            return {}
        cache_file = self.cache_dir / "edgar" / f"fdic_{cert}.json"
        cached = self._read_cache(cache_file, self.edgar_ttl)
        if cached:
            return cached
        try:
            r = requests.get(
                "https://banks.data.fdic.gov/api/financials",
                params={
                    "filters": f"CERT:{cert}",
                    "fields": "CERT,REPDTE,ASSET,NETINC,NIMY,EEFFR,NCLNLSR,IDT1CER",
                    "sort_by": "REPDTE",
                    "sort_order": "DESC",
                    "limit": 1,
                },
                timeout=10,
            )
            if r.status_code == 200:
                data = r.json().get("data", [])
                if data:
                    d = data[0].get("data", {})
                    out = {
                        "fdic_cert": cert,
                        "fdic_repdte": d.get("REPDTE"),
                        "fdic_cet1_pct": _safe_float(d.get("IDT1CER")),
                        "fdic_nim_pct": _safe_float(d.get("NIMY")),
                        "fdic_efficiency_ratio": _safe_float(d.get("EEFFR")),
                        "fdic_npl_pct": _safe_float(d.get("NCLNLSR")),
                    }
                    self._write_cache(cache_file, out)
                    return out
        except Exception:
            pass
        return {}

    def _enrich_single_edgar(self, rec: dict[str, Any]) -> dict[str, Any]:
        ticker = rec["ticker"]
        if rec.get("region") != "US":
            rec["edgar_applicable"] = False
            return rec

        cache_file = self.cache_dir / "edgar" / f"{ticker.replace('/', '_')}_pass2.json"
        cached = self._read_cache(cache_file, self.edgar_ttl)
        if cached:
            rec.update(cached)
            if rec.get("edgar_avg_ebit_10y_usd"):
                rec["avg_ebit_multi_yr_usd"] = rec["edgar_avg_ebit_10y_usd"]
            if rec.get("edgar_avg_cfo_10y_usd"):
                rec["avg_cfo_multi_yr_usd"] = rec["edgar_avg_cfo_10y_usd"]
            return rec

        cik_map = self._load_sec_cik_map()
        cik = cik_map.get(ticker)
        enrichment: dict[str, Any] = {"edgar_applicable": bool(cik), "sec_cik": cik}

        # FDIC Call Report metrics for US depository banks
        fdic_data = self._fetch_fdic_bank_metrics(ticker)
        if fdic_data:
            enrichment.update(fdic_data)

        if not cik:
            if cik_map:
                # Only cache negative lookup when SEC CIK directory actually loaded
                self._write_cache(cache_file, enrichment)
            else:
                enrichment["edgar_fetch_error"] = "SEC CIK map unavailable (check SEC_EDGAR_USER_AGENT email format)"
            rec.update(enrichment)
            return rec

        # 1. XBRL CompanyFacts (10-16Y audited 10-K verification + 7-10Y mid-cycle averages)
        r_facts = self._sec_get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json")
        if r_facts is not None:
            try:
                gaap = r_facts.json().get("facts", {}).get("us-gaap", {})
                cfo_10k = self._extract_xbrl_10k_series(
                    gaap, ["NetCashProvidedByUsedInOperatingActivities"]
                )
                capex_10k = self._extract_xbrl_10k_series(
                    gaap,
                    [
                        "PaymentsToAcquirePropertyPlantAndEquipment",
                        "PaymentsToAcquireProductiveAssets",
                    ],
                )
                sbc_10k = self._extract_xbrl_10k_series(
                    gaap,
                    [
                        "ShareBasedCompensation",
                        "AllocatedShareBasedCompensationExpense",
                    ],
                )
                ebit_10k = self._extract_xbrl_10k_series(
                    gaap, ["OperatingIncomeLoss"]
                )
                rev_10k = self._extract_xbrl_10k_series(
                    gaap,
                    [
                        "RevenueFromContractWithCustomerExcludingAssessedTax",
                        "Revenues",
                        "SalesRevenueNet",
                    ],
                )

                if cfo_10k:
                    enrichment["edgar_cfo_latest_fy"] = cfo_10k[0][1]
                    enrichment["edgar_10k_years"] = len(cfo_10k)
                    cfo_vals_10y = [v for _, v in cfo_10k[:10]]
                    if len(cfo_vals_10y) >= 5:
                        enrichment["edgar_avg_cfo_10y_usd"] = float(np.mean(cfo_vals_10y))
                if capex_10k:
                    enrichment["edgar_capex_latest_fy"] = abs(capex_10k[0][1])
                if cfo_10k and capex_10k and cfo_10k[0][0][:4] == capex_10k[0][0][:4]:
                    edgar_fcf = cfo_10k[0][1] - abs(capex_10k[0][1])
                    enrichment["edgar_fcf_latest_fy"] = edgar_fcf
                    # Cross-check vs statement_fcf_usd
                    cur_fcf = rec.get("statement_fcf_usd")
                    if cur_fcf is not None and abs(edgar_fcf) > 1e6:
                        if abs(cur_fcf - edgar_fcf) / abs(edgar_fcf) > 0.25:
                            enrichment["edgar_vs_yahoo_fcf_divergence"] = True
                if sbc_10k:
                    enrichment["edgar_sbc_latest_fy"] = abs(sbc_10k[0][1])
                if ebit_10k:
                    enrichment["edgar_ebit_latest_fy"] = ebit_10k[0][1]
                    ebit_vals_10y = [v for _, v in ebit_10k[:10]]
                    if len(ebit_vals_10y) >= 5:
                        enrichment["edgar_avg_ebit_10y_usd"] = float(np.mean(ebit_vals_10y))
                if rev_10k and len(rev_10k) >= 6:
                    enrichment["edgar_rev_cagr_5y"] = _cagr(rev_10k[0][1], rev_10k[5][1], 5)
            except Exception:
                pass

        # 2. Submissions: Form 8-K Item 4.01, SC 13D, Form 10, Form NT, Form 4, 10-K Lazy Prices
        r_sub = self._sec_get(f"https://data.sec.gov/submissions/CIK{cik}.json")
        if r_sub is not None:
            try:
                recent = r_sub.json().get("filings", {}).get("recent", {})
                forms = recent.get("form", [])
                dates = recent.get("filingDate", [])
                accs = recent.get("accessionNumber", [])
                docs = recent.get("primaryDocument", [])
                items_list = recent.get("items", [])

                cutoff_12m = (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%d")
                has_auditor_change_12m = False
                has_activist_13d_12m = False
                has_spinoff_form10_12m = False
                has_late_nt_12m = False
                ten_k_docs: list[tuple[str, str]] = []
                form4_entries: list[tuple[str, str, str]] = []

                for i in range(min(len(forms), len(dates), len(accs), len(docs))):
                    f = str(forms[i]).upper()
                    d = str(dates[i])
                    acc = str(accs[i])
                    doc = str(docs[i])
                    itm = items_list[i] if i < len(items_list) else []
                    itm_str = " ".join(itm) if isinstance(itm, list) else str(itm)

                    if f == "10-K" and len(ten_k_docs) < 2:
                        ten_k_docs.append((acc, doc))
                    elif f == "4" and len(form4_entries) < 20:
                        form4_entries.append((d, acc, doc))

                    if d >= cutoff_12m:
                        if f.startswith("8-K") and "4.01" in itm_str:
                            has_auditor_change_12m = True
                        if f in ("SC 13D", "SC 13D/A", "SCHEDULE 13D", "SCHEDULE 13D/A"):
                            has_activist_13d_12m = True
                        if f in ("10-12B", "10-12G", "FORM 10"):
                            has_spinoff_form10_12m = True
                        if f.startswith("NT 10-K") or f.startswith("NT 10-Q"):
                            has_late_nt_12m = True

                enrichment.update({
                    "edgar_auditor_change_8k_12m": has_auditor_change_12m,
                    "edgar_activist_13d_12m": has_activist_13d_12m,
                    "edgar_spinoff_form10_12m": has_spinoff_form10_12m,
                    "edgar_late_nt_filing_12m": has_late_nt_12m,
                })
                enrichment.update(self._parse_form4_cluster_buys(cik, form4_entries))
                enrichment.update(self._compute_lazy_prices_diff(cik, ten_k_docs))
            except Exception:
                pass

        self._write_cache(cache_file, enrichment)
        rec.update(enrichment)

        # Promote verified EDGAR 10Y mid-cycle averages into cyclical valuation slots when available
        if rec.get("edgar_avg_ebit_10y_usd"):
            rec["avg_ebit_multi_yr_usd"] = rec["edgar_avg_ebit_10y_usd"]
        if rec.get("edgar_avg_cfo_10y_usd"):
            rec["avg_cfo_multi_yr_usd"] = rec["edgar_avg_cfo_10y_usd"]
        return rec

    def enrich_contenders_pass2(
        self,
        records: list[dict[str, Any]],
        max_contenders: int = 25,
    ) -> list[dict[str, Any]]:
        enriched: list[dict[str, Any]] = []
        for idx, rec in enumerate(records):
            if idx < max_contenders:
                enriched.append(self._enrich_single_edgar(rec))
            else:
                enriched.append(rec)
        return enriched
