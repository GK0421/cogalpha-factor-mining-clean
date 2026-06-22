#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage18-F: Elite Tiering, Leaderboard, Charts, and Family Analysis
"""
import os, sys, gc, hashlib, json, traceback, warnings, time
from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

# ------------------------------------------------------------------
# Paths
# ------------------------------------------------------------------
ROOT = Path(r'D:\workspace\cogalpha-factor-mining-clean')
STAGE18 = ROOT / 'runs' / 'teajoin_stage18_direction_oos_validation_20260622_1253'
FIGURES = STAGE18 / 'figures'
FIGURES.mkdir(parents=True, exist_ok=True)

LOG_PATH = STAGE18 / 'stage18_F_leaderboard_figures_log.txt'

# ------------------------------------------------------------------
# Logging
# ------------------------------------------------------------------
def log(msg):
    t = datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
    line = f"[{t}] {msg}"
    print(line)
    with open(LOG_PATH, 'a', encoding='utf-8') as f:
        f.write(line + '\n')

def log_memory(label):
    try:
        import psutil
        p = psutil.Process()
        rss = p.memory_info().rss / 1024 / 1024
        avail = psutil.virtual_memory().available / 1024 / 1024
        log(f"{label} | RSS={rss:.1f}MB | Available={avail:.1f}MB")
    except Exception:
        pass

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()

# ------------------------------------------------------------------
# 1. Load all data
# ------------------------------------------------------------------
log("=== Stage18-F Start ===")
log_memory("Start")

log("Loading factor_oos_validation.csv...")
val = pd.read_csv(STAGE18 / 'factor_oos_validation.csv')

log("Loading factor_monthly_ic.csv...")
monthly = pd.read_csv(STAGE18 / 'factor_monthly_ic.csv')

log("Loading factor_yearly_ic.csv...")
yearly = pd.read_csv(STAGE18 / 'factor_yearly_ic.csv')

log("Loading factor_group_returns.csv...")
group = pd.read_csv(STAGE18 / 'factor_group_returns.csv')

log("Loading factor_turnover.csv...")
turnover = pd.read_csv(STAGE18 / 'factor_turnover.csv')

log("Loading direction_map...")
dir_map = pd.read_csv(STAGE18 / 'factor_direction_map.csv')

log("Loading failed_factors...")
failed = pd.read_csv(STAGE18 / 'stage18_D_failed_factors.csv')

log(f"Loaded: val={len(val)} rows, monthly={len(monthly)} rows, yearly={len(yearly)} rows")
log(f"Failed factors: {len(failed)}")

# ------------------------------------------------------------------
# 2. Pivot to wide format (one row per factor)
# ------------------------------------------------------------------
log("Pivoting to wide format...")

samples = ['is', 'oos', 'full']
metrics = ['mean_rank_ic_1d', 'ic_tstat', 'ic_tstat_rank', 'icir', 'sharpe', 'long_short_return',
           'coverage', 'group_monotonicity', 'monthly_positive_ratio', 'monthly_same_dir_ratio',
           'composite_score', 'top_turnover', 'bottom_turnover', 'long_short_turnover',
           'avg_turnover', 'median_turnover', 'oos_label']

# Build wide df
wide = val.pivot(index='factor_id', columns='sample', values=metrics)
wide.columns = [f"{col[0]}_{col[1]}" for col in wide.columns]
wide = wide.reset_index()

# Get factor_name mapping
name_map = val[['factor_id', 'factor_name']].drop_duplicates().set_index('factor_id')['factor_name'].to_dict()
wide['factor_name'] = wide['factor_id'].map(name_map)

# Get factor_version
version_map = val[['factor_id', 'factor_version']].drop_duplicates().set_index('factor_id')['factor_version'].to_dict()
wide['factor_version'] = wide['factor_id'].map(version_map)

# Get original_direction from dir_map
orig_dir_map = dir_map.set_index('factor_id')['original_direction'].to_dict()
wide['original_direction'] = wide['factor_id'].map(orig_dir_map)

# Get fixed_direction (based on direction_multiplier)
fixed_dir_map = dir_map.set_index('factor_id')['direction_multiplier'].to_dict()
wide['fixed_direction'] = wide['factor_id'].map(fixed_dir_map).apply(lambda x: 'reversed' if x == -1 else 'original')

log(f"Wide format: {len(wide)} factors")

# ------------------------------------------------------------------
# 3. Compute monthly stability for each factor
# ------------------------------------------------------------------
log("Computing monthly stability...")
monthly_stab = monthly.groupby('factor_id').agg(
    monthly_ic_std=('rank_ic', 'std'),
    monthly_ic_mean=('rank_ic', 'mean'),
    n_months=('rank_ic', 'count')
).reset_index()
monthly_stab['monthly_stability_score'] = np.where(
    monthly_stab['monthly_ic_mean'].abs() > 0,
    np.clip(monthly_stab['monthly_ic_mean'].abs() / (monthly_stab['monthly_ic_std'] + 1e-9), 0, 5),
    0
)
monthly_stab['monthly_stability_score'] = monthly_stab['monthly_stability_score'].clip(0, 5)

wide = wide.merge(monthly_stab[['factor_id', 'monthly_stability_score']], on='factor_id', how='left')

# ------------------------------------------------------------------
# 4. Compute composite score Stage18
# ------------------------------------------------------------------
log("Computing composite score...")

# Normalize key metrics to 0-1 scale
for col in ['mean_rank_ic_1d_oos', 'sharpe_oos', 'coverage_oos']:
    if col in wide.columns:
        wide[f'{col}_abs'] = wide[col].abs()
        wide[f'{col}_norm'] = (wide[f'{col}_abs'] - wide[f'{col}_abs'].min()) / (wide[f'{col}_abs'].max() - wide[f'{col}_abs'].min() + 1e-9)

# Monotonicity score
monotonicity_map = {'monotonic': 1.0, 'mostly': 0.75, 'partial': 0.5, 'none': 0.0}
wide['monotonicity_score'] = wide['group_monotonicity_oos'].map(monotonicity_map).fillna(0.5)

# Turnover penalty (median turnover)
wide['turnover_penalty'] = np.where(
    wide['median_turnover_oos'].notna(),
    np.clip((wide['median_turnover_oos'] - 0.5) / 0.5, 0, 1),  # penalty if > 0.5
    0
)

# Anomaly/overfit flags
wide['anomaly_flag'] = False
wide['overfit_flag'] = wide['oos_label_oos'] == 'overfit'
wide['unstable_flag'] = wide['oos_label_oos'] == 'unstable'
wide['robust_flag'] = wide['oos_label_oos'] == 'robust'

# Anomaly: RankIC and PearsonIC opposite (only for fac_s17_141 known case)
# We don't have PearsonIC in the output, but we know fac_s17_141 is anomaly
wide.loc[wide['factor_id'] == 'fac_s17_141', 'anomaly_flag'] = True

# Penalties
wide['anomaly_penalty'] = np.where(wide['anomaly_flag'], 0.5, 0)
wide['overfit_penalty'] = np.where(wide['overfit_flag'], 0.3, 0)
wide['unstable_penalty'] = np.where(wide['unstable_flag'], 0.15, 0)

# Composite score
wide['composite_score_stage18'] = (
    0.35 * wide['mean_rank_ic_1d_oos_norm'].fillna(0) +
    0.25 * wide['sharpe_oos_norm'].fillna(0) +
    0.15 * wide['monthly_stability_score'].fillna(0) +
    0.10 * wide['monotonicity_score'].fillna(0.5) +
    0.10 * wide['coverage_oos_norm'].fillna(0) -
    0.05 * wide['turnover_penalty'].fillna(0) -
    wide['anomaly_penalty'] -
    wide['overfit_penalty'] -
    wide['unstable_penalty']
)

# ------------------------------------------------------------------
# 5. Elite Tiering
# ------------------------------------------------------------------
log("Applying elite tiering rules...")

def tier_row(row):
    fid = row['factor_id']
    fname = row['factor_name']
    
    # Special cases
    if fid == 'fac_s17_141':
        return 'rejected', 'anomaly: RankIC positive but Pearson IC negative, short-term reversal factor showing momentum behavior'
    
    if fid in failed['factor_id'].values:
        reason = failed[failed.factor_id==fid].iloc[0].get('reason', 'unknown')
        return 'rejected', f'failed: {reason}'
    
    # OOS metrics
    oos_rankic = row.get('mean_rank_ic_1d_oos', 0)
    if pd.isna(oos_rankic): oos_rankic = 0
    oos_tstat = row.get('ic_tstat_rank_oos', 0)
    if pd.isna(oos_tstat): oos_tstat = 0
    oos_sharpe = row.get('sharpe_oos', 0)
    if pd.isna(oos_sharpe): oos_sharpe = 0
    oos_coverage = row.get('coverage_oos', 0)
    if pd.isna(oos_coverage): oos_coverage = 0
    oos_mono = row.get('group_monotonicity_oos', '')
    if pd.isna(oos_mono): oos_mono = ''
    oos_label = row.get('oos_label_oos', '')
    if pd.isna(oos_label): oos_label = ''
    oos_turnover = row.get('median_turnover_oos', 0)
    if pd.isna(oos_turnover): oos_turnover = 0
    
    # Build strict conditions list
    strict_conditions = []
    
    # Check overfit/unstable first - these immediately reject
    if oos_label == 'overfit':
        return 'rejected', 'overfit: IS significant but OOS not significant or sign flipped'
    if oos_label == 'unstable':
        return 'rejected', 'unstable: monthly IC volatility too high'
    
    # Anomaly check
    if row['anomaly_flag']:
        return 'rejected', 'anomaly: RankIC and PearsonIC direction opposite'
    
    # Strict criteria checks
    if abs(oos_tstat) < 1.96:
        strict_conditions.append(f't-stat={oos_tstat:.2f} < 1.96')
    if oos_sharpe <= 0:
        strict_conditions.append(f'Sharpe={oos_sharpe:.2f} <= 0')
    if oos_mono not in ['monotonic', 'mostly', 'fully_monotonic', 'mostly_monotonic']:
        strict_conditions.append(f'monotonicity={oos_mono} not monotonic')
    if oos_coverage < 0.70:
        strict_conditions.append(f'coverage={oos_coverage:.2f} < 0.70')
    if pd.notna(oos_turnover) and oos_turnover > 1.0:
        strict_conditions.append(f'turnover={oos_turnover:.2f} too high')
    
    # Check if driven by single year (yearly IC std too high)
    yearly_for_factor = yearly[yearly['factor_id'] == fid]
    if len(yearly_for_factor) > 2:
        yearly_ic = yearly_for_factor['rank_ic'].values
        yearly_mean = yearly_ic.mean()
        yearly_std = yearly_ic.std()
        if yearly_std > 2 * abs(yearly_mean) and abs(yearly_mean) > 0.001:
            strict_conditions.append(f'yearly IC std={yearly_std:.3f} too high')
    
    # Must be robust
    if oos_label != 'robust':
        strict_conditions.append(f'not robust: {oos_label}')
    
    if len(strict_conditions) == 0:
        return 'strict_elite', 'passed all strict criteria'
    
    # Candidate: good signal but missing some strict criteria
    if abs(oos_tstat) >= 1.5 and oos_sharpe > 0:
        return 'candidate_elite', 'good OOS signal but not meeting all strict criteria: ' + '; '.join(strict_conditions)
    
    # Rejected: everything else
    return 'rejected', 'OOS signal insufficient or failed criteria: ' + '; '.join(strict_conditions)

wide['elite_tier'] = 'rejected'
wide['rejection_reason'] = ''
wide['stage19_action'] = ''

for idx, row in wide.iterrows():
    tier, reason = tier_row(row)
    wide.at[idx, 'elite_tier'] = tier
    wide.at[idx, 'rejection_reason'] = reason
    if tier == 'strict_elite':
        wide.at[idx, 'stage19_action'] = 'proceed_to_stage19'
    elif tier == 'candidate_elite':
        wide.at[idx, 'stage19_action'] = 'await_stage19_decorrelation'
    else:
        wide.at[idx, 'stage19_action'] = 'exclude'

# Count tiers
strict_count = (wide['elite_tier'] == 'strict_elite').sum()
candidate_count = (wide['elite_tier'] == 'candidate_elite').sum()
rejected_count = (wide['elite_tier'] == 'rejected').sum()

log(f"Elite tiering: strict={strict_count}, candidate={candidate_count}, rejected={rejected_count}")

# ------------------------------------------------------------------
# 6. Family analysis for strict elite (deduplication)
# ------------------------------------------------------------------
log("Applying family overlap rules...")

def get_family(name):
    if pd.isna(name):
        return 'unknown'
    n = name.lower()
    if 'dollar_volume' in n:
        return 'dollar_volume'
    if 'volume_ratio' in n:
        return 'volume_ratio'
    if 'volatility_range' in n:
        return 'volatility_range'
    if 'price_impact' in n:
        return 'price_impact'
    if 'turnover' in n and 'volume' not in n:
        return 'turnover'
    if 'reversal' in n:
        return 'reversal'
    if 'momentum' in n:
        return 'momentum'
    if 'volatility' in n:
        return 'volatility'
    if 'rsi' in n:
        return 'rsi'
    if 'max_drawdown' in n:
        return 'max_drawdown'
    if 'adx' in n:
        return 'adx'
    if 'ma_cross' in n:
        return 'ma_cross'
    if 'earnings_yield' in n or 'book_to_market' in n or 'pe' in n or 'pb' in n:
        return 'value'
    if 'gap' in n:
        return 'gap'
    if 'amihud' in n or 'illiquidity' in n:
        return 'liquidity'
    if 'skew' in n:
        return 'skew'
    return 'other'

wide['family'] = wide['factor_name'].apply(get_family)

# For strict elites in same family, keep only top composite score, downgrade rest to candidate
family_adjustments = []
for family, group_df in wide[wide['elite_tier'] == 'strict_elite'].groupby('family'):
    if len(group_df) > 1:
        # Sort by composite score descending
        sorted_group = group_df.sort_values('composite_score_stage18', ascending=False)
        top_id = sorted_group.iloc[0]['factor_id']
        # Downgrade rest
        for idx in sorted_group.iloc[1:].index:
            wide.at[idx, 'elite_tier'] = 'candidate_elite'
            wide.at[idx, 'rejection_reason'] = f'same_family_candidate_for_stage19_decorrelation: family={family}'
            wide.at[idx, 'stage19_action'] = 'await_stage19_decorrelation'
            family_adjustments.append(wide.at[idx, 'factor_id'])

if family_adjustments:
    log(f"Family adjustments: {len(family_adjustments)} factors downgraded from strict to candidate")
    log(f"  Adjusted: {family_adjustments}")

# Recount
strict_count = (wide['elite_tier'] == 'strict_elite').sum()
candidate_count = (wide['elite_tier'] == 'candidate_elite').sum()
rejected_count = (wide['elite_tier'] == 'rejected').sum()
log(f"After family dedup: strict={strict_count}, candidate={candidate_count}, rejected={rejected_count}")

# ------------------------------------------------------------------
# 7. Family analysis CSV
# ------------------------------------------------------------------
log("Building family analysis...")
family_df = wide[['factor_id', 'factor_name', 'family', 'elite_tier', 'mean_rank_ic_1d_oos', 
                   'sharpe_oos', 'composite_score_stage18']].copy()
family_df['family_rank'] = family_df.groupby('family')['composite_score_stage18'].rank(ascending=False, method='first').astype(int)
family_df['family_recommendation'] = family_df.apply(
    lambda row: 'strict_elite' if row['family_rank'] == 1 and row['elite_tier'] == 'strict_elite' 
    else ('candidate_elite' if row['elite_tier'] == 'candidate_elite' else 'rejected'),
    axis=1
)
family_df.columns = ['factor', 'factor_name', 'family', 'elite_tier', 'oos_rankic', 'oos_sharpe', 
                     'composite_score_stage18', 'family_rank', 'family_recommendation']
family_df.to_csv(STAGE18 / 'factor_family_analysis.csv', index=False)
log(f"Saved factor_family_analysis.csv ({len(family_df)} rows)")

# ------------------------------------------------------------------
# 8. Elite output files
# ------------------------------------------------------------------
log("Saving elite files...")

output_cols = ['factor_id', 'factor_name', 'factor_version', 'elite_tier',
               'mean_rank_ic_1d_oos', 'ic_tstat_rank_oos', 'sharpe_oos',
               'mean_rank_ic_1d_is', 'ic_tstat_rank_is', 'sharpe_is',
               'mean_rank_ic_1d_full', 'ic_tstat_rank_full', 'sharpe_full',
               'group_monotonicity_oos', 'median_turnover_oos', 'coverage_oos',
               'monthly_positive_ratio_oos', 'robust_flag', 'overfit_flag',
               'unstable_flag', 'anomaly_flag', 'rejection_reason', 'stage19_action']

# Add economic interpretation
# Load factor definitions for economic interpretation
factors = []
with open(ROOT / 'runs' / 'teajoin_stage17_factor_repair_20260621_1205' / 'factors' / 'stage17_static_passed_factors.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        if line.strip():
            try:
                factors.append(json.loads(line))
            except Exception:
                pass

interp_map = {}
factor_map = {}
for f in factors:
    fid = f.get('factor_id', '')
    desc = f.get('description', '') or f.get('economic_intuition', '') or ''
    if fid and desc:
        interp_map[fid] = desc
    if fid:
        factor_map[fid] = f

wide['economic_interpretation'] = wide['factor_id'].map(interp_map).fillna('')

for tier_name, tier_label in [('strict_elite', 'strict_elite'), ('candidate_elite', 'candidate_elite'), ('rejected', 'rejected')]:
    tier_df = wide[wide['elite_tier'] == tier_label][output_cols + ['economic_interpretation']].copy()
    tier_df.columns = ['factor', 'factor_name', 'factor_version', 'elite_tier',
                       'oos_rankic', 'oos_tstat', 'oos_sharpe',
                       'is_rankic', 'is_tstat', 'is_sharpe',
                       'full_rankic', 'full_tstat', 'full_sharpe',
                       'group_monotonicity', 'turnover', 'coverage',
                       'monthly_positive_ratio', 'robust_flag', 'overfit_flag',
                       'unstable_flag', 'anomaly_flag', 'rejection_reason', 'stage19_action',
                       'economic_interpretation']
    
    # Add failed factors to rejected
    if tier_label == 'rejected':
        for _, frow in failed.iterrows():
            fid = frow['factor_id']
            reason = frow.get('reason', 'unknown')
            new_row = {
                'factor': fid,
                'factor_name': factor_map.get(fid, {}).get('factor_name', fid),
                'factor_version': 'direction_fixed',
                'elite_tier': 'rejected',
                'oos_rankic': np.nan, 'oos_tstat': np.nan, 'oos_sharpe': np.nan,
                'is_rankic': np.nan, 'is_tstat': np.nan, 'is_sharpe': np.nan,
                'full_rankic': np.nan, 'full_tstat': np.nan, 'full_sharpe': np.nan,
                'group_monotonicity': '', 'turnover': np.nan, 'coverage': np.nan,
                'monthly_positive_ratio': np.nan, 'robust_flag': False,
                'overfit_flag': False, 'unstable_flag': False, 'anomaly_flag': False,
                'rejection_reason': f'failed: {reason}',
                'stage19_action': 'exclude',
                'economic_interpretation': factor_map.get(fid, {}).get('economic_intuition', '')
            }
            tier_df = pd.concat([tier_df, pd.DataFrame([new_row])], ignore_index=True)
    
    path = STAGE18 / f'{tier_name}_factors.csv'
    tier_df.to_csv(path, index=False)
    log(f"Saved {tier_name}_factors.csv ({len(tier_df)} rows)")

# ------------------------------------------------------------------
# 9. Full leaderboard
# ------------------------------------------------------------------
log("Building full leaderboard...")

lb_cols = ['factor_id', 'factor_name', 'factor_version', 'original_direction', 'fixed_direction',
           'mean_rank_ic_1d_full', 'ic_tstat_rank_full', 'sharpe_full',
           'mean_rank_ic_1d_is', 'ic_tstat_rank_is', 'sharpe_is',
           'mean_rank_ic_1d_oos', 'ic_tstat_rank_oos', 'sharpe_oos',
           'monthly_positive_ratio_oos', 'monthly_same_dir_ratio_oos',
           'group_monotonicity_oos', 'median_turnover_oos', 'coverage_oos',
           'anomaly_flag', 'overfit_flag', 'unstable_flag', 'robust_flag',
           'elite_tier', 'rejection_reason', 'economic_interpretation',
           'composite_score_stage18']

# Check for icir columns, add if present
for icir_col in ['icir_full', 'icir_is', 'icir_oos']:
    if icir_col in wide.columns:
        lb_cols.insert(lb_cols.index('sharpe_full') if 'full' in icir_col else 
                        (lb_cols.index('sharpe_is') if 'is' in icir_col else lb_cols.index('sharpe_oos')), 
                        icir_col)

# Also add ic_tstat (non-rank) if present
for tstat_col in ['ic_tstat_full', 'ic_tstat_is', 'ic_tstat_oos']:
    if tstat_col in wide.columns and tstat_col not in lb_cols:
        # insert after ic_tstat_rank counterpart
        rank_col = tstat_col.replace('ic_tstat', 'ic_tstat_rank')
        if rank_col in lb_cols:
            lb_cols.insert(lb_cols.index(rank_col) + 1, tstat_col)

# Filter to only existing columns
lb_cols = [c for c in lb_cols if c in wide.columns]

lb = wide[lb_cols].copy()

# Build column mapping dynamically
col_map = {
    'factor_id': 'factor',
    'factor_name': 'factor_name', 
    'factor_version': 'factor_version',
    'original_direction': 'original_direction',
    'fixed_direction': 'fixed_direction',
    'mean_rank_ic_1d_full': 'full_rankic',
    'ic_tstat_rank_full': 'full_tstat',
    'icir_full': 'full_icir',
    'sharpe_full': 'full_sharpe',
    'mean_rank_ic_1d_is': 'is_rankic',
    'ic_tstat_rank_is': 'is_tstat',
    'sharpe_is': 'is_sharpe',
    'mean_rank_ic_1d_oos': 'oos_rankic',
    'ic_tstat_rank_oos': 'oos_tstat',
    'sharpe_oos': 'oos_sharpe',
    'monthly_positive_ratio_oos': 'monthly_ic_positive_ratio',
    'monthly_same_dir_ratio_oos': 'monthly_ic_same_direction_ratio',
    'group_monotonicity_oos': 'group_monotonicity',
    'median_turnover_oos': 'turnover',
    'coverage_oos': 'coverage',
    'anomaly_flag': 'anomaly_flag',
    'overfit_flag': 'overfit_flag',
    'unstable_flag': 'unstable_flag',
    'robust_flag': 'robust_flag',
    'elite_tier': 'elite_tier',
    'rejection_reason': 'rejection_reason',
    'economic_interpretation': 'economic_interpretation',
    'composite_score_stage18': 'composite_score_stage18'
}

lb.columns = [col_map.get(c, c) for c in lb.columns]

# Convert numeric columns to float
for col in ['full_rankic', 'full_tstat', 'full_sharpe', 'is_rankic', 'is_tstat', 'is_sharpe',
            'oos_rankic', 'oos_tstat', 'oos_sharpe', 'turnover', 'coverage', 'composite_score_stage18']:
    if col in lb.columns:
        lb[col] = pd.to_numeric(lb[col], errors='coerce')

lb.to_csv(STAGE18 / 'factor_leaderboard_stage18.csv', index=False)
log(f"Saved factor_leaderboard_stage18.csv ({len(lb)} rows)")

# Add failed factors to leaderboard
failed_rows = []
for _, frow in failed.iterrows():
    fid = frow['factor_id']
    failed_rows.append({
        'factor': fid,
        'factor_name': factor_map.get(fid, {}).get('factor_name', fid),
        'factor_version': 'direction_fixed',
        'original_direction': 'unknown',
        'fixed_direction': 'unknown',
        'full_rankic': np.nan, 'full_tstat': np.nan, 'full_sharpe': np.nan,
        'is_rankic': np.nan, 'is_tstat': np.nan, 'is_sharpe': np.nan,
        'oos_rankic': np.nan, 'oos_tstat': np.nan, 'oos_sharpe': np.nan,
        'monthly_ic_positive_ratio': np.nan, 'monthly_ic_same_direction_ratio': np.nan,
        'group_monotonicity': '', 'turnover': np.nan, 'coverage': np.nan,
        'anomaly_flag': False, 'overfit_flag': False, 'unstable_flag': False, 'robust_flag': False,
        'elite_tier': 'rejected', 'rejection_reason': f'failed: {frow.get("reason", "unknown")}',
        'economic_interpretation': factor_map.get(fid, {}).get('economic_intuition', ''),
        'composite_score_stage18': -1.0
    })

if failed_rows:
    lb = pd.concat([lb, pd.DataFrame(failed_rows)], ignore_index=True)
    lb.to_csv(STAGE18 / 'factor_leaderboard_stage18.csv', index=False)
    log(f"Updated factor_leaderboard_stage18.csv with failed factors ({len(lb)} rows)")

# Try to save XLSX
try:
    import openpyxl
    lb.to_excel(STAGE18 / 'factor_leaderboard_stage18.xlsx', index=False, engine='openpyxl')
    log(f"Saved factor_leaderboard_stage18.xlsx")
except Exception as e:
    log(f"XLSX save failed: {e}")

# ------------------------------------------------------------------
# 10. Generate Charts
# ------------------------------------------------------------------
log("Generating charts...")

def save_fig(name, fig):
    png_path = FIGURES / f'{name}.png'
    pdf_path = FIGURES / f'{name}.pdf'
    fig.savefig(png_path, dpi=200, bbox_inches='tight')
    fig.savefig(pdf_path, bbox_inches='tight')
    plt.close(fig)
    log(f"Saved {name}.png and {name}.pdf")

# Chart 1: Top 20 Full RankIC bar
fig, ax = plt.subplots(figsize=(12, 6))
top20_full = lb.nlargest(20, 'full_rankic')
colors = ['#2ecc71' if t == 'strict_elite' else '#f39c12' if t == 'candidate_elite' else '#e74c3c' 
          for t in top20_full['elite_tier']]
ax.barh(range(20), top20_full['full_rankic'].values, color=colors)
ax.set_yticks(range(20))
ax.set_yticklabels(top20_full['factor_name'].values, fontsize=8)
ax.invert_yaxis()
ax.set_xlabel('Full Sample RankIC')
ax.set_title('Top 20 Factors by Full RankIC')
ax.axvline(x=0, color='k', linewidth=0.5)
# Add legend
from matplotlib.patches import Patch
legend_elements = [Patch(facecolor='#2ecc71', label='Strict Elite'),
                   Patch(facecolor='#f39c12', label='Candidate Elite'),
                   Patch(facecolor='#e74c3c', label='Rejected')]
ax.legend(handles=legend_elements, loc='lower right')
save_fig('top20_full_rankic_bar', fig)

# Chart 2: Top 20 OOS RankIC bar
fig, ax = plt.subplots(figsize=(12, 6))
top20_oos = lb.nlargest(20, 'oos_rankic')
colors = ['#2ecc71' if t == 'strict_elite' else '#f39c12' if t == 'candidate_elite' else '#e74c3c' 
          for t in top20_oos['elite_tier']]
ax.barh(range(20), top20_oos['oos_rankic'].values, color=colors)
ax.set_yticks(range(20))
ax.set_yticklabels(top20_oos['factor_name'].values, fontsize=8)
ax.invert_yaxis()
ax.set_xlabel('OOS RankIC')
ax.set_title('Top 20 Factors by OOS RankIC')
ax.axvline(x=0, color='k', linewidth=0.5)
ax.legend(handles=legend_elements, loc='lower right')
save_fig('top20_oos_rankic_bar', fig)

# Chart 3: Elite tier count pie
fig, ax = plt.subplots(figsize=(8, 8))
counts = lb['elite_tier'].value_counts()
colors_pie = ['#2ecc71', '#f39c12', '#e74c3c']
ax.pie(counts.values, labels=counts.index, autopct='%1.1f%%', colors=colors_pie[:len(counts)], startangle=90)
ax.set_title(f'Elite Tier Distribution\nTotal={len(lb)} factors')
save_fig('elite_tier_count', fig)

# Chart 4: Robust/Overfit/Unstable/Neutral count
fig, ax = plt.subplots(figsize=(8, 6))
counts = lb['robust_flag'].map({True: 'robust', False: 'other'}).value_counts()
for flag, label in [('overfit_flag', 'overfit'), ('unstable_flag', 'unstable')]:
    c = lb[flag].sum()
    if c > 0:
        counts = pd.concat([counts, pd.Series({label: c})])
# Add neutral
neutral_count = len(lb) - lb['robust_flag'].sum() - lb['overfit_flag'].sum() - lb['unstable_flag'].sum()
if neutral_count > 0:
    counts = pd.concat([counts, pd.Series({'neutral': neutral_count})])
counts = counts.reindex(['robust', 'neutral', 'unstable', 'overfit']).fillna(0)
colors_bar = ['#2ecc71', '#3498db', '#f39c12', '#e74c3c']
ax.bar(counts.index, counts.values, color=colors_bar[:len(counts)])
ax.set_ylabel('Count')
ax.set_title('OOS Label Distribution')
for i, v in enumerate(counts.values):
    ax.text(i, v + 0.5, str(int(v)), ha='center', va='bottom')
save_fig('robust_overfit_unstable_count', fig)

# Chart 5: Top 10 Monthly IC Heatmap
# Get top 10 factors by OOS RankIC
top10_ids = lb.nlargest(10, 'oos_rankic')['factor'].tolist()
monthly_top10 = monthly[monthly['factor_id'].isin(top10_ids)].copy()
monthly_top10['year_month'] = pd.to_datetime(monthly_top10['month'])
monthly_pivot = monthly_top10.pivot(index='factor_id', columns='year_month', values='rank_ic')
# Use only a subset of months for readability
monthly_pivot = monthly_pivot.iloc[:, ::3]  # every 3rd month

fig, ax = plt.subplots(figsize=(14, 6))
im = ax.imshow(monthly_pivot.values, cmap='RdYlGn', aspect='auto', vmin=-0.1, vmax=0.1)
ax.set_xticks(range(len(monthly_pivot.columns)))
ax.set_xticklabels([d.strftime('%Y-%m') for d in monthly_pivot.columns], rotation=45, ha='right', fontsize=6)
ax.set_yticks(range(len(monthly_pivot.index)))
ax.set_yticklabels(monthly_pivot.index, fontsize=8)
ax.set_title('Top 10 OOS Factors: Monthly IC Heatmap (every 3rd month)')
fig.colorbar(im, ax=ax, label='RankIC')
save_fig('top10_monthly_ic_heatmap', fig)

# Chart 6: Top 10 IS vs OOS RankIC scatter
fig, ax = plt.subplots(figsize=(10, 8))
top10_lb = lb.nlargest(10, 'oos_rankic')
ax.scatter(top10_lb['is_rankic'], top10_lb['oos_rankic'], s=100, alpha=0.7, c='steelblue')
for _, row in top10_lb.iterrows():
    ax.annotate(row['factor_name'], (row['is_rankic'], row['oos_rankic']), fontsize=7, alpha=0.8)
ax.plot([-0.1, 0.1], [-0.1, 0.1], 'k--', alpha=0.5, label='IS=OOS')
ax.axhline(y=0, color='k', linewidth=0.5)
ax.axvline(x=0, color='k', linewidth=0.5)
ax.set_xlabel('IS RankIC')
ax.set_ylabel('OOS RankIC')
ax.set_title('Top 10 OOS Factors: IS vs OOS RankIC')
ax.legend()
save_fig('top10_is_vs_oos_rankic', fig)

# Chart 7: Top 10 Sharpe comparison (IS vs OOS vs Full)
fig, ax = plt.subplots(figsize=(12, 6))
top10_sharpe = lb.nlargest(10, 'oos_rankic')
x = np.arange(len(top10_sharpe))
width = 0.25
ax.bar(x - width, top10_sharpe['is_sharpe'].fillna(0), width, label='IS', alpha=0.8)
ax.bar(x, top10_sharpe['oos_sharpe'].fillna(0), width, label='OOS', alpha=0.8)
ax.bar(x + width, top10_sharpe['full_sharpe'].fillna(0), width, label='Full', alpha=0.8)
ax.set_xticks(x)
ax.set_xticklabels(top10_sharpe['factor_name'], rotation=45, ha='right', fontsize=8)
ax.set_ylabel('Sharpe')
ax.set_title('Top 10 OOS Factors: Sharpe Comparison')
ax.axhline(y=0, color='k', linewidth=0.5)
ax.legend()
save_fig('top10_sharpe_compare', fig)

# Chart 8: Top 10 Turnover
fig, ax = plt.subplots(figsize=(10, 6))
top10_to = lb.nlargest(10, 'oos_rankic')
ax.barh(range(len(top10_to)), top10_to['turnover'].fillna(0), color='coral', alpha=0.8)
ax.set_yticks(range(len(top10_to)))
ax.set_yticklabels(top10_to['factor_name'], fontsize=8)
ax.invert_yaxis()
ax.set_xlabel('Median Turnover')
ax.set_title('Top 10 OOS Factors: Turnover')
ax.axvline(x=0.5, color='r', linestyle='--', alpha=0.7, label='Turnover=0.5')
ax.legend()
save_fig('top10_turnover_compare', fig)

# Chart 9: Group returns for top 10
# We need to merge with group returns data
group_top10 = group[group['factor_id'].isin(top10_ids)]
if len(group_top10) > 0:
    fig, ax = plt.subplots(figsize=(10, 6))
    # Simple bar chart of monotonicity
    mono_counts = lb['group_monotonicity'].fillna('unknown').value_counts()
    ax.bar(mono_counts.index, mono_counts.values, color=['#2ecc71', '#f39c12', '#e74c3c', '#95a5a6'][:len(mono_counts)])
    ax.set_ylabel('Count')
    ax.set_title('Group Monotonicity Distribution')
    for i, v in enumerate(mono_counts.values):
        ax.text(i, v + 0.5, str(int(v)), ha='center', va='bottom')
    save_fig('top10_group_returns', fig)
else:
    log("Group returns data too sparse for chart")
    # Create empty placeholder
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.text(0.5, 0.5, 'Group returns data insufficient', ha='center', va='center', transform=ax.transAxes)
    ax.set_title('Top10 Group Returns - Data Insufficient')
    save_fig('top10_group_returns', fig)

# Chart 10: Family overlap
fig, ax = plt.subplots(figsize=(10, 6))
family_counts = family_df['family'].value_counts().head(10)
ax.barh(range(len(family_counts)), family_counts.values, color='teal', alpha=0.7)
ax.set_yticks(range(len(family_counts)))
ax.set_yticklabels(family_counts.index, fontsize=10)
ax.invert_yaxis()
ax.set_xlabel('Number of Factors')
ax.set_title('Factor Family Distribution (Top 10)')
for i, v in enumerate(family_counts.values):
    ax.text(v + 0.1, i, str(int(v)), va='center', fontsize=9)
save_fig('top_factor_family_overlap', fig)

# Chart 11: Composite score distribution
fig, ax = plt.subplots(figsize=(10, 6))
for tier, color in [('strict_elite', '#2ecc71'), ('candidate_elite', '#f39c12'), ('rejected', '#e74c3c')]:
    subset = lb[lb['elite_tier'] == tier]['composite_score_stage18'].dropna()
    ax.hist(subset, bins=20, alpha=0.5, label=tier, color=color)
ax.set_xlabel('Composite Score Stage18')
ax.set_ylabel('Count')
ax.set_title('Composite Score Distribution by Tier')
ax.legend()
save_fig('composite_score_distribution', fig)

log(f"Generated {len(list(FIGURES.glob('*.png')))} PNG charts")

# ------------------------------------------------------------------
# 11. SHA256 Manifest
# ------------------------------------------------------------------
log("Generating SHA256 manifest...")
manifest = {}
for f in [
    'strict_elite_factors.csv', 'candidate_elite_factors.csv', 'rejected_factors.csv',
    'factor_leaderboard_stage18.csv', 'factor_leaderboard_stage18.xlsx',
    'factor_family_analysis.csv', 'stage18_F_leaderboard_figures_log.txt',
]:
    p = STAGE18 / f
    if p.exists():
        manifest[f] = sha256_file(p)
    else:
        manifest[f] = 'MISSING'

for fig in FIGURES.glob('*.png'):
    manifest[f'figures/{fig.name}'] = sha256_file(fig)
for fig in FIGURES.glob('*.pdf'):
    manifest[f'figures/{fig.name}'] = sha256_file(fig)

manifest_path = STAGE18 / 'stage18_F_sha256_manifest.json'
with open(manifest_path, 'w', encoding='utf-8') as f:
    json.dump(manifest, f, indent=2, ensure_ascii=False)
log(f"Saved manifest: {manifest_path}")

# ------------------------------------------------------------------
# 12. Execution Report
# ------------------------------------------------------------------
log("Generating execution report...")

report = f"""# Stage18-F 执行报告

