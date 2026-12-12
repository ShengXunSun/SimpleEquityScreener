"""Standalone CLI Orchestrator for Modular Multi-Playbook Institutional Equity Screener.

Executes the full 4-Layer, Two-Pass workflow on 100% free open public data:
  Pass 1: Layer 1 (yfinance/FRED/FX) -> Layer 4 (51 Archetypes) -> Layer 2 (Forensics) -> Layer 3 (Playbooks + Fusion)
  Pass 2: SEC EDGAR (XBRL, Form 4, 13D, 8-K, Form 10, Lazy Prices) + FDIC BankFind on Top-K contenders
          -> Re-evaluate Layers 2-4 with primary-source reconciled figures -> Final Diversity-Guarded Shortlist.

Outputs 4 artifacts to --output-dir (default: ./screener_output):
  1. screening_results.json
  2. screening_funnel.md
  3. playbook_matrix.md
  4. forensic_report.md
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

import pandas as pd
import yaml

# Allow direct script execution from any working directory
_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from data_fetcher import FreePublicProvider
from ensemble_ranker import (
    PRESETS,
    FusionMode,
    FusionResult,
    run_multi_playbook_fusion,
)
from forensic_engine import ForensicResult, evaluate_forensics, explain_forensic_item
from playbooks import PLAYBOOK_REGISTRY, PlaybookOutput, run_playbooks
from sector_router import ARCHETYPES, classify_archetype, compute_archetype_derived_metrics


# =============================================================================
# Config & CLI Parsing Helpers
# =============================================================================

def load_optional_config(config_path: Path | None) -> dict[str, Any]:
    """Load an optional standalone JSON/YAML screening config file (never reads implicit files)."""
    if config_path is None:
        return {}
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    return dict(raw) if isinstance(raw, dict) else {}


def load_universe(universe_path: Path | None, inline_tickers: str | None) -> list[str]:
    tickers: list[str] = []
    if inline_tickers:
        tickers.extend(t.strip().upper() for t in inline_tickers.split(",") if t.strip())
    if universe_path is not None:
        if not universe_path.exists():
            raise FileNotFoundError(f"Universe file not found: {universe_path}")
        if universe_path.suffix.lower() == ".json":
            data = json.loads(universe_path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                tickers.extend(str(t).strip().upper() for t in data if str(t).strip())
            elif isinstance(data, dict) and "tickers" in data:
                tickers.extend(str(t).strip().upper() for t in data["tickers"] if str(t).strip())
        else:
            for ln in universe_path.read_text(encoding="utf-8").splitlines():
                t = ln.strip().upper()
                if t and not t.startswith("#"):
                    tickers.append(t)
    # Deduplicate preserving order
    seen: set[str] = set()
    uniq: list[str] = []
    for t in tickers:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    if not uniq:
        raise ValueError("No tickers provided. Pass --universe <file> or --tickers AAPL,MSFT,...")
    return uniq


def parse_weighted_playbooks(spec: str) -> dict[str, float]:
    """Parse 'compounder:0.4,deep_value:0.3,garp_growth:0.3' or 'compounder,deep_value'."""
    out: dict[str, float] = {}
    parts = [p.strip() for p in spec.split(",") if p.strip()]
    for p in parts:
        if ":" in p:
            k, v = p.split(":", 1)
            k = k.strip()
            w = float(v.strip())
        else:
            k = p
            w = 1.0
        if k not in PLAYBOOK_REGISTRY:
            raise ValueError(f"Unknown playbook '{k}'. Valid: {sorted(PLAYBOOK_REGISTRY)}")
        out[k] = w
    return out


def parse_region_quotas(spec: str | None) -> dict[str, int]:
    if not spec:
        return {}
    out: dict[str, int] = {}
    for p in spec.split(","):
        p = p.strip()
        if not p or ":" not in p:
            continue
        k, v = p.split(":", 1)
        out[k.strip().upper()] = int(v.strip())
    return out


def parse_csv_list(spec: str | None) -> list[str]:
    if not spec:
        return []
    return [x.strip() for x in spec.split(",") if x.strip()]


# =============================================================================
# Pipeline Evaluation Core (Reusable across Pass 1 and Pass 2)
# =============================================================================

def evaluate_pipeline_pass(
    records: list[dict[str, Any]],
    hard_filters: dict[str, Any],
    macro: dict[str, float],
    filter_playbooks: list[str],
    rank_weights: dict[str, float],
    fusion_mode: FusionMode,
    min_filter_passes: int | None,
    triangulation_fail_count: int,
    enforce_hard_filters: bool,
    keep_forensic_failures_for_short: bool,
    max_per_archetype: int,
    max_per_gics_sector: int | None,
    region_min_quota: dict[str, int],
    top_n: int,
    conviction_bonus: float,
) -> tuple[pd.DataFrame, dict[str, ForensicResult], dict[str, PlaybookOutput], FusionResult]:
    """Run Layer 4 classification -> Layer 2 forensics -> Layer 3 playbooks & fusion."""
    enriched_rows: list[dict[str, Any]] = []
    forensic_map: dict[str, ForensicResult] = {}

    for raw in records:
        rec = dict(raw)
        cfg = classify_archetype(
            ticker=rec["ticker"],
            sector=rec.get("sector_raw"),
            industry=rec.get("industry_raw"),
            operating_income=rec.get("ebit_usd"),
            revenue=rec.get("revenue_usd"),
            rd_expense=rec.get("rd_expense_usd"),
            fcf=rec.get("statement_fcf_usd"),
        )
        rec["archetype_id"] = cfg.archetype_id
        rec["archetype_name"] = cfg.display_name
        rec["gics_sector"] = cfg.gics_sector

        # Layer 4 sector-specific derived ratios & warnings
        rec.update(compute_archetype_derived_metrics(rec, cfg))

        # Layer 2 forensic & solvency evaluation
        fres = evaluate_forensics(
            rec=rec,
            cfg=cfg,
            hard_filters=hard_filters,
            macro=macro,
            triangulation_fail_count=triangulation_fail_count,
            enforce_hard_filters=enforce_hard_filters,
        )
        forensic_map[rec["ticker"]] = fres

        rec["forensic_status"] = fres.forensic_status
        rec["forensic_flag_count"] = len(fres.triangulated_flags)
        rec["forensic_flags"] = fres.triangulated_flags
        rec["hard_kill_reasons"] = fres.hard_kill_reasons
        rec["data_quality_warnings"] = fres.data_quality_warnings
        rec["beneish_m_score"] = fres.beneish_m_score
        rec["dechow_f_score"] = fres.dechow_f_score
        rec["montier_c_score"] = fres.montier_c_score
        rec["sloan_accruals"] = fres.sloan_accruals
        rec["noa_to_lagged_ta"] = fres.noa_to_lagged_ta
        rec["altman_z_score"] = fres.altman_z_score
        rec["ohlson_o_prob"] = fres.ohlson_o_prob
        rec["naive_merton_dd"] = fres.naive_merton_dd
        rec["chs_12m_prob"] = fres.chs_12m_prob
        enriched_rows.append(rec)

    all_df = pd.DataFrame(enriched_rows)
    if all_df.empty:
        raise RuntimeError("No ticker records available to evaluate.")

    # Filter Layer 2 survivors for Layer 3 (short_avoid mode keeps forensic failures!)
    if keep_forensic_failures_for_short:
        surv_mask = all_df["hard_kill_reasons"].apply(
            lambda lst: "excluded_ticker" not in lst and "below_min_liquidity" not in lst
        )
    else:
        surv_mask = all_df["forensic_status"].isin(["PASS", "WARN"])

    surv_df = all_df.loc[surv_mask].copy().reset_index(drop=True)

    active_playbooks = sorted(set(filter_playbooks) | set(rank_weights.keys()))
    scored_df, pb_outputs = run_playbooks(
        surv_df,
        playbook_ids=active_playbooks,
        risk_free_rate=macro.get("risk_free_10y", 0.0425),
    )

    fusion = run_multi_playbook_fusion(
        df=scored_df,
        playbook_results=pb_outputs,
        filter_playbooks=filter_playbooks,
        rank_weights=rank_weights,
        fusion_mode=fusion_mode,
        min_filter_passes=min_filter_passes,
        conviction_bonus=conviction_bonus,
        max_per_archetype=max_per_archetype,
        max_per_gics_sector=max_per_gics_sector,
        region_min_quota=region_min_quota,
        top_n=top_n,
    )
    return all_df, forensic_map, pb_outputs, fusion


# =============================================================================
# Report Generation (JSON + 3 Decision-Ready Markdown Artifacts)
# =============================================================================

def _fmt_pct(v: Any, digits: int = 1) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    return f"{float(v) * 100:.{digits}f}%"


def _fmt_num(v: Any, digits: int = 2, suffix: str = "") -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    return f"{float(v):.{digits}f}{suffix}"


def _clean_row_for_json(row: dict[str, Any], pb_outputs: dict[str, PlaybookOutput]) -> dict[str, Any]:
    out = {k: v for k, v in row.items() if not k.startswith("_")}
    for k, v in list(out.items()):
        if isinstance(v, float) and pd.isna(v):
            out[k] = None
    t = str(out["ticker"])
    out["forensic_audit_explanations"] = (
        [explain_forensic_item(x, "HARD_KILL") for x in (out.get("hard_kill_reasons") or [])]
        + [explain_forensic_item(x, "FORENSIC_FLAG") for x in (out.get("forensic_flags") or [])]
        + [explain_forensic_item(x, "DATA_WARNING") for x in (out.get("data_quality_warnings") or [])]
    )
    out["playbook_diagnostics"] = {
        pid: {
            "passed": po.filter_reasons.get(t, ["PASS"]) == ["PASS"],
            "filter_reasons": po.filter_reasons.get(t, []),
            "diagnostics": po.diagnostics.get(t, {}),
        }
        for pid, po in pb_outputs.items()
    }
    return out


def write_artifacts(
    output_dir: Path,
    run_meta: dict[str, Any],
    all_df: pd.DataFrame,
    fetch_errors: list[dict[str, Any]],
    forensic_map: dict[str, ForensicResult],
    pb_outputs: dict[str, PlaybookOutput],
    fusion: FusionResult,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    status_counts = Counter(f.forensic_status for f in forensic_map.values())
    hard_reason_counts = Counter(
        r.split(" (")[0] for f in forensic_map.values() for r in f.hard_kill_reasons
    )
    tri_reason_counts = Counter(
        r.split(" (")[0] for f in forensic_map.values() for r in f.triangulated_flags
    )

    finalists_json = [
        _clean_row_for_json(r, pb_outputs)
        for r in fusion.finalists_df.to_dict(orient="records")
    ]
    top25_json = [
        _clean_row_for_json(r, pb_outputs)
        for r in fusion.ranked_df.head(25).to_dict(orient="records")
    ]

    # 1. screening_results.json
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_config": run_meta,
        "funnel_summary": {
            "universe_requested": run_meta["universe_requested"],
            "universe_evaluated": len(all_df),
            "fetch_errors_count": len(fetch_errors),
            "layer2_status_counts": dict(status_counts),
            "layer2_hard_kill_breakdown": dict(hard_reason_counts),
            "layer2_triangulated_flag_breakdown": dict(tri_reason_counts),
            "layer3_filter_rejected_count": fusion.filter_attrition_count,
            "layer3_ranked_survivors": len(fusion.ranked_df),
            "finalists_count": len(fusion.finalists_df),
        },
        "archetype_distribution_universe": dict(Counter(all_df["archetype_id"])),
        "archetype_distribution_finalists": dict(Counter(fusion.finalists_df["archetype_id"])) if not fusion.finalists_df.empty else {},
        "diversity_skips": fusion.diversity_skips,
        "fetch_errors": fetch_errors,
        "finalists": finalists_json,
        "top_25_contenders": top25_json,
    }
    (output_dir / "screening_results.json").write_text(
        json.dumps(payload, indent=2, default=str), encoding="utf-8"
    )

    # 2. screening_funnel.md
    rank_pids = list(fusion.rank_weights.keys())
    lines = [
        "# Multi-Playbook Institutional Equity Screening Funnel",
        "",
        f"- **Generated (UTC):** `{payload['generated_at_utc'][:19]}Z`",
        f"- **Data Stack:** `100% Free Public Open Data` (`yfinance` + `SEC EDGAR` + `FDIC BankFind` + `FRED`)",
        f"- **Preset / Mode:** `{run_meta.get('preset') or 'custom'}` | **Fusion Mode:** `{fusion.fusion_mode}`",
        f"- **Filter Playbooks:** `{fusion.filter_playbooks}` (quorum: `{fusion.min_filter_passes or 'ALL'}`)",
        f"- **Ranking Weights:** `{ {k: round(v, 3) for k, v in fusion.rank_weights.items()} }`",
        f"- **Hard Filters:** `{run_meta.get('hard_filters') or {}}`",
        f"- **Diversity Caps:** `max_per_archetype={run_meta['max_per_archetype']}`, `max_per_gics_sector={run_meta['max_per_gics_sector']}`, `region_quota={run_meta['region_min_quota']}`",
        "",
        "## Funnel Attrition Summary",
        "",
        "| Stage | Count | Notes |",
        "| :--- | ---: | :--- |",
        f"| Requested Universe | {run_meta['universe_requested']} | Fetch errors: {len(fetch_errors)} |",
        f"| Layer 1 + Layer 4 Classified | {len(all_df)} | Across {all_df['archetype_id'].nunique()} distinct detailed archetypes |",
        f"| Layer 2 Hard-Kill Rejected | {status_counts.get('FAIL_HARD', 0)} | Hard filters, liquidity wall, biotech runway, severe distress |",
        f"| Layer 2 Triangulated Forensic Rejected | {status_counts.get('FAIL_TRIANGULATED', 0)} | >= {run_meta['triangulation_fail_count']} independent accounting/distress flags |",
        f"| Layer 2 Survivors (PASS + WARN) | {status_counts.get('PASS', 0) + status_counts.get('WARN', 0)} | PASS: {status_counts.get('PASS', 0)} / WARN: {status_counts.get('WARN', 0)} |",
        f"| Layer 3 Playbook-Filter Survivors | {len(fusion.ranked_df)} | Rejected by playbook filter gates: {fusion.filter_attrition_count} |",
        f"| **Final Diversity-Guarded Shortlist** | **{len(fusion.finalists_df)}** | Diversity skips applied: {len(fusion.diversity_skips)} |",
        "",
    ]

    if hard_reason_counts:
        lines.extend(["### Layer 1 & Layer 2 Hard-Kill Breakdown", "", "| Rejection Reason | Count |", "| :--- | ---: |"])
        for reason, cnt in hard_reason_counts.most_common():
            lines.append(f"| `{reason}` | {cnt} |")
        lines.append("")

    lines.extend([
        "## Approved Finalists",
        "",
        "| Rank | Ticker | Region | Detailed Archetype | MCap ($B) | Fwd P/E | ROIC/ROTCE | True FCF Yld | 3Y Rev CAGR | Stage-2 | Forensic | Top25% PBs | Fusion Score |",
        "| ---: | :--- | :---: | :--- | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: | ---: |",
    ])
    for _, r in fusion.finalists_df.iterrows():
        mcap_b = (float(r["market_cap_usd"]) / 1e9) if pd.notna(r.get("market_cap_usd")) else None
        ret_v = r.get("rotce") if ARCHETYPES[str(r["archetype_id"])].sector_family in ("bank_lender", "reit_mortgage") and pd.notna(r.get("rotce")) else r.get("roic")
        if pd.isna(ret_v):
            ret_v = r.get("roe")
        st2 = f"{int(r['minervini_stage2_score'])}/8" if pd.notna(r.get("minervini_stage2_score")) else "—"
        lines.append(
            f"| {int(r['final_rank'])} | **{r['ticker']}** | {r['region']} | `{r['archetype_id']}` | "
            f"{_fmt_num(mcap_b, 1)} | {_fmt_num(r.get('forward_pe'), 1, 'x')} | {_fmt_pct(ret_v)} | "
            f"{_fmt_pct(r.get('true_fcf_yield'))} | {_fmt_pct(r.get('rev_cagr_3y'))} | {st2} | "
            f"`{r['forensic_status']}` | {int(r['top25_playbook_count'])}/{len(rank_pids)} | **{r['fusion_score']:.4f}** |"
        )
    lines.append("")

    if fusion.diversity_skips:
        lines.extend(["### Diversity Guardrail Skips", ""])
        for sk in fusion.diversity_skips[:10]:
            lines.append(f"- **#{sk['raw_rank']} {sk['ticker']}** (score `{sk['fusion_score']:.4f}`): skipped due to `{sk['reason']}`")
        lines.append("")

    (output_dir / "screening_funnel.md").write_text("\n".join(lines), encoding="utf-8")

    # 3. playbook_matrix.md
    all_pids = sorted(set(fusion.filter_playbooks) | set(rank_pids))
    header_cols = ["Raw#", "Ticker", "Archetype", "Fusion", "Top25%"] + [f"{pid} (CDF / #)" for pid in all_pids] + ["Key Signals / Pass-2 EDGAR"]
    pm_lines = [
        "# Multi-Playbook Joint Ranking Matrix (Top 25 Contenders)",
        "",
        f"Fusion Mode: **`{fusion.fusion_mode}`** | Active Weights: `{ {k: round(v, 3) for k, v in fusion.rank_weights.items()} }`",
        "",
        "| " + " | ".join(header_cols) + " |",
        "| " + " | ".join(["---:" if i in (0, 3) else ":---" for i in range(len(header_cols))]) + " |",
    ]
    for _, r in fusion.ranked_df.head(25).iterrows():
        cells = [
            str(int(r["raw_rank"])),
            f"**{r['ticker']}**",
            f"`{r['archetype_id']}`",
            f"**{r['fusion_score']:.4f}**",
            f"{int(r['top25_playbook_count'])}/{len(rank_pids)}",
        ]
        for pid in all_pids:
            cdf_v = r.get(f"pb_{pid}_cdf")
            rk_v = r.get(f"pb_{pid}_rank")
            ps_v = bool(r.get(f"pb_{pid}_pass"))
            badge = "✓" if ps_v else "✗"
            cells.append(f"{badge} {cdf_v:.2f} (#{int(rk_v)})")

        notes: list[str] = []
        if pd.notna(r.get("reverse_dcf_implied_cagr")):
            notes.append(f"rDCF={r['reverse_dcf_implied_cagr']:.0%}")
        if pd.notna(r.get("piotroski_f_score")):
            notes.append(f"F={int(r['piotroski_f_score'])}/9")
        if pd.notna(r.get("mohanram_g_score")):
            notes.append(f"G={r['mohanram_g_score']:.1f}/8")
        if pd.notna(r.get("eps_rev_breadth_30d_fy1")):
            notes.append(f"Rev30d={r['eps_rev_breadth_30d_fy1']:+.0%}")
        if pd.notna(r.get("form4_cluster_buyers_60d")) and int(r["form4_cluster_buyers_60d"]) > 0:
            notes.append(f"Form4={int(r['form4_cluster_buyers_60d'])}P")
        if pd.notna(r.get("fdic_cet1_pct")):
            notes.append(f"CET1={r['fdic_cet1_pct']:.1f}%")
        if pd.notna(r.get("lazy_prices_cosine_sim")):
            notes.append(f"10KSim={r['lazy_prices_cosine_sim']:.2f}")
        cells.append("; ".join(notes) if notes else "—")
        pm_lines.append("| " + " | ".join(cells) + " |")
    (output_dir / "playbook_matrix.md").write_text("\n".join(pm_lines) + "\n", encoding="utf-8")

    # 4. forensic_report.md
    fr_lines = [
        "# Layer 2 Forensic, Distress & Data-Hygiene Audit Report",
        "",
        f"- **FAIL_HARD:** `{status_counts.get('FAIL_HARD', 0)}` | **FAIL_TRIANGULATED:** `{status_counts.get('FAIL_TRIANGULATED', 0)}` | **WARN:** `{status_counts.get('WARN', 0)}` | **PASS:** `{status_counts.get('PASS', 0)}`",
        "",
        "## Finalists Forensic & Data-Quality Checklist",
        "",
        "| Ticker | Archetype | Status | Beneish M | Dechow F | Montier C | NOA/TA | Merton DD | CHS 12M | SBC/Rev | 10-K Sim | Warnings / Flags |",
        "| :--- | :--- | :---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for _, r in fusion.finalists_df.iterrows():
        all_notes = list(r.get("forensic_flags") or []) + list(r.get("data_quality_warnings") or [])
        fr_lines.append(
            f"| **{r['ticker']}** | `{r['archetype_id']}` | `{r['forensic_status']}` | "
            f"{_fmt_num(r.get('beneish_m_score'), 2)} | {_fmt_num(r.get('dechow_f_score'), 2)} | "
            f"{int(r['montier_c_score']) if pd.notna(r.get('montier_c_score')) else '—'} | "
            f"{_fmt_num(r.get('noa_to_lagged_ta'), 2)} | {_fmt_num(r.get('naive_merton_dd'), 1)} | "
            f"{_fmt_pct(r.get('chs_12m_prob'), 2)} | {_fmt_pct(r.get('sbc_to_revenue'), 1)} | "
            f"{_fmt_num(r.get('lazy_prices_cosine_sim'), 2)} | {'; '.join(all_notes) if all_notes else 'Clean'} |"
        )

    # Plain-English detailed audit notes for every finalist
    fr_lines.extend([
        "",
        "## Detailed Forensic & Audit Notes (Plain-English Explanations)",
        "",
        "> **Quick Baseline Guide:** Beneish M (`> -1.78` flags manipulation; clean mean ≈ `-2.22`) · Dechow F (`1.00` = normal average firm; `> 1.85` = elevated misstatement odds) · Montier C (`≥ 5/6` flags accounting cracks) · NOA/TA (`> 0.85` flags cumulative accrual bloat) · Merton DD (`< 1.5σ` flags solvency stress; healthy `> 4.0σ`) · CHS 12M (`> 1.5%` flags elevated failure hazard; healthy `< 0.1%`).",
        "",
    ])
    for _, r in fusion.finalists_df.iterrows():
        flags = list(r.get("forensic_flags") or [])
        warns = list(r.get("data_quality_warnings") or [])
        fr_lines.append(f"### {r['ticker']} (`{r['archetype_id']}`) — `{r['forensic_status']}`")
        if not flags and not warns:
            fr_lines.append("- **Clean Forensic & Data Profile:** No accounting, distress, cyclical, or feed-hygiene warnings triggered.")
            fr_lines.append("")
            continue
        for item_raw in flags:
            ex = explain_forensic_item(item_raw, "FORENSIC_FLAG")
            fr_lines.append(f"- **[FORENSIC FLAG] {ex['title']}** (`{ex['raw']}`)")
            fr_lines.append(f"  - *What it implies:* {ex['implication']}")
            fr_lines.append(f"  - *What to verify:* {ex['verify']}")
        for item_raw in warns:
            ex = explain_forensic_item(item_raw, "DATA_WARNING")
            fr_lines.append(f"- **[AUDIT WARNING] {ex['title']}** (`{ex['raw']}`)")
            fr_lines.append(f"  - *What it implies:* {ex['implication']}")
            fr_lines.append(f"  - *What to verify:* {ex['verify']}")
        fr_lines.append("")

    tri_fails = [f for f in forensic_map.values() if f.forensic_status == "FAIL_TRIANGULATED"]
    if tri_fails:
        fr_lines.extend(["## Triangulated Forensic Rejections", ""])
        for f in tri_fails:
            fr_lines.append(f"### {f.ticker} (`{f.archetype_id}`) — `FAIL_TRIANGULATED`")
            for item_raw in f.triangulated_flags:
                ex = explain_forensic_item(item_raw, "FORENSIC_FLAG")
                fr_lines.append(f"- **{ex['title']}** (`{ex['raw']}`): {ex['implication']} *Verify:* {ex['verify']}")
            fr_lines.append("")

    hard_fails = [f for f in forensic_map.values() if f.forensic_status == "FAIL_HARD"]
    if hard_fails:
        fr_lines.extend(["## Hard-Kill Rejections", ""])
        for f in hard_fails:
            fr_lines.append(f"- **{f.ticker}** (`{f.archetype_id}`):")
            for item_raw in f.hard_kill_reasons:
                ex = explain_forensic_item(item_raw, "HARD_KILL")
                fr_lines.append(f"  - **{ex['title']}** (`{ex['raw']}`): {ex['implication']} *Verify:* {ex['verify']}")

    (output_dir / "forensic_report.md").write_text("\n".join(fr_lines) + "\n", encoding="utf-8")


# =============================================================================
# CLI Entry Point
# =============================================================================

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Standalone 4-Layer, 51-Archetype, Multi-Playbook Institutional Equity Screener (100% Free Open Data)."
    )
    # Universe & benchmark
    parser.add_argument("--universe", type=Path, default=None, help="JSON list or newline TXT ticker universe.")
    parser.add_argument("--tickers", type=str, default=None, help="Comma-separated inline tickers (e.g., AAPL,MSFT,JPM).")
    parser.add_argument("--config", type=Path, default=None, help="Optional standalone JSON/YAML filter config file.")
    parser.add_argument("--benchmark", type=str, default="SPY", help="Benchmark ticker for beta & residual momentum (default: SPY).")

    # Layer 1 explicit hard filters (all optional — zero hidden defaults)
    parser.add_argument("--min-market-cap-m", type=float, default=None, help="Minimum market cap in USD millions.")
    parser.add_argument("--min-adv-m", type=float, default=None, help="Minimum 60d median daily dollar volume in USD millions.")
    parser.add_argument("--max-beta", type=float, default=None, help="Maximum 5Y monthly beta (fail-closed if missing).")
    parser.add_argument("--max-nd-ebitda", type=float, default=None, help="Maximum Net Debt / EBITDA (archetype overrides apply to REITs/Utilities/Banks).")
    parser.add_argument("--min-icr", type=float, default=None, help="Minimum EBIT / Interest Expense coverage for non-exempt debt-carrying issuers.")
    parser.add_argument("--require-positive-fcf", action="store_true", help="Require positive statement/EDGAR FCF (exempts Banks/REITs/Utilities/Clinical Biotech).")
    parser.add_argument("--exclude-tickers", type=str, default=None, help="Comma-separated tickers to exclude.")
    parser.add_argument("--exclude-sectors", type=str, default=None, help="Comma-separated GICS sectors or archetype IDs to exclude.")

    # Layer 3 playbooks & multi-playbook fusion
    parser.add_argument("--preset", type=str, choices=sorted(PRESETS.keys()), default=None, help="Named multi-playbook preset.")
    parser.add_argument("--filter-playbooks", type=str, default=None, help="Comma-separated filter playbooks.")
    parser.add_argument("--min-filter-passes", type=int, default=None, help="M-of-N quorum for filter playbooks (default: ALL).")
    parser.add_argument("--rank-playbooks", type=str, default=None, help="Weighted ranking playbooks (e.g., compounder:0.4,deep_value:0.3,timing_catalyst:0.3).")
    parser.add_argument("--fusion-mode", type=str, choices=["gated_ensemble", "integrated_cdf", "rrf", "weighted_z"], default=None)

    # Layer 2 forensics & post-ranking diversity
    parser.add_argument("--forensic-strictness", type=str, choices=["strict", "balanced", "lenient"], default="balanced")
    parser.add_argument("--top-n", type=int, default=10, help="Final shortlist size.")
    parser.add_argument("--max-per-archetype", type=int, default=2, help="Max finalists per detailed Layer-4 archetype.")
    parser.add_argument("--max-per-gics-sector", type=int, default=None, help="Optional max finalists per parent GICS sector.")
    parser.add_argument("--region-quota", type=str, default=None, help="Optional minimum regional quotas (e.g., HK:1,US:3).")

    # Execution & I/O
    parser.add_argument("--edgar-top-k", type=int, default=25, help="Run Pass-2 SEC EDGAR + FDIC enrichment on top K Pass-1 contenders (0 to skip).")
    parser.add_argument("--max-workers", type=int, default=8, help="Concurrent yfinance threads.")
    parser.add_argument("--cache-dir", type=Path, default=Path(".cache/equity-screener"), help="Local disk cache directory.")
    parser.add_argument("--no-cache", action="store_true", help="Bypass local disk cache.")
    parser.add_argument("--output-dir", type=Path, default=Path("screener_output"), help="Output directory for JSON & Markdown artifacts.")
    args = parser.parse_args(argv)

    cfg_file = load_optional_config(args.config)
    tickers = load_universe(args.universe, args.tickers)

    # Assemble explicit Layer 1 hard filters (CLI flags override optional --config file)
    hard_filters: dict[str, Any] = dict(cfg_file.get("hard_filters") or {})
    if args.min_market_cap_m is not None:
        hard_filters["min_market_cap_usd_m"] = args.min_market_cap_m
    if args.min_adv_m is not None:
        hard_filters["min_avg_daily_dollar_vol_m"] = args.min_adv_m
    if args.max_beta is not None:
        hard_filters["max_beta"] = args.max_beta
    if args.max_nd_ebitda is not None:
        hard_filters["max_net_debt_to_ebitda"] = args.max_nd_ebitda
    if args.min_icr is not None:
        hard_filters["min_interest_coverage"] = args.min_icr
    if args.require_positive_fcf:
        hard_filters["require_positive_fcf"] = True
    if args.exclude_tickers:
        hard_filters["excluded_tickers"] = list(hard_filters.get("excluded_tickers") or []) + parse_csv_list(args.exclude_tickers)
    if args.exclude_sectors:
        hard_filters["excluded_sectors"] = list(hard_filters.get("excluded_sectors") or []) + parse_csv_list(args.exclude_sectors)

    # Resolve preset vs custom playbooks
    preset_id = args.preset or cfg_file.get("preset")
    if preset_id is None and args.rank_playbooks is None:
        preset_id = "all_weather_quantamental"

    if preset_id is not None:
        pcfg = PRESETS[preset_id]
        filter_pbs = list(pcfg.filter_playbooks)
        min_passes = pcfg.min_filter_passes
        rank_w = dict(pcfg.rank_weights)
        fusion_mode: FusionMode = pcfg.fusion_mode
        conv_bonus = pcfg.conviction_bonus
    else:
        filter_pbs = []
        min_passes = None
        rank_w = {}
        fusion_mode = "gated_ensemble"
        conv_bonus = 0.04

    if args.filter_playbooks is not None:
        filter_pbs = parse_csv_list(args.filter_playbooks)
    if args.min_filter_passes is not None:
        min_passes = args.min_filter_passes
    if args.rank_playbooks is not None:
        rank_w = parse_weighted_playbooks(args.rank_playbooks)
    if args.fusion_mode is not None:
        fusion_mode = args.fusion_mode  # type: ignore[assignment]

    strict_map = {"strict": 2, "balanced": 3, "lenient": 4}
    tri_cutoff = strict_map[args.forensic_strictness]
    is_short_hunt = (set(rank_w.keys()) == {"short_avoid"})
    enforce_hf = bool(hard_filters) and (not is_short_hunt)
    region_quota = parse_region_quotas(args.region_quota)
    benchmark = args.benchmark or str(cfg_file.get("benchmark", "SPY"))

    provider = FreePublicProvider(cache_dir=args.cache_dir, use_cache=not args.no_cache)
    macro = provider.get_macro_context()

    print(f"[Pass 1] Fetching {len(tickers)} tickers via FreePublicProvider (benchmark={benchmark})...")
    records, fetch_errors = provider.fetch_universe(tickers, benchmark=benchmark, max_workers=args.max_workers)
    print(f"[Pass 1] Loaded {len(records)} tickers ({len(fetch_errors)} errors). Running Layers 4 -> 2 -> 3...")

    all_df, forensic_map, pb_outputs, fusion = evaluate_pipeline_pass(
        records=records,
        hard_filters=hard_filters,
        macro=macro,
        filter_playbooks=filter_pbs,
        rank_weights=rank_w,
        fusion_mode=fusion_mode,
        min_filter_passes=min_passes,
        triangulation_fail_count=tri_cutoff,
        enforce_hard_filters=enforce_hf,
        keep_forensic_failures_for_short=is_short_hunt,
        max_per_archetype=args.max_per_archetype,
        max_per_gics_sector=args.max_per_gics_sector,
        region_min_quota=region_quota,
        top_n=args.top_n,
        conviction_bonus=conv_bonus,
    )

    if args.edgar_top_k > 0 and not fusion.ranked_df.empty:
        top_tickers = fusion.ranked_df["ticker"].head(args.edgar_top_k).tolist()
        rec_by_t = {r["ticker"]: r for r in records}
        contender_recs = [rec_by_t[t] for t in top_tickers if t in rec_by_t]
        print(f"[Pass 2] Enriching Top {len(contender_recs)} contenders via SEC EDGAR (XBRL, Form 4, 13D, 8-K, Lazy Prices) & FDIC BankFind...")
        enriched_contenders = provider.enrich_contenders_pass2(contender_recs, max_contenders=len(contender_recs))
        for er in enriched_contenders:
            rec_by_t[er["ticker"]] = er
        updated_records = [rec_by_t[r["ticker"]] for r in records]

        print("[Pass 2] Re-running Layers 4 -> 2 -> 3 with reconciled primary EDGAR/FDIC figures...")
        all_df, forensic_map, pb_outputs, fusion = evaluate_pipeline_pass(
            records=updated_records,
            hard_filters=hard_filters,
            macro=macro,
            filter_playbooks=filter_pbs,
            rank_weights=rank_w,
            fusion_mode=fusion_mode,
            min_filter_passes=min_passes,
            triangulation_fail_count=tri_cutoff,
            enforce_hard_filters=enforce_hf,
            keep_forensic_failures_for_short=is_short_hunt,
            max_per_archetype=args.max_per_archetype,
            max_per_gics_sector=args.max_per_gics_sector,
            region_min_quota=region_quota,
            top_n=args.top_n,
            conviction_bonus=conv_bonus,
        )

    run_meta = {
        "preset": preset_id,
        "config_path": str(args.config) if args.config else None,
        "universe_requested": len(tickers),
        "benchmark": benchmark,
        "macro_context": macro,
        "hard_filters": hard_filters,
        "fusion_mode": fusion_mode,
        "filter_playbooks": filter_pbs,
        "min_filter_passes": min_passes,
        "rank_weights": fusion.rank_weights,
        "forensic_strictness": args.forensic_strictness,
        "triangulation_fail_count": tri_cutoff,
        "max_per_archetype": args.max_per_archetype,
        "max_per_gics_sector": args.max_per_gics_sector,
        "region_min_quota": region_quota,
        "edgar_top_k": args.edgar_top_k,
    }
    write_artifacts(
        output_dir=args.output_dir,
        run_meta=run_meta,
        all_df=all_df,
        fetch_errors=fetch_errors,
        forensic_map=forensic_map,
        pb_outputs=pb_outputs,
        fusion=fusion,
    )
    print(f"[Done] Wrote 4 artifacts to {args.output_dir}/ | Finalists ({len(fusion.finalists_df)}): {fusion.finalists_df['ticker'].tolist()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
