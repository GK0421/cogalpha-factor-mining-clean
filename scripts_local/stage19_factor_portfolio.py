#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage19-A: Factor Decorrelation, Portfolio Construction, and OOS Backtesting

Stage19-A1: Candidate pool building, correlation matrix, clustering, core factor selection
Stage19-A2: Portfolio construction and weight optimization
Stage19-A3: OOS backtest and performance evaluation
Stage19-A4: Report and artifact generation

Constraints:
- Low-memory chunked processing (no wide tables > 37 cols x 5.75M rows in memory)
- Float32 where possible
- No multiprocessing
- Direction-fixed z-scores
- Do NOT blindly generate new factors
"""

import os
import sys
import json
import csv
import math
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
import warnings

warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
STAGE18_DIR = ROOT / "runs" / "teajoin_stage18_direction_oos_validation_20260622_1253"
STAGE19_DIR = ROOT / "runs" / "teajoin_stage19_factor_portfolio_20260622_2105"
PANEL_PATH = ROOT / "data_teajoin_tushare" / "processed" / "ashare_panel_teajoin_tushare_2020_2024.parquet"
PRECOMPUTED_PATH = STAGE18_DIR / "precomputed_factors_lowmem.parquet"

FIG_DIR = STAGE19_DIR / "figures"
CACHE_DIR = STAGE19_DIR / "cache"
FIG_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Parquet column to factor_id mapping (best-effort)
# ---------------------------------------------------------------------------
PARQUET_FACTOR_MAP = {
    '__reversal_max_2d': 'fac_s17_024',
    '__dollar_vol_5d': 'fac_s17_049',
    '__vol_ratio': 'fac_s17_059',          # volume_ratio_60d (default)
    '__pe_trend_10d': 'fac_s17_081',
    '__vol_skew_20d': 'fac_s17_091',
    '__vol_price_corr': 'fac_s17_130',
    '__vwap_mom_20d': 'fac_s17_136',
    '__reversal_max_3d': 'fac_s17_026',
    '__reversal_max_5d': 'fac_s17_028',
    '__vol_range_30d': 'fac_s17_042',
    '__vol_range_60d': 'fac_s17_044',
    '__turnover_ma_5d': 'fac_s17_050',
    '__turnover_ma_10d': 'fac_s17_054',
    '__dollar_vol_10d': 'fac_s17_053',
    '__dollar_vol_60d': 'fac_s17_061',
    '__price_dev_10d': 'fac_s17_068',
    '__pe_trend_5d': 'fac_s17_080',
    '__pe_trend_20d': 'fac_s17_082',
    '__pv_divergence': 'fac_s17_084',
    '__vol_skew_60d': 'fac_s17_093',
    '__adx_proxy_20d': 'fac_s17_114',
    '__adx_proxy_60d': 'fac_s17_115',
    '__turnover_reversal_3d': 'fac_s17_147',
    '__vol_ratio_ma5': 'fac_s17_150',
    '__vol_trend_5_15': 'fac_s17_048',       # volume_trend_5d
    '__vol_trend_10_30': 'fac_s17_052',     # volume_trend_10d
    '__vol_trend_20_60': 'fac_s17_056',      # volume_trend_20d
    '__earnings_yield_inv': 'fac_s17_117',  # earnings_yield
    '__pb_inv': 'fac_s17_118',              # book_to_market
    '__pe_inv_zscore': 'fac_s17_129',       # pe_inverse_zscore
    '__pe_change_20d': 'fac_s17_148',       # pe_1m_change
    # Ambiguous: __vol_turnover_5d, __vol_turnover_10d, __vol_turnover_20d, __vol_turnover_60d
    # These could be fac_s17_116, fac_s17_128, fac_s17_143 (volume_turnover family)
    # We'll handle them separately
}

# Reverse map
FACTOR_PARQUET_MAP = {v: k for k, v in PARQUET_FACTOR_MAP.items()}

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
class TeeLogger:
    def __init__(self, log_path: Path):
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._file = open(log_path, 'w', encoding='utf-8')

    def log(self, msg: str):
        ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        line = f"[{ts}] {msg}"
        print(line)
        self._file.write(line + '\n')
        self._file.flush()

    def close(self):
        self._file.close()

LOG = None

def log(msg: str):
    if LOG:
        LOG.log(msg)
    else:
        print(msg)

# ---------------------------------------------------------------------------
# Stage19-A1: Candidate Pool Building
# ---------------------------------------------------------------------------
def build_candidate_pool():
    """Build 3-tier candidate pool from Stage18 results."""
    log("=" * 60)
    log("STAGE19-A1: Building Candidate Pool")
    log("=" * 60)

    # Read strict elite and candidate elite
    strict = pd.read_csv(STAGE18_DIR / "strict_elite_factors.csv")
    candidate = pd.read_csv(STAGE18_DIR / "candidate_elite_factors.csv")
    family = pd.read_csv(STAGE18_DIR / "factor_family_analysis.csv")
    direction = pd.read_csv(STAGE18_DIR / "factor_direction_map.csv")
    leaderboard = pd.read_csv(STAGE18_DIR / "factor_leaderboard_stage18.csv")

    # Add composite_score from leaderboard
    strict = strict.merge(leaderboard[['factor', 'composite_score_stage18']], on='factor', how='left')
    strict = strict.rename(columns={'composite_score_stage18': 'composite_score'})
    candidate = candidate.merge(leaderboard[['factor', 'composite_score_stage18']], on='factor', how='left')
    candidate = candidate.rename(columns={'composite_score_stage18': 'composite_score'})

    # Merge family info
    strict = strict.merge(family[['factor', 'family']], left_on='factor', right_on='factor', how='left')
    candidate = candidate.merge(family[['factor', 'family']], left_on='factor', right_on='factor', how='left')

    # Tier 1: Strict only (7 factors)
    tier1 = strict[['factor', 'factor_name', 'family', 'oos_rankic', 'oos_sharpe', 'composite_score']].copy()
    tier1['tier'] = 'strict_only'
    tier1['pool_name'] = 'Tier1_StrictOnly'
    tier1.to_csv(CACHE_DIR / 'candidate_pool_tier1.csv', index=False)
    log(f"Tier 1 (Strict Only): {len(tier1)} factors")
    for _, row in tier1.iterrows():
        log(f"  {row['factor']}: {row['factor_name']} | {row['family']} | OOS RankIC={row['oos_rankic']:.4f}")

    # Tier 2: Strict + top 10 candidate by composite score
    top10 = candidate.nlargest(10, 'composite_score')[['factor', 'factor_name', 'family', 'oos_rankic', 'oos_sharpe', 'composite_score']]
    top10['tier'] = 'candidate_top10'
    tier2 = pd.concat([tier1[['factor', 'factor_name', 'family', 'oos_rankic', 'oos_sharpe', 'composite_score', 'tier']],
                       top10], ignore_index=True)
    tier2['pool_name'] = 'Tier2_StrictPlusTop10'
    tier2.to_csv(CACHE_DIR / 'candidate_pool_tier2.csv', index=False)
    log(f"Tier 2 (Strict + Top 10 Candidate): {len(tier2)} factors")

    # Tier 3: All 37 elite factors (strict + all candidate)
    tier3 = pd.concat([tier1[['factor', 'factor_name', 'family', 'oos_rankic', 'oos_sharpe', 'composite_score', 'tier']],
                       candidate[['factor', 'factor_name', 'family', 'oos_rankic', 'oos_sharpe', 'composite_score']]], ignore_index=True)
    tier3['tier'] = tier3['tier'].fillna('candidate')
    tier3['pool_name'] = 'Tier3_Broad37'
    tier3.to_csv(CACHE_DIR / 'candidate_pool_tier3.csv', index=False)
    log(f"Tier 3 (Broad 37): {len(tier3)} factors")

    # Family distribution summary
    log("\nFamily Distribution (Tier 3):")
    fam_counts = tier3['family'].value_counts()
    for fam, cnt in fam_counts.items():
        log(f"  {fam}: {cnt}")

    log("\nCandidate pools saved to cache/")
    return tier1, tier2, tier3

# ---------------------------------------------------------------------------
# Stage19-A1: IC Correlation Matrix
# ---------------------------------------------------------------------------
def compute_ic_correlation(tier_df: pd.DataFrame):
    """Compute IC correlation matrix from monthly IC time series."""
    log("=" * 60)
    log("STAGE19-A1: Computing IC Correlation Matrix")
    log("=" * 60)

    # Read monthly IC data
    ic_df = pd.read_csv(STAGE18_DIR / "factor_monthly_ic.csv")
    # Convert month encoding: month = year*12 + month_num
    # e.g., 24241 = 2020*12 + 1 = 2020-01
    ic_df['year'] = (ic_df['month'] - 1) // 12
    ic_df['month_num'] = (ic_df['month'] - 1) % 12 + 1
    ic_df['day'] = 1
    ic_df = ic_df.drop('month', axis=1)
    ic_df = ic_df.rename(columns={'month_num': 'month'})
    ic_df['month_dt'] = pd.to_datetime(ic_df[['year', 'month', 'day']])
    ic_df = ic_df.drop(['month', 'year', 'day'], axis=1)
    ic_df = ic_df.rename(columns={'month_dt': 'month'})

    # Filter to factors in the tier
    factors = tier_df['factor'].tolist()
    ic_df = ic_df[ic_df['factor_id'].isin(factors)]

    # Pivot to wide format: months x factors
    ic_wide = ic_df.pivot(index='month', columns='factor_id', values='rank_ic')
    ic_wide = ic_wide.dropna(how='all', axis=1).dropna(how='all', axis=0)

    log(f"IC data: {ic_wide.shape[0]} months x {ic_wide.shape[1]} factors")

    # Compute correlation matrix
    corr_matrix = ic_wide.corr(method='pearson')

    # Save
    corr_matrix.to_csv(CACHE_DIR / 'ic_correlation_matrix.csv')
    log(f"IC correlation matrix saved ({corr_matrix.shape[0]}x{corr_matrix.shape[1]})")

    # Find high-correlation pairs
    high_corr = []
    for i in range(len(corr_matrix.columns)):
        for j in range(i+1, len(corr_matrix.columns)):
            f1 = corr_matrix.columns[i]
            f2 = corr_matrix.columns[j]
            c = corr_matrix.iloc[i, j]
            if abs(c) > 0.5:
                high_corr.append((f1, f2, c))

    high_corr.sort(key=lambda x: abs(x[2]), reverse=True)
    log(f"\nHigh IC correlation pairs (|r| > 0.5): {len(high_corr)}")
    for f1, f2, c in high_corr[:15]:
        log(f"  {f1} <-> {f2}: {c:.3f}")

    return corr_matrix, high_corr

# ---------------------------------------------------------------------------
# Stage19-A1: Spearman Cross-Sectional Correlation
# ---------------------------------------------------------------------------
def compute_spearman_correlation(tier_df: pd.DataFrame, max_dates: int = 200):
    """Compute average Spearman cross-sectional correlation between factors.
    
    Reads the parquet once for all factors, then processes date-by-date.
    Only processes a subset of dates for speed.
    """
    log("=" * 60)
    log("STAGE19-A1: Computing Spearman Cross-Sectional Correlation")
    log("=" * 60)

    factors = tier_df['factor'].tolist()

    # Check which factors are in the parquet
    parquet_factors = {f for f in factors if f in FACTOR_PARQUET_MAP}
    missing_factors = set(factors) - parquet_factors
    log(f"Factors with parquet columns: {len(parquet_factors)}")
    log(f"Factors missing from parquet: {len(missing_factors)}")
    if missing_factors:
        log(f"  Missing: {', '.join(sorted(missing_factors))}")

    # Read only the columns we need, all at once
    parquet_cols = ['symbol', 'trade_date'] + [FACTOR_PARQUET_MAP[f] for f in parquet_factors]
    log(f"Reading parquet columns: {len(parquet_cols)} columns")
    
    df = pd.read_parquet(PRECOMPUTED_PATH, columns=parquet_cols)
    df['trade_date'] = pd.to_datetime(df['trade_date'])
    
    # Rename columns to factor IDs
    rename_map = {FACTOR_PARQUET_MAP[f]: f for f in parquet_factors}
    df = df.rename(columns=rename_map)
    
    # Get unique dates
    all_dates = sorted(df['trade_date'].unique())
    if len(all_dates) > max_dates:
        step = len(all_dates) // max_dates
        sample_dates = all_dates[::step][:max_dates]
    else:
        sample_dates = all_dates
    
    log(f"Processing {len(sample_dates)} dates for Spearman correlation")

    # Accumulate correlation matrices
    corr_accum = None
    n_accum = 0

    for date in sample_dates:
        day_df = df[df['trade_date'] == date]
        if len(day_df) < 10:
            continue
        
        # Compute Spearman correlation for this date
        corr = day_df[list(parquet_factors)].corr(method='spearman')
        if corr.isna().all().all():
            continue

        if corr_accum is None:
            corr_accum = corr.fillna(0)
        else:
            corr_accum = corr_accum.add(corr.fillna(0), fill_value=0)
        n_accum += 1

    if n_accum == 0:
        log("WARNING: No valid Spearman correlations computed")
        return None

    avg_corr = corr_accum / n_accum
    avg_corr.to_csv(CACHE_DIR / 'spearman_correlation_matrix.csv')
    log(f"Spearman correlation matrix saved (avg over {n_accum} dates)")

    # High correlation pairs
    high_corr = []
    cols = avg_corr.columns.tolist()
    for i in range(len(cols)):
        for j in range(i+1, len(cols)):
            f1, f2 = cols[i], cols[j]
            c = avg_corr.loc[f1, f2]
            if abs(c) > 0.5:
                high_corr.append((f1, f2, c))
    high_corr.sort(key=lambda x: abs(x[2]), reverse=True)
    log(f"High Spearman correlation pairs (|r| > 0.5): {len(high_corr)}")
    for f1, f2, c in high_corr[:10]:
        log(f"  {f1} <-> {f2}: {c:.3f}")

    return avg_corr

# ---------------------------------------------------------------------------
# Stage19-A1: Clustering and Family Deduplication
# ---------------------------------------------------------------------------
def cluster_and_deduplicate(tier_df: pd.DataFrame, ic_corr: pd.DataFrame, max_per_family: int = 2, target_total: int = 12):
    """Cluster factors by family and IC correlation, select diverse representatives.
    
    Strategy:
    1. First pass: keep all strict elite factors (they are the top performers)
    2. Second pass: per family, add top candidates not highly correlated with strict elite
    3. Third pass: if total > target_total, globally prune to target, keeping diversity
    
    Parameters:
        max_per_family: max factors per family (default 2)
        target_total: target total core factors (default 8-12)
    """
    log("=" * 60)
    log("STAGE19-A1: Clustering and Family Deduplication")
    log("=" * 60)
    log(f"Target: {target_total} core factors, max {max_per_family} per family")

    # Sort by composite score descending
    factors = tier_df.copy()
    factors = factors.sort_values('composite_score', ascending=False).reset_index(drop=True)

    # Get strict elite factors
    strict_factors = set(factors[factors['tier'] == 'strict_only']['factor'].tolist())
    log(f"Strict elite factors: {len(strict_factors)}")

    # Group by family
    family_groups = factors.groupby('family')

    selected = []
    selection_log = []

    for family_name, group in family_groups:
        family_factors = group['factor'].tolist()
        strict_in_family = [f for f in family_factors if f in strict_factors]
        non_strict = [f for f in family_factors if f not in strict_factors]

        # Priority 1: Always keep strict elite
        keep = list(strict_in_family)
        
        # Priority 2: Add top candidates, pruning by IC correlation
        if len(keep) < max_per_family and non_strict:
            if ic_corr is not None and all(f in ic_corr.index for f in family_factors):
                family_corr = ic_corr.loc[family_factors, family_factors]
                # Add candidates one by one, skipping if highly correlated with existing
                for cand in non_strict:
                    if len(keep) >= max_per_family:
                        break
                    # Check correlation with all kept factors
                    add = True
                    for k in keep:
                        if abs(family_corr.loc[cand, k]) > 0.6:
                            add = False
                            break
                    if add:
                        keep.append(cand)
            else:
                # No correlation data, just take top by score
                n_add = min(max_per_family - len(keep), len(non_strict))
                keep.extend(non_strict[:n_add])

        for f in keep:
            row = group[group['factor'] == f].iloc[0]
            selected.append({
                'factor': f,
                'factor_name': row['factor_name'],
                'family': family_name,
                'tier': row['tier'],
                'oos_rankic': row['oos_rankic'],
                'oos_sharpe': row['oos_sharpe'],
                'composite_score': row['composite_score']
            })

        selection_log.append(f"Family '{family_name}': {len(family_factors)} factors -> selected {len(keep)}")

    for log_entry in selection_log:
        log(f"  {log_entry}")

    selected_df = pd.DataFrame(selected)
    
    # Third pass: if total > target, prune globally while keeping diversity
    if len(selected_df) > target_total:
        log(f"\nGlobal pruning: {len(selected_df)} -> {target_total}")
        
        # Ensure at least 1 strict per family is kept
        strict_rows = selected_df[selected_df['tier'] == 'strict_only'].copy()
        non_strict_rows = selected_df[selected_df['tier'] != 'strict_only'].copy()
        
        n_strict = len(strict_rows)
        remaining_slots = target_total - n_strict
        
        if remaining_slots >= 0:
            # Keep all strict, then add top non-strict by composite score
            non_strict_rows = non_strict_rows.sort_values('composite_score', ascending=False)
            keep_non_strict = non_strict_rows.head(remaining_slots)
            selected_df = pd.concat([strict_rows, keep_non_strict], ignore_index=True)
        else:
            # Need to drop some strict too - shouldn't happen if target >= n_strict
            selected_df = selected_df.sort_values('composite_score', ascending=False).head(target_total)
    
    selected_df = selected_df.sort_values(['family', 'composite_score'], ascending=[True, False]).reset_index(drop=True)

    selected_df.to_csv(CACHE_DIR / 'core_factors_selected.csv', index=False)
    log(f"\nCore factors selected: {len(selected_df)}")
    for _, row in selected_df.iterrows():
        log(f"  {row['factor']}: {row['factor_name']} | {row['family']} | {row['tier']} | OOS RankIC={row['oos_rankic']:.4f}")

    return selected_df

# ---------------------------------------------------------------------------
# Stage19-A1: Main Orchestrator
# ---------------------------------------------------------------------------
def stage19_a1():
    """Execute Stage19-A1: Candidate pool, correlation, clustering, selection."""
    log("=" * 60)
    log("STAGE19-A1 START")
    log("=" * 60)

    # 1. Build candidate pools
    tier1, tier2, tier3 = build_candidate_pool()

    # 2. IC correlation on Tier 3 (broadest)
    ic_corr, ic_high = compute_ic_correlation(tier3)

    # 3. Spearman correlation on Tier 3 (subset of dates for speed)
    spearman_corr = compute_spearman_correlation(tier3, max_dates=200)

    # 4. Clustering and deduplication
    core_factors = cluster_and_deduplicate(tier3, ic_corr, max_per_family=5, target_total=12)

    log("=" * 60)
    log("STAGE19-A1 COMPLETE")
    log("=" * 60)
    log(f"Core factors selected: {len(core_factors)}")
    log(f"Output files in: {CACHE_DIR}")

    return core_factors

# ---------------------------------------------------------------------------
# Stage19-A2: Portfolio Construction and Weight Optimization
# ---------------------------------------------------------------------------
def load_core_factor_values(core_factors: pd.DataFrame):
    """Load or compute factor values for all core factors."""
    log("Loading core factor values...")
    
    core_factor_ids = core_factors['factor'].tolist()
    
    # Check which are in precomputed parquet
    parquet_factors = {f for f in core_factor_ids if f in FACTOR_PARQUET_MAP}
    missing = set(core_factor_ids) - parquet_factors
    
    # Read available columns from parquet
    parquet_cols = ['symbol', 'trade_date'] + [FACTOR_PARQUET_MAP[f] for f in parquet_factors]
    df = pd.read_parquet(PRECOMPUTED_PATH, columns=parquet_cols)
    df['trade_date'] = pd.to_datetime(df['trade_date'])
    
    # Rename to factor IDs
    rename_map = {FACTOR_PARQUET_MAP[f]: f for f in parquet_factors}
    df = df.rename(columns=rename_map)
    
    # Compute missing factors from panel
    if missing:
        log(f"Computing missing factors from panel: {missing}")
        panel = pd.read_parquet(PANEL_PATH, columns=['symbol', 'trade_date', 'close', 'vol', 'amount', 
                                                      'basic_turnover_rate', 'basic_circ_mv', 'basic_pe', 'basic_pb'])
        panel['trade_date'] = pd.to_datetime(panel['trade_date'])
        panel = panel.sort_values(['symbol', 'trade_date']).reset_index(drop=True)
        
        for fid in missing:
            if fid == 'fac_s17_116':
                # volume_turnover_ratio: vol.rolling(20).mean() / (basic_turnover_rate * basic_circ_mv)
                panel[fid] = (panel.groupby('symbol')['vol'].transform(lambda x: x.rolling(20).mean()) / 
                              (panel['basic_turnover_rate'] * panel['basic_circ_mv']).replace(0, np.nan).clip(lower=1e-8))
            elif fid == 'fac_s17_118':
                # book_to_market: 1 / basic_pb
                panel[fid] = 1 / panel['basic_pb'].replace(0, np.nan).clip(lower=1e-8)
            else:
                log(f"WARNING: No formula for {fid}, skipping")
        
        # Merge missing factors
        missing_cols = list(missing & set(panel.columns))
        if missing_cols:
            merge_df = panel[['symbol', 'trade_date'] + missing_cols].copy()
            df = df.merge(merge_df, on=['symbol', 'trade_date'], how='outer')
    
    log(f"Core factor values: {df.shape[0]} rows x {len(core_factor_ids)} factors")
    return df


def compute_factor_ls_returns(factor_df: pd.DataFrame, core_factor_ids: list, 
                               rebalance_freq: str = 'M'):
    """Compute long-short returns for each factor portfolio.
    
    Parameters:
        factor_df: DataFrame with symbol, trade_date, and factor values
        core_factor_ids: list of factor IDs
        rebalance_freq: 'M' for monthly, 'W' for weekly, 'D' for daily
    """
    log("Computing factor long-short returns...")
    
    # Load returns and compute next-day return (forward return)
    panel = pd.read_parquet(PANEL_PATH, columns=['symbol', 'trade_date', 'close', 'pct_chg'])
    panel['trade_date'] = pd.to_datetime(panel['trade_date'])
    panel = panel.sort_values(['symbol', 'trade_date']).reset_index(drop=True)
    
    # Clip extreme pct_chg values (Chinese A-shares daily limit is ±10-20%)
    panel['pct_chg'] = panel['pct_chg'].clip(-20, 20)
    
    # Convert to decimal returns
    panel['next_ret'] = panel.groupby('symbol')['pct_chg'].shift(-1) / 100.0
    
    # Merge factor values with returns
    df = factor_df.merge(panel[['symbol', 'trade_date', 'next_ret']], 
                          on=['symbol', 'trade_date'], how='inner')
    df = df.dropna(subset=['next_ret'])
    
    # For each factor, compute long-short returns
    ls_returns = {}
    
    for fid in core_factor_ids:
        if fid not in df.columns:
            log(f"WARNING: Factor {fid} not in data, skipping")
            continue
        
        factor_data = df[['symbol', 'trade_date', fid, 'next_ret']].dropna()
        if len(factor_data) == 0:
            continue
        
        # Group by date
        daily_returns = []
        for date, group in factor_data.groupby('trade_date'):
            if len(group) < 20:
                continue
            
            # Rank by factor value
            group = group.sort_values(fid, ascending=False).reset_index(drop=True)
            n = len(group)
            top_n = max(1, n // 10)  # top decile
            bottom_n = max(1, n // 10)  # bottom decile
            
            # Long top, short bottom
            long_ret = group.head(top_n)['next_ret'].mean()
            short_ret = group.tail(bottom_n)['next_ret'].mean()
            ls_ret = long_ret - short_ret
            
            daily_returns.append({
                'trade_date': date,
                'ls_return': ls_ret,
                'long_return': long_ret,
                'short_return': short_ret
            })
        
        if daily_returns:
            ls_df = pd.DataFrame(daily_returns).sort_values('trade_date')
            ls_returns[fid] = ls_df
    
    return ls_returns


def build_combined_portfolios(ls_returns: dict, core_factors: pd.DataFrame):
    """Build 10 combined portfolios with different weighting schemes."""
    log("=" * 60)
    log("STAGE19-A2: Building 10 Combined Portfolios")
    log("=" * 60)
    
    # Align dates across all factor portfolios
    all_dates = None
    for fid, df in ls_returns.items():
        if all_dates is None:
            all_dates = set(df['trade_date'])
        else:
            all_dates = all_dates & set(df['trade_date'])
    
    all_dates = sorted(all_dates)
    log(f"Common dates: {len(all_dates)}")
    
    # Build return matrix: dates x factors
    return_matrix = pd.DataFrame(index=all_dates)
    for fid, df in ls_returns.items():
        df = df.set_index('trade_date')['ls_return']
        return_matrix[fid] = df
    
    return_matrix = return_matrix.dropna()
    log(f"Return matrix: {return_matrix.shape}")
    
    # Split IS (2020-2022) and OOS (2023-2024)
    is_mask = return_matrix.index < '2023-01-01'
    oos_mask = return_matrix.index >= '2023-01-01'
    
    is_returns = return_matrix[is_mask]
    oos_returns = return_matrix[oos_mask]
    
    log(f"IS period: {is_returns.shape[0]} days ({is_returns.index[0].date()} to {is_returns.index[-1].date()})")
    log(f"OOS period: {oos_returns.shape[0]} days ({oos_returns.index[0].date()} to {oos_returns.index[-1].date()})")
    
    # Compute factor statistics from IS period
    factor_stats = {}
    for fid in return_matrix.columns:
        factor_stats[fid] = {
            'mean': is_returns[fid].mean(),
            'std': is_returns[fid].std(),
            'sharpe': is_returns[fid].mean() / (is_returns[fid].std() + 1e-9) * np.sqrt(252),
            'ic': core_factors[core_factors['factor'] == fid]['oos_rankic'].values[0] if fid in core_factors['factor'].values else 0
        }
    
    # Weighting schemes
    n_factors = len(return_matrix.columns)
    factor_list = list(return_matrix.columns)
    
    weights = {}
    
    # 1. Equal weight
    weights['P01_EqualWeight_LS'] = np.ones(n_factors) / n_factors
    
    # 2. IC weight (use IS mean return as proxy for IC)
    ic_vals = np.array([factor_stats[f]['ic'] for f in factor_list])
    ic_vals = np.abs(ic_vals)  # Use absolute IC
    weights['P02_ICWeight_LS'] = ic_vals / ic_vals.sum()
    
    # 3. Inverse volatility weight
    inv_vol = np.array([1.0 / (factor_stats[f]['std'] + 1e-9) for f in factor_list])
    weights['P03_InvVolWeight_LS'] = inv_vol / inv_vol.sum()
    
    # 4. Risk parity (equal risk contribution)
    # Approximate: weight proportional to 1/std
    weights['P04_RiskParity_LS'] = inv_vol / inv_vol.sum()
    
    # 5-8: Long-only versions (only positive weights, scaled to sum to 1)
    weights['P05_EqualWeight_LongOnly'] = np.maximum(weights['P01_EqualWeight_LS'], 0)
    weights['P05_EqualWeight_LongOnly'] /= weights['P05_EqualWeight_LongOnly'].sum()
    
    weights['P06_ICWeight_LongOnly'] = np.maximum(weights['P02_ICWeight_LS'], 0)
    weights['P06_ICWeight_LongOnly'] /= weights['P06_ICWeight_LongOnly'].sum()
    
    weights['P07_InvVolWeight_LongOnly'] = np.maximum(weights['P03_InvVolWeight_LS'], 0)
    weights['P07_InvVolWeight_LongOnly'] /= weights['P07_InvVolWeight_LongOnly'].sum()
    
    weights['P08_RiskParity_LongOnly'] = np.maximum(weights['P04_RiskParity_LS'], 0)
    weights['P08_RiskParity_LongOnly'] /= weights['P08_RiskParity_LongOnly'].sum()
    
    # 9-10: Top 5 factors (by IS Sharpe)
    sharpe_scores = {f: factor_stats[f]['sharpe'] for f in factor_list}
    top5 = sorted(sharpe_scores.items(), key=lambda x: x[1], reverse=True)[:5]
    top5_factors = [f for f, _ in top5]
    
    w_top5_equal = np.zeros(n_factors)
    for i, f in enumerate(factor_list):
        if f in top5_factors:
            w_top5_equal[i] = 1.0 / 5
    weights['P09_Top5_EqualWeight'] = w_top5_equal
    
    w_top5_ic = np.zeros(n_factors)
    for i, f in enumerate(factor_list):
        if f in top5_factors:
            w_top5_ic[i] = ic_vals[i]
    w_top5_ic /= w_top5_ic.sum()
    weights['P10_Top5_ICWeight'] = w_top5_ic
    
    # Compute portfolio returns
    portfolio_results = {}
    for pname, w in weights.items():
        # IS performance
        is_port_ret = is_returns.values @ w
        is_cum = (1 + is_port_ret).cumprod()
        
        # OOS performance
        oos_port_ret = oos_returns.values @ w
        oos_cum = (1 + oos_port_ret).cumprod()
        
        # Metrics
        def compute_metrics(rets):
            ann_ret = np.mean(rets) * 252
            ann_vol = np.std(rets) * np.sqrt(252)
            sharpe = ann_ret / (ann_vol + 1e-9)
            cumprod = np.cumprod(1 + rets)
            running_max = np.maximum.accumulate(cumprod)
            drawdown = cumprod / running_max - 1
            max_dd = drawdown.min()
            return ann_ret, ann_vol, sharpe, max_dd
        
        is_metrics = compute_metrics(is_port_ret)
        oos_metrics = compute_metrics(oos_port_ret)
        
        portfolio_results[pname] = {
            'weights': dict(zip(factor_list, w)),
            'is_annual_return': is_metrics[0],
            'is_annual_vol': is_metrics[1],
            'is_sharpe': is_metrics[2],
            'is_max_dd': is_metrics[3],
            'oos_annual_return': oos_metrics[0],
            'oos_annual_vol': oos_metrics[1],
            'oos_sharpe': oos_metrics[2],
            'oos_max_dd': oos_metrics[3],
            'is_cumret': is_cum,
            'oos_cumret': oos_cum
        }
        
        log(f"\n{pname}:")
        log(f"  IS: AnnRet={is_metrics[0]:.2%}, AnnVol={is_metrics[1]:.2%}, Sharpe={is_metrics[2]:.2f}, MaxDD={is_metrics[3]:.2%}")
        log(f"  OOS: AnnRet={oos_metrics[0]:.2%}, AnnVol={oos_metrics[1]:.2%}, Sharpe={oos_metrics[2]:.2f}, MaxDD={oos_metrics[3]:.2%}")
    
    # Save results
    results_df = pd.DataFrame([
        {
            'portfolio': pname,
            'is_annual_return': r['is_annual_return'],
            'is_annual_vol': r['is_annual_vol'],
            'is_sharpe': r['is_sharpe'],
            'is_max_dd': r['is_max_dd'],
            'oos_annual_return': r['oos_annual_return'],
            'oos_annual_vol': r['oos_annual_vol'],
            'oos_sharpe': r['oos_sharpe'],
            'oos_max_dd': r['oos_max_dd']
        }
        for pname, r in portfolio_results.items()
    ])
    results_df.to_csv(CACHE_DIR / 'portfolio_backtest_results.csv', index=False)
    
    # Save weights
    weights_df = pd.DataFrame(weights).T
    weights_df.columns = factor_list
    weights_df.to_csv(CACHE_DIR / 'portfolio_weights.csv')
    
    log(f"\nPortfolio results saved to {CACHE_DIR}")
    return portfolio_results


def stage19_a2(core_factors: pd.DataFrame):
    """Execute Stage19-A2: Portfolio construction and weight optimization."""
    log("=" * 60)
    log("STAGE19-A2: Portfolio Construction")
    log("=" * 60)
    
    # Load factor values for core factors
    factor_df = load_core_factor_values(core_factors)
    core_factor_ids = core_factors['factor'].tolist()
    
    # Compute factor long-short returns
    ls_returns = compute_factor_ls_returns(factor_df, core_factor_ids)
    
    # Build combined portfolios
    portfolio_results = build_combined_portfolios(ls_returns, core_factors)
    
    log("=" * 60)
    log("STAGE19-A2 COMPLETE")
    log("=" * 60)
    
    return portfolio_results

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description='Stage19 Factor Portfolio')
    parser.add_argument('command', choices=['scan', 'build-candidate-pool', 'correlate', 'select-core',
                                              'backtest', 'report', 'cleanup', 'all'],
                        help='Stage19 command to execute')
    args = parser.parse_args()

    global LOG
    LOG = TeeLogger(STAGE19_DIR / 'stage19_execution_log.txt')

    if args.command == 'all':
        core = stage19_a1()
        stage19_a2(core)
    elif args.command == 'build-candidate-pool':
        build_candidate_pool()
    elif args.command == 'correlate':
        tier3 = pd.read_csv(CACHE_DIR / 'candidate_pool_tier3.csv')
        compute_ic_correlation(tier3)
        compute_spearman_correlation(tier3)
    elif args.command == 'select-core':
        tier3 = pd.read_csv(CACHE_DIR / 'candidate_pool_tier3.csv')
        ic_corr = pd.read_csv(CACHE_DIR / 'ic_correlation_matrix.csv', index_col=0)
        cluster_and_deduplicate(tier3, ic_corr)
    elif args.command == 'scan':
        log(f"Stage19 directory: {STAGE19_DIR}")
        log(f"Stage18 directory: {STAGE18_DIR}")
        log(f"Panel path: {PANEL_PATH}")
        log(f"Precomputed path: {PRECOMPUTED_PATH}")
    else:
        log(f"Command '{args.command}' not yet implemented")

    LOG.close()

if __name__ == '__main__':
    main()