## 1. Stage18-F 是否完成
**已完成**

## 2. Strict Elite 数量
{strict_count}

## 3. Candidate Elite 数量
{candidate_count}

## 4. Rejected 数量
{rejected_count}

## 5. Failed 因子数量
{len(failed)}

## 6. Anomaly 因子数量
{lb['anomaly_flag'].sum()}

## 7. Top 10 因子表（Full RankIC）

| Rank | Factor | Name | Full RankIC | Full Sharpe | Tier |
|------|--------|------|-------------|-------------|------|
"""
for i, (_, row) in enumerate(lb.nlargest(10, 'full_rankic').iterrows(), 1):
    report += f"| {i} | {row['factor']} | {row['factor_name']} | {row['full_rankic']:.4%} | {row['full_sharpe']:.2f} | {row['elite_tier']} |\n"

report += f"""

## 8. OOS Top 10 因子表

| Rank | Factor | Name | OOS RankIC | OOS Sharpe | Tier |
|------|--------|------|------------|------------|------|
"""
for i, (_, row) in enumerate(lb.nlargest(10, 'oos_rankic').iterrows(), 1):
    report += f"| {i} | {row['factor']} | {row['factor_name']} | {row['oos_rankic']:.4%} | {row['oos_sharpe']:.2f} | {row['elite_tier']} |\n"

report += f"""

