"""Layer 3B: Multi-Playbook Joint Filtering & Ranking Fusion Engine.

Combines multiple Layer 3 institutional playbooks via 4 explicit fusion modes:
  1. `gated_ensemble` (default) — Selected filter playbooks gate (ALL or M-of-N quorum),
     then ranking playbooks fuse multiplicatively via Normal CDF (FTSE/AQR integrated style).
  2. `integrated_cdf`           — Pure multiplicative Normal CDF fusion Prod(S_k ^ w_k)
     across all active ranking playbooks (rewards cross-playbook balance, no hard cliff).
  3. `rrf`                      — Reciprocal Rank Fusion Sum(w_k / (K + rank_k)),
     outlier-proof consensus ranking across heterogeneous playbooks.
  4. `weighted_z`               — Linear weighted Z-score + optional Multi-Playbook
     Conviction Bonus (+bonus per playbook in top 25% of peer group).

Also enforces post-ranking portfolio diversity & anti-concentration guardrails
(`max_per_archetype`, `max_per_gics_sector`, `region_min_quota`) and provides
6 ready-to-use named presets.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any, Literal

import numpy as np
import pandas as pd

from playbooks import PlaybookOutput


FusionMode = Literal["gated_ensemble", "integrated_cdf", "rrf", "weighted_z"]


@dataclass(frozen=True)
class PresetConfig:
    preset_id: str
    description: str
    filter_playbooks: list[str]
    min_filter_passes: int | None  # None => must pass ALL filter_playbooks
    rank_weights: dict[str, float]
    fusion_mode: FusionMode
    conviction_bonus: float = 0.04


PRESETS: dict[str, PresetConfig] = {
    "secular_compounder_growth": PresetConfig(
        preset_id="secular_compounder_growth",
        description="5-year secular compounders with GARP valuation discipline & light trend confirmation.",
        filter_playbooks=["compounder", "garp_growth"],
        min_filter_passes=1,  # Must clear at least 1 of Compounder or GARP filter gates
        rank_weights={
            "compounder": 0.40,
            "garp_growth": 0.35,
            "multifactor_rich_cheap": 0.15,
            "timing_catalyst": 0.10,
        },
        fusion_mode="gated_ensemble",
    ),
    "deep_value_catalyst": PresetConfig(
        preset_id="deep_value_catalyst",
        description="Cheap Acquirer's Multiple / Shareholder Yield stocks backed by Piotroski F & catalysts.",
        filter_playbooks=["deep_value"],
        min_filter_passes=1,
        rank_weights={
            "deep_value": 0.45,
            "compounder": 0.25,
            "timing_catalyst": 0.30,
        },
        fusion_mode="gated_ensemble",
    ),
    "all_weather_quantamental": PresetConfig(
        preset_id="all_weather_quantamental",
        description="Outlier-proof Reciprocal Rank Fusion consensus across Quality, Value, Multi-Factor & Timing.",
        filter_playbooks=[],
        min_filter_passes=None,
        rank_weights={
            "compounder": 0.30,
            "deep_value": 0.25,
            "multifactor_rich_cheap": 0.25,
            "timing_catalyst": 0.20,
        },
        fusion_mode="rrf",
    ),
    "defensive_quality_income": PresetConfig(
        preset_id="defensive_quality_income",
        description="Low-beta dividend compounders excluding top-25% sucker yields, fused multiplicatively.",
        filter_playbooks=["defensive_income"],
        min_filter_passes=1,
        rank_weights={
            "defensive_income": 0.45,
            "compounder": 0.40,
            "deep_value": 0.15,
        },
        fusion_mode="integrated_cdf",
    ),
    "breakout_growth_leaders": PresetConfig(
        preset_id="breakout_growth_leaders",
        description="High-conviction Stage-2 / revision-momentum growth leaders passing BOTH GARP & Timing gates.",
        filter_playbooks=["garp_growth", "timing_catalyst"],
        min_filter_passes=2,
        rank_weights={
            "garp_growth": 0.45,
            "timing_catalyst": 0.35,
            "compounder": 0.20,
        },
        fusion_mode="gated_ensemble",
    ),
    "forensic_short_hunt": PresetConfig(
        preset_id="forensic_short_hunt",
        description="Standalone Short / Avoid watchlist targeting melting ice cubes, forensic cracks & dilution.",
        filter_playbooks=[],
        min_filter_passes=None,
        rank_weights={"short_avoid": 1.0},
        fusion_mode="weighted_z",
        conviction_bonus=0.0,
    ),
}


@dataclass
class FusionResult:
    fusion_mode: FusionMode
    filter_playbooks: list[str]
    min_filter_passes: int | None
    rank_weights: dict[str, float]
    ranked_df: pd.DataFrame            # All playbook-filter survivors sorted by fusion_score desc
    finalists_df: pd.DataFrame         # Diversity-constrained Top-N shortlist
    filter_attrition_count: int
    filter_rejected_tickers: list[dict[str, Any]] = field(default_factory=list)
    diversity_skips: list[dict[str, Any]] = field(default_factory=list)


def run_multi_playbook_fusion(
    df: pd.DataFrame,
    playbook_results: dict[str, PlaybookOutput],
    filter_playbooks: list[str],
    rank_weights: dict[str, float],
    fusion_mode: FusionMode = "gated_ensemble",
    min_filter_passes: int | None = None,
    rrf_k: int = 20,
    conviction_bonus: float = 0.04,
    max_per_archetype: int = 2,
    max_per_gics_sector: int | None = None,
    region_min_quota: dict[str, int] | None = None,
    top_n: int = 10,
) -> FusionResult:
    """Filter and jointly rank a clean survivor dataframe across multiple Layer 3 playbooks."""
    if df.empty:
        return FusionResult(
            fusion_mode=fusion_mode,
            filter_playbooks=filter_playbooks,
            min_filter_passes=min_filter_passes,
            rank_weights=rank_weights,
            ranked_df=df.copy(),
            finalists_df=df.copy(),
            filter_attrition_count=0,
        )

    # Normalize ranking weights cleanly to sum to 1.0
    w_sum = sum(max(0.0, float(v)) for v in rank_weights.values())
    if w_sum <= 0:
        raise ValueError("rank_weights must contain positive weights.")
    norm_w = {k: max(0.0, float(v)) / w_sum for k, v in rank_weights.items() if float(v) > 0}

    work = df.copy()
    # Attach per-playbook columns so downstream reports have full transparency
    all_pids = sorted(set(filter_playbooks) | set(norm_w.keys()))
    for pid in all_pids:
        po = playbook_results[pid]
        work[f"pb_{pid}_pass"] = po.filter_passed.reindex(work.index).fillna(False).astype(bool)
        work[f"pb_{pid}_cdf"] = po.cdf_score.reindex(work.index).fillna(0.5).astype(float)
        work[f"pb_{pid}_z"] = po.z_score.reindex(work.index).fillna(0.0).astype(float)
        work[f"pb_{pid}_rank"] = po.rank.reindex(work.index).fillna(len(work)).astype(int)
        work[f"pb_{pid}_top25"] = po.top_quartile.reindex(work.index).fillna(False).astype(bool)

    # ---- Step 1: Multi-Playbook Filter Gate (ALL or M-of-N Quorum) ----
    filter_rejected: list[dict[str, Any]] = []
    if filter_playbooks:
        req = len(filter_playbooks) if min_filter_passes is None else max(1, min(min_filter_passes, len(filter_playbooks)))
        pass_counts = sum(work[f"pb_{pid}_pass"].astype(int) for pid in filter_playbooks)
        work["filter_playbooks_passed"] = pass_counts
        keep_mask = pass_counts >= req
        # In pure `integrated_cdf`, `rrf`, or `weighted_z`, still honor filter_playbooks if user explicitly provided them
        for idx in work.index[~keep_mask]:
            t = str(work.at[idx, "ticker"])
            fail_map = {
                pid: playbook_results[pid].filter_reasons.get(t, [])
                for pid in filter_playbooks
                if not bool(work.at[idx, f"pb_{pid}_pass"])
            }
            filter_rejected.append({
                "ticker": t,
                "archetype_id": str(work.at[idx, "archetype_id"]),
                "passed_count": int(pass_counts.loc[idx]),
                "required_count": req,
                "failed_playbooks": fail_map,
            })
        survivors = work.loc[keep_mask].copy()
    else:
        work["filter_playbooks_passed"] = 0
        survivors = work.copy()

    if survivors.empty:
        return FusionResult(
            fusion_mode=fusion_mode,
            filter_playbooks=filter_playbooks,
            min_filter_passes=min_filter_passes,
            rank_weights=norm_w,
            ranked_df=survivors,
            finalists_df=survivors,
            filter_attrition_count=len(filter_rejected),
            filter_rejected_tickers=filter_rejected,
        )

    # Recompute clean intra-survivor ranks for RRF accuracy
    for pid in norm_w:
        survivors[f"pb_{pid}_surv_rank"] = survivors[f"pb_{pid}_cdf"].rank(ascending=False, method="min").astype(int)

    # Multi-playbook conviction count: how many active ranking playbooks place ticker in top 25%
    top25_count = sum(survivors[f"pb_{pid}_top25"].astype(int) for pid in norm_w)
    survivors["top25_playbook_count"] = top25_count

    # ---- Step 2: Compute Joint Fusion Score ----
    scores = pd.Series(0.0, index=survivors.index, dtype=float)

    if fusion_mode in ("gated_ensemble", "integrated_cdf"):
        # Multiplicative Normal CDF fusion: Prod(S_k ^ w_k) in log space for numerical stability
        log_prod = pd.Series(0.0, index=survivors.index, dtype=float)
        for pid, w in norm_w.items():
            s_k = survivors[f"pb_{pid}_cdf"].clip(0.01, 0.99)
            log_prod += w * np.log(s_k)
        scores = np.exp(log_prod)
        if conviction_bonus > 0 and len(norm_w) >= 2:
            # Small bounded boost rewarding genuine cross-playbook consensus
            scores = (scores + (conviction_bonus * 0.25) * top25_count).clip(0.0, 1.0)
    elif fusion_mode == "rrf":
        # Reciprocal Rank Fusion: Sum(w_k / (K + rank_k)), rescaled to [0, 1] relative to theoretical max
        raw_rrf = pd.Series(0.0, index=survivors.index, dtype=float)
        for pid, w in norm_w.items():
            raw_rrf += w / (float(rrf_k) + survivors[f"pb_{pid}_surv_rank"].astype(float))
        max_possible = 1.0 / (float(rrf_k) + 1.0)
        scores = raw_rrf / max_possible
    elif fusion_mode == "weighted_z":
        wz = pd.Series(0.0, index=survivors.index, dtype=float)
        for pid, w in norm_w.items():
            wz += w * survivors[f"pb_{pid}_z"].clip(-3.0, 3.0)
        if conviction_bonus > 0 and len(norm_w) >= 2:
            wz += conviction_bonus * top25_count
        scores = wz
    else:
        raise ValueError(f"Unsupported fusion_mode '{fusion_mode}'")

    survivors["fusion_score"] = scores.round(5)
    # Deterministic tie-breaker: higher fusion_score, higher top25_playbook_count, larger market cap
    survivors = survivors.sort_values(
        by=["fusion_score", "top25_playbook_count", "market_cap_usd"],
        ascending=[False, False, False],
        na_position="last",
    ).reset_index(drop=True)
    survivors["raw_rank"] = np.arange(1, len(survivors) + 1)

    # ---- Step 3: Post-Ranking Diversity & Regional Guardrails ----
    selected_indices: list[int] = []
    arch_counts: dict[str, int] = {}
    sec_counts: dict[str, int] = {}
    reg_counts: dict[str, int] = {}
    diversity_skips: list[dict[str, Any]] = []
    skipped_tickers: set[str] = set()

    def _record_skip(row_s: pd.Series, skip_reason: str | None) -> None:
        t = str(row_s["ticker"])
        if t not in skipped_tickers:
            skipped_tickers.add(t)
            diversity_skips.append({
                "ticker": t,
                "raw_rank": int(row_s["raw_rank"]),
                "fusion_score": float(row_s["fusion_score"]),
                "reason": skip_reason,
            })

    quotas = {k.upper(): int(v) for k, v in (region_min_quota or {}).items() if int(v) > 0}

    def _can_add(row_s: pd.Series) -> tuple[bool, str | None]:
        arch = str(row_s["archetype_id"])
        sec = str(row_s["gics_sector"])
        if max_per_archetype and arch_counts.get(arch, 0) >= max_per_archetype:
            return False, f"max_per_archetype ({arch} >= {max_per_archetype})"
        if max_per_gics_sector and sec_counts.get(sec, 0) >= max_per_gics_sector:
            return False, f"max_per_gics_sector ({sec} >= {max_per_gics_sector})"
        return True, None

    def _commit(i_idx: int, row_s: pd.Series) -> None:
        selected_indices.append(i_idx)
        arch = str(row_s["archetype_id"])
        sec = str(row_s["gics_sector"])
        reg = str(row_s.get("region", "US")).upper()
        arch_counts[arch] = arch_counts.get(arch, 0) + 1
        sec_counts[sec] = sec_counts.get(sec, 0) + 1
        reg_counts[reg] = reg_counts.get(reg, 0) + 1

    # Reserve slots for regional quotas first if requested (e.g., at least 1 HK name in US+HK mandate)
    reserved_needed = sum(quotas.values())
    main_budget = max(0, top_n - reserved_needed)

    for i_idx, row_s in survivors.iterrows():
        if len(selected_indices) >= main_budget:
            break
        ok, skip_reason = _can_add(row_s)
        if ok:
            _commit(i_idx, row_s)
        else:
            _record_skip(row_s, skip_reason)

    # Fulfill any unmet regional quotas from highest-ranked remaining names in that region
    for reg_key, min_q in quotas.items():
        while reg_counts.get(reg_key, 0) < min_q and len(selected_indices) < top_n:
            found = False
            for i_idx, row_s in survivors.iterrows():
                if i_idx in selected_indices:
                    continue
                if str(row_s.get("region", "")).upper() != reg_key:
                    continue
                ok, _ = _can_add(row_s)
                if ok:
                    _commit(i_idx, row_s)
                    found = True
                    break
            if not found:
                break

    # Fill any remaining slots up to top_n from top ranked remaining names
    for i_idx, row_s in survivors.iterrows():
        if len(selected_indices) >= top_n:
            break
        if i_idx in selected_indices:
            continue
        ok, skip_reason = _can_add(row_s)
        if ok:
            _commit(i_idx, row_s)
        else:
            _record_skip(row_s, skip_reason)

    finalists = survivors.loc[selected_indices].copy().reset_index(drop=True)
    finalists["final_rank"] = np.arange(1, len(finalists) + 1)

    return FusionResult(
        fusion_mode=fusion_mode,
        filter_playbooks=filter_playbooks,
        min_filter_passes=min_filter_passes,
        rank_weights=norm_w,
        ranked_df=survivors,
        finalists_df=finalists,
        filter_attrition_count=len(filter_rejected),
        filter_rejected_tickers=filter_rejected,
        diversity_skips=diversity_skips,
    )