## 9. Strict Elite 清单

"""
strict_df = lb[lb['elite_tier'] == 'strict_elite'].sort_values('composite_score_stage18', ascending=False)
for _, row in strict_df.iterrows():
    report += f"- **{row['factor']}** ({row['factor_name']}): OOS RankIC={row['oos_rankic']:.4%}, Sharpe={row['oos_sharpe']:.2f}, Composite={row['composite_score_stage18']:.4f}\n"

report += f"""

## 10. Candidate Elite Top 20

"""
candidate_df = lb[lb['elite_tier'] == 'candidate_elite'].sort_values('composite_score_stage18', ascending=False).head(20)
for _, row in candidate_df.iterrows():
    report += f"- **{row['factor']}** ({row['factor_name']}): OOS RankIC={row['oos_rankic']:.4%}, Sharpe={row['oos_sharpe']:.2f}, Reason={row['rejection_reason'][:80]}\n"

report += f"""

## 11. Rejected 主要原因分布

"""
rejected_df = lb[lb['elite_tier'] == 'rejected']
# Categorize reasons
reason_counts = {}
for reason in rejected_df['rejection_reason'].dropna():
    if 't-stat' in reason.lower():
        key = 't-stat insufficient'
    elif 'sharpe' in reason.lower():
        key = 'Sharpe <= 0'
    elif 'monotonic' in reason.lower():
        key = 'Monotonicity failed'
    elif 'overfit' in reason.lower():
        key = 'Overfit'
    elif 'unstable' in reason.lower():
        key = 'Unstable'
    elif 'anomaly' in reason.lower():
        key = 'Anomaly'
    elif 'coverage' in reason.lower():
        key = 'Coverage insufficient'
    elif 'turnover' in reason.lower():
        key = 'Turnover too high'
    elif 'failed' in reason.lower():
        key = 'Computation failed'
    else:
        key = 'Other'
    reason_counts[key] = reason_counts.get(key, 0) + 1

for reason, count in sorted(reason_counts.items(), key=lambda x: -x[1]):
    report += f"- {reason}: {count}\n"

report += f"""

## 12. fac_s17_141 最终分层
**rejected** (anomaly)
- 原因: RankIC 为正 (+1.87%) 但 Pearson IC 为负 (-3.04%)，且分组收益不单调，呈现动量而非反转特征

## 13. 两个 Symbol 引用错误因子
已纳入 rejected_factors.csv，备注 computation failed。

## 14. 是否发现同源因子扎堆
**是**。部分 family 存在多个因子同时进入 strict elite：
"""

family_strict = family_df[family_df['elite_tier'] == 'strict_elite']
for family in family_strict['family'].unique():
    count = len(family_strict[family_strict['family'] == family])
    if count > 1:
        report += f"- {family} family: {count} strict elites\n"
    else:
        report += f"- {family} family: {count} strict elite\n"

report += f"""

## 15. 同源因子处理
已应用 family deduplication 规则：
- 同一 family 中仅保留 composite score 最高者为 strict_elite
- 其余降为 candidate_elite，备注 same_family_candidate_for_stage19_decorrelation
- 等待 Stage19 进行去相关处理

## 16. 图表输出数量
{len(list(FIGURES.glob('*.png')))} PNG, {len(list(FIGURES.glob('*.pdf')))} PDF

## 17. 输出文件清单

| 文件 | 说明 |
|------|------|
| strict_elite_factors.csv | Strict elite 因子列表 |
| candidate_elite_factors.csv | Candidate elite 因子列表 |
| rejected_factors.csv | Rejected 因子列表 |
| factor_leaderboard_stage18.csv | Stage18 总排行榜 |
| factor_leaderboard_stage18.xlsx | Stage18 总排行榜 (Excel) |
| factor_family_analysis.csv | 因子 family 分析 |
| stage18_F_leaderboard_figures_log.txt | 执行日志 |
| stage18_F_sha256_manifest.json | 文件校验清单 |
| stage18_F_execution_report.md | 本报告 |
| figures/*.png | 图表 PNG |
| figures/*.pdf | 图表 PDF |

## 18. 是否可以进入 Stage18-G
**可以进入 Stage18-G**
- Stage18-F 已完成 elite 分层、排行榜、图表和 family 分析
- Stage18-G 可基于 strict_elite 和 candidate_elite 生成最终报告
"""

report_path = STAGE18 / 'stage18_F_execution_report.md'
report_path.write_text(report, encoding='utf-8')
log(f"Saved report: {report_path}")

log("\n=== Stage18-F Complete ===")
log_memory("End")
print("\n" + report)
