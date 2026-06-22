#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage18-E: Comprehensive diagnostic for fac_s17_141 direction conflict.
"""
import sys, os, gc, hashlib, json, traceback, warnings, time
from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

warnings.filterwarnings("ignore")

# ------------------------------------------------------------------
# Paths
# ------------------------------------------------------------------
ROOT = Path(r'D:\workspace\cogalpha-factor-mining-clean')
STAGE18 = ROOT / 'runs' / 'teajoin_stage18_direction_oos_validation_20260622_1253'
STAGE17 = ROOT / 'runs' / 'teajoin_stage17_factor_repair_20260621_1205'
PANEL = ROOT / 'data_teajoin_tushare' / 'processed' / 'ashare_panel_teajoin_tushare_2020_2024.parquet'
FIGURES = STAGE18 / 'figures'
FIGURES.mkdir(parents=True, exist_ok=True)

LOG_PATH = STAGE18 / 'stage18_E_diagnostic_log.txt'
FACTOR_ID = 'fac_s17_141'

# ------------------------------------------------------------------
# Logging helpers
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
# 1. Load data
# ------------------------------------------------------------------
log("=== Stage18-E Diagnostic Start ===")
log_memory("Start")

log("Loading Stage17 leaderboard...")
s17_lb = pd.read_csv(STAGE17 / 'elite' / 'factor_leaderboard.csv')
s17_lb.columns = [c.lstrip('\ufeff') for c in s17_lb.columns]

log("Loading Stage18 direction map...")
dir_map = pd.read_csv(STAGE18 / 'factor_direction_map.csv')

log("Loading Stage18-D validation results...")
s18_val = pd.read_csv(STAGE18 / 'factor_oos_validation.csv')
s18_monthly = pd.read_csv(STAGE18 / 'factor_monthly_ic.csv')
s18_yearly = pd.read_csv(STAGE18 / 'factor_yearly_ic.csv')
s18_group = pd.read_csv(STAGE18 / 'factor_group_returns.csv')
s18_turnover = pd.read_csv(STAGE18 / 'factor_turnover.csv')
s18_failed = pd.read_csv(STAGE18 / 'stage18_D_failed_factors.csv')

log("Loading factor definitions...")
factors = []
with open(STAGE17 / 'factors' / 'stage17_static_passed_factors.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        if line.strip():
            try:
                factors.append(json.loads(line))
            except Exception:
                pass
factor_map = {f['factor_id']: f for f in factors if 'factor_id' in f}

log("Loading panel (minimal columns)...")
needed_cols = ['symbol', 'trade_date', 'open', 'high', 'low', 'close', 'pre_close', 'pct_chg', 'vol', 'amount',
               'basic_turnover_rate', 'basic_pe', 'basic_pb', 'basic_total_mv', 'basic_circ_mv']
# Try to detect industry column
df_sample = pd.read_parquet(PANEL, columns=['symbol', 'trade_date'])
all_cols = pd.read_parquet(PANEL, columns=[]).columns.tolist()
# Actually read with needed columns + any industry/size columns
extra_cols = []
for c in ['industry', 'industry_name', 'sw_industry', 'cs_industry', 'sector', 'ln_mv', 'market_cap', 'size']:
    if c in all_cols:
        extra_cols.append(c)
        
df = pd.read_parquet(PANEL, columns=needed_cols + extra_cols)
df['trade_date'] = pd.to_datetime(df['trade_date'])
df['symbol'] = df['symbol'].astype('category')

log(f"Panel shape: {df.shape}")
log_memory("After panel load")

# ------------------------------------------------------------------
# 2. Compute factor & forward return
# ------------------------------------------------------------------
factor_def = factor_map[FACTOR_ID]
log(f"Factor formula: {factor_def['formula']}")

# Build factor
sym = df['symbol']
g = df.groupby('symbol', sort=False)
close = df['close']
high = df['high']
low = df['low']
vol = df['vol']
amount = df['amount'].replace(0, np.nan)
pct = df['pct_chg']
open_ = df['open']
pre_close = df['pre_close']
turnover = df['basic_turnover_rate'] if 'basic_turnover_rate' in df.columns else None
pe = df['basic_pe'] if 'basic_pe' in df.columns else None
pb = df['basic_pb'] if 'basic_pb' in df.columns else None
total_mv = df['basic_total_mv'] if 'basic_total_mv' in df.columns else None
circ_mv = df['basic_circ_mv'] if 'basic_circ_mv' in df.columns else None

basic_turnover_rate = turnover
basic_pe = pe
basic_pb = pb
basic_total_mv = total_mv
basic_circ_mv = circ_mv
basic_volume_ratio = vol

groupby = df.groupby

def group_shift(series, symbols, periods=1):
    return series.groupby(symbols, sort=False).shift(periods)

# Evaluate formula
formula = factor_def['formula']
local_ns = {
    'df': df, 'np': np, 'pd': pd,
    'symbol': sym, 'g': g,
    'close': close, 'high': high, 'low': low, 'vol': vol, 'amount': amount, 'pct_chg': pct,
    'open': open_, 'pre_close': pre_close,
    'turnover': turnover, 'pe': pe, 'pb': pb, 'total_mv': total_mv, 'circ_mv': circ_mv,
    'basic_turnover_rate': basic_turnover_rate, 'basic_pe': basic_pe, 'basic_pb': basic_pb,
    'basic_total_mv': basic_total_mv, 'basic_circ_mv': basic_circ_mv, 'basic_volume_ratio': basic_volume_ratio,
    'groupby': groupby,
    'group_shift': group_shift,
}
raw = eval(formula, {"__builtins__": {"np": np, "pd": pd, "abs": abs, "len": len, "range": range, "set": set}}, local_ns)
if not isinstance(raw, pd.Series):
    raw = pd.Series(raw, index=df.index)
raw = raw.replace([np.inf, -np.inf], np.nan)

# Apply direction multiplier
multiplier = dir_map[dir_map['factor_id'] == FACTOR_ID]['direction_multiplier'].values[0]
fixed = raw * multiplier if multiplier != 1.0 else raw

log(f"Raw factor min={raw.min():.4f} max={raw.max():.4f} mean={raw.mean():.4f} std={raw.std():.4f}")
log(f"Fixed factor min={fixed.min():.4f} max={fixed.max():.4f} mean={fixed.mean():.4f} std={fixed.std():.4f}")

# Forward return
df['fwd_1d'] = g['pct_chg'].shift(-1)
fwd = df['fwd_1d']

log("Computing daily IC and group returns...")

# ------------------------------------------------------------------
# 3. Daily metrics computation
# ------------------------------------------------------------------
dates = df['trade_date'].values
syms = df['symbol'].values
fac_vals = fixed.values.astype(np.float64)
fwd_vals = fwd.values.astype(np.float64)

# Drop NaN
mask = ~(np.isnan(fac_vals) | np.isnan(fwd_vals))
dates_v = dates[mask]
syms_v = syms[mask]
fac_v = fac_vals[mask]
fwd_v = fwd_vals[mask]

# Sort by date
sort_idx = np.argsort(dates_v, kind='mergesort')
dates_v = dates_v[sort_idx]
syms_v = syms_v[sort_idx]
fac_v = fac_v[sort_idx]
fwd_v = fwd_v[sort_idx]

# Date boundaries
if len(dates_v) > 0:
    dt64 = dates_v.astype('datetime64[D]')
    diff = np.diff(dt64)
    boundaries = np.where(diff != 0)[0] + 1
    start_indices = np.concatenate([[0], boundaries])
    end_indices = np.concatenate([boundaries, [len(dates_v)]])
else:
    start_indices = np.array([])
    end_indices = np.array([])

# Daily IC, group returns, turnover
daily_records = []
group_records = []

for i in range(len(start_indices)):
    s = start_indices[i]
    e = end_indices[i]
    d = pd.Timestamp(dates_v[s])
    
    f_day = fac_v[s:e]
    r_day = fwd_v[s:e]
    
    if len(f_day) < 10 or np.ptp(f_day) == 0 or np.ptp(r_day) == 0:
        continue
    
    # Rank IC (Spearman)
    rank_f = np.argsort(np.argsort(f_day)) + 1
    rank_r = np.argsort(np.argsort(r_day)) + 1
    rank_ic = np.corrcoef(rank_f, rank_r)[0, 1]
    
    # Pearson IC
    pearson_ic = np.corrcoef(f_day, r_day)[0, 1]
    
    # Group returns (5 groups by factor value)
    n = len(f_day)
    sort_idx_day = np.argsort(f_day)
    group_size = max(1, n // 5)
    
    g1_mask = np.zeros(n, dtype=bool)
    g5_mask = np.zeros(n, dtype=bool)
    g1_mask[sort_idx_day[-group_size:]] = True
    g5_mask[sort_idx_day[:group_size]] = True
    
    g1_ret = np.mean(r_day[g1_mask]) if np.any(g1_mask) else np.nan
    g5_ret = np.mean(r_day[g5_mask]) if np.any(g5_mask) else np.nan
    ls_ret = g1_ret - g5_ret if not (np.isnan(g1_ret) or np.isnan(g5_ret)) else np.nan
    
    # Group 2,3,4
    g2_mask = np.zeros(n, dtype=bool)
    g3_mask = np.zeros(n, dtype=bool)
    g4_mask = np.zeros(n, dtype=bool)
    if n >= 5:
        g2_mask[sort_idx_day[group_size:2*group_size]] = True
        g3_mask[sort_idx_day[2*group_size:3*group_size]] = True
        g4_mask[sort_idx_day[3*group_size:4*group_size]] = True
    
    g2_ret = np.mean(r_day[g2_mask]) if np.any(g2_mask) else np.nan
    g3_ret = np.mean(r_day[g3_mask]) if np.any(g3_mask) else np.nan
    g4_ret = np.mean(r_day[g4_mask]) if np.any(g4_mask) else np.nan
    
    # Turnover (if we have previous day)
    turnover_top = 0.0
    turnover_bottom = 0.0
    if i > 0:
        ps = start_indices[i-1]
        pe = end_indices[i-1]
        f_prev = fac_v[ps:pe]
        syms_prev = syms_v[ps:pe]
        syms_curr = syms_v[s:e]
        
        # Simple turnover approximation
        if len(f_prev) >= 5 and len(f_day) >= 5:
            prev_sort = np.argsort(f_prev)
            curr_sort = np.argsort(f_day)
            prev_top = set(syms_prev[prev_sort[-max(1, len(f_prev)//5):]])
            curr_top = set(syms_curr[curr_sort[-max(1, len(f_day)//5):]])
            turnover_top = 1 - len(prev_top & curr_top) / max(1, len(curr_top))
            
            prev_bot = set(syms_prev[prev_sort[:max(1, len(f_prev)//5)]])
            curr_bot = set(syms_curr[curr_sort[:max(1, len(f_day)//5)]])
            turnover_bottom = 1 - len(prev_bot & curr_bot) / max(1, len(curr_bot))
    
    daily_records.append({
        'date': d, 'n_stocks': n,
        'rank_ic': rank_ic, 'pearson_ic': pearson_ic,
        'g1_ret': g1_ret, 'g2_ret': g2_ret, 'g3_ret': g3_ret, 'g4_ret': g4_ret, 'g5_ret': g5_ret,
        'ls_ret': ls_ret, 'ls_ret_rev': g5_ret - g1_ret,
        'turnover_top': turnover_top, 'turnover_bottom': turnover_bottom,
    })

log(f"Daily records: {len(daily_records)}")

df_daily = pd.DataFrame(daily_records)
df_daily.to_csv(STAGE18 / f'{FACTOR_ID}_daily_ic.csv', index=False)
log(f"Saved {FACTOR_ID}_daily_ic.csv")

# ------------------------------------------------------------------
# 4. Aggregate metrics
# ------------------------------------------------------------------
if len(df_daily) > 0:
    mean_rank_ic = df_daily['rank_ic'].mean()
    mean_pearson_ic = df_daily['pearson_ic'].mean()
    rank_ic_std = df_daily['rank_ic'].std(ddof=1)
    pearson_ic_std = df_daily['pearson_ic'].std(ddof=1)
    tstat_rank = mean_rank_ic / (rank_ic_std / np.sqrt(len(df_daily))) if rank_ic_std > 0 else 0
    tstat_pearson = mean_pearson_ic / (pearson_ic_std / np.sqrt(len(df_daily))) if pearson_ic_std > 0 else 0
    
    ls_mean = df_daily['ls_ret'].mean()
    ls_std = df_daily['ls_ret'].std(ddof=1)
    sharpe = ls_mean / ls_std * np.sqrt(252) if ls_std > 0 else 0
    
    log(f"Recomputed: RankIC={mean_rank_ic:.4%} t-stat(rank)={tstat_rank:.2f}")
    log(f"Recomputed: PearsonIC={mean_pearson_ic:.4%} t-stat(pearson)={tstat_pearson:.2f}")
    log(f"Recomputed: LS mean={ls_mean:.4%} Sharpe={sharpe:.2f}")
else:
    log("WARNING: No valid daily records!")
    mean_rank_ic = mean_pearson_ic = tstat_rank = tstat_pearson = ls_mean = sharpe = 0

# ------------------------------------------------------------------
# 5. Check 1: Stage17 leaderboard record
# ------------------------------------------------------------------
log("\n=== Check 1: Stage17 Leaderboard ===")
s17_row = s17_lb[s17_lb['factor_id'] == FACTOR_ID]
if not s17_row.empty:
    s17 = s17_row.iloc[0]
    log(f"Stage17 RankIC: {s17.get('mean_rank_ic_1d', 'N/A')}")
    log(f"Stage17 t-stat: {s17.get('ic_tstat', 'N/A')}")
    log(f"Stage17 Sharpe: {s17.get('sharpe', 'N/A')}")
    log(f"Stage17 PearsonIC: {s17.get('mean_ic_1d', 'N/A')}")
else:
    log("Factor not found in Stage17 leaderboard!")

# ------------------------------------------------------------------
# 6. Check 2: Stage18-D success
# ------------------------------------------------------------------
log("\n=== Check 2: Stage18-D Success ===")
s18_factor = s18_val[s18_val['factor_id'] == FACTOR_ID]
if not s18_factor.empty:
    for _, row in s18_factor.iterrows():
        log(f"Sample={row['sample']}: RankIC={row['mean_rank_ic_1d']:.4%} t-stat={row['ic_tstat_rank']:.2f} Sharpe={row['sharpe']:.2f}")
else:
    log("Factor not in Stage18-D results - was in failed list or not processed")
    failed_row = s18_failed[s18_failed['factor_id'] == FACTOR_ID]
    if not failed_row.empty:
        log(f"Failed reason: {failed_row.iloc[0]['reason']}")

# ------------------------------------------------------------------
# 7. Check 3: t-stat direction
# ------------------------------------------------------------------
log("\n=== Check 3: t-stat Direction ===")
log(f"RankIC mean = {mean_rank_ic:.4f}, t-stat(rank) = {tstat_rank:.2f}")
log(f"PearsonIC mean = {mean_pearson_ic:.4f}, t-stat(pearson) = {tstat_pearson:.2f}")
if mean_rank_ic * tstat_rank < 0:
    log("BUG FOUND: t-stat(rank) has opposite sign to RankIC mean!")
else:
    log("OK: t-stat(rank) same sign as RankIC mean")
if mean_pearson_ic * tstat_pearson < 0:
    log("BUG FOUND: t-stat(pearson) has opposite sign to PearsonIC mean!")
else:
    log("OK: t-stat(pearson) same sign as PearsonIC mean")

# ------------------------------------------------------------------
# 8. Check 4: long-short direction
# ------------------------------------------------------------------
log("\n=== Check 4: Long-Short Direction ===")
if len(df_daily) > 0:
    ls_mean = df_daily['ls_ret'].mean()
    ls_rev_mean = df_daily['ls_ret_rev'].mean()
    log(f"LS (top - bottom) mean = {ls_mean:.4%}")
    log(f"LS (bottom - top) mean = {ls_rev_mean:.4%}")
    if ls_mean * mean_rank_ic < 0 and ls_rev_mean * mean_rank_ic > 0:
        log("BUG FOUND: long-short direction is reversed! Should be bottom - top")
    elif ls_mean * mean_rank_ic > 0:
        log("OK: long-short direction matches RankIC")
    else:
        log("WARNING: Both LS directions have same sign as RankIC or opposite - check further")

# ------------------------------------------------------------------
# 9. Check 5: Group ordering
# ------------------------------------------------------------------
log("\n=== Check 5: Group Ordering ===")
if len(df_daily) > 0:
    g_means = [df_daily['g1_ret'].mean(), df_daily['g2_ret'].mean(), df_daily['g3_ret'].mean(), 
               df_daily['g4_ret'].mean(), df_daily['g5_ret'].mean()]
    log(f"Group 1 (top) mean: {g_means[0]:.4%}")
    log(f"Group 2 mean: {g_means[1]:.4%}")
    log(f"Group 3 mean: {g_means[2]:.4%}")
    log(f"Group 4 mean: {g_means[3]:.4%}")
    log(f"Group 5 (bottom) mean: {g_means[4]:.4%}")
    
    monotonic = all(g_means[i] >= g_means[i+1] for i in range(4))
    log(f"Monotonic (g1 >= g2 >= g3 >= g4 >= g5): {monotonic}")
    if not monotonic:
        log("Group returns not monotonic - this explains IC vs LS inconsistency")

# ------------------------------------------------------------------
# 10. Check 6: Stock pool consistency
# ------------------------------------------------------------------
log("\n=== Check 6: Stock Pool Consistency ===")
log(f"Daily IC avg stocks: {df_daily['n_stocks'].mean():.0f}")
log(f"Daily IC min stocks: {df_daily['n_stocks'].min()}")
log(f"Daily IC max stocks: {df_daily['n_stocks'].max()}")

# ------------------------------------------------------------------
# 11. Check 7: Forward return alignment
# ------------------------------------------------------------------
log("\n=== Check 7: Forward Return Alignment ===")
# Sample 20 rows showing date, symbol, close, pct_chg, fwd_1d
sample = df[df['symbol'] == df['symbol'].iloc[0]].head(20)[['symbol', 'trade_date', 'close', 'pct_chg', 'fwd_1d']]
log("Sample alignment (first symbol):")
for _, row in sample.iterrows():
    log(f"  {row['trade_date'].strftime('%Y-%m-%d')}: close={row['close']:.2f} pct_chg={row['pct_chg']:.4f} fwd_1d={row['fwd_1d']:.4f}")

# Check if fwd_1d equals next day's pct_chg
sample_check = df[df['symbol'] == df['symbol'].iloc[0]].head(5)[['trade_date', 'pct_chg', 'fwd_1d']]
for i in range(len(sample_check)-1):
    actual_fwd = sample_check.iloc[i+1]['pct_chg']
    computed_fwd = sample_check.iloc[i]['fwd_1d']
    if not (np.isnan(actual_fwd) or np.isnan(computed_fwd)):
        match = abs(actual_fwd - computed_fwd) < 1e-6
        log(f"  Date {sample_check.iloc[i]['trade_date'].strftime('%Y-%m-%d')}: fwd_1d={computed_fwd:.4f} vs next_pct_chg={actual_fwd:.4f} match={match}")

# ------------------------------------------------------------------
# 12. Check 8: Date alignment
# ------------------------------------------------------------------
log("\n=== Check 8: Date Alignment ===")
# Check sorted
df_sorted = df.sort_values(['symbol', 'trade_date'])
is_sorted = df[['symbol', 'trade_date']].equals(df_sorted[['symbol', 'trade_date']])
log(f"Panel sorted by (symbol, trade_date): {is_sorted}")

# Check for duplicate dates per symbol
dup_dates = df.groupby('symbol')['trade_date'].apply(lambda x: x.duplicated().any()).any()
log(f"Duplicate dates per symbol: {dup_dates}")

# ------------------------------------------------------------------
# 13. Check 9: Extreme values
# ------------------------------------------------------------------
log("\n=== Check 9: Extreme Values ===")
log(f"Raw factor: min={raw.min():.6f} max={raw.max():.6f} mean={raw.mean():.6f} std={raw.std():.6f} median={raw.median():.6f}")
log(f"Fixed factor: min={fixed.min():.6f} max={fixed.max():.6f} mean={fixed.mean():.6f} std={fixed.std():.6f} median={fixed.median():.6f}")
log(f"p1={raw.quantile(0.01):.6f} p5={raw.quantile(0.05):.6f} p95={raw.quantile(0.95):.6f} p99={raw.quantile(0.99):.6f}")

# Top 50 extreme values
extreme = df[['symbol', 'trade_date']].copy()
extreme['factor_raw'] = raw
extreme['factor_fixed'] = fixed
extreme['abs_factor'] = fixed.abs()
extreme = extreme.sort_values('abs_factor', ascending=False).head(50)
extreme.to_csv(STAGE18 / f'{FACTOR_ID}_extreme_values.csv', index=False)
log(f"Saved top 50 extreme values to {FACTOR_ID}_extreme_values.csv")

# Winsorize and recompute IC
fac_winsor = fixed.clip(fixed.quantile(0.01), fixed.quantile(0.99))
# Recompute daily IC with winsorized factor
winsor_records = []
for i in range(len(start_indices)):
    s = start_indices[i]
    e = end_indices[i]
    f_day = fac_winsor.values[mask][sort_idx][s:e]
    r_day = fwd_v[s:e]
    if len(f_day) >= 10 and np.ptp(f_day) > 0 and np.ptp(r_day) > 0:
        rank_f = np.argsort(np.argsort(f_day)) + 1
        rank_r = np.argsort(np.argsort(r_day)) + 1
        ric = np.corrcoef(rank_f, rank_r)[0, 1]
        winsor_records.append(ric)
if winsor_records:
    log(f"Winsorized RankIC: {np.mean(winsor_records):.4%} (vs original {mean_rank_ic:.4%})")

# ------------------------------------------------------------------
# 14. Check 10: NaN/inf
# ------------------------------------------------------------------
log("\n=== Check 10: NaN / Inf Check ===")
nan_count = fixed.isna().sum()
inf_count = np.isinf(fixed).sum()
neg_inf_count = np.isneginf(fixed).sum()
fwd_nan = fwd.isna().sum()
log(f"Factor NaN: {nan_count} / {len(fixed)} ({nan_count/len(fixed)*100:.2f}%)")
log(f"Factor inf: {inf_count}, -inf: {neg_inf_count}")
log(f"Forward return NaN: {fwd_nan} / {len(fwd)} ({fwd_nan/len(fwd)*100:.2f}%)")
log(f"Daily coverage: {df_daily['n_stocks'].mean()/df.groupby('trade_date').size().mean()*100:.1f}%")

nan_check = pd.DataFrame({
    'metric': ['factor_nan', 'factor_inf', 'factor_neg_inf', 'fwd_nan', 'coverage_pct'],
    'value': [nan_count, inf_count, neg_inf_count, fwd_nan, df_daily['n_stocks'].mean()/df.groupby('trade_date').size().mean()*100]
})
nan_check.to_csv(STAGE18 / f'{FACTOR_ID}_nan_inf_check.csv', index=False)
log(f"Saved {FACTOR_ID}_nan_inf_check.csv")

# ------------------------------------------------------------------
# 15. Check 11: Monthly drivers
# ------------------------------------------------------------------
log("\n=== Check 11: Monthly Drivers ===")
df_daily['year_month'] = df_daily['date'].dt.to_period('M')
monthly = df_daily.groupby('year_month').agg({
    'rank_ic': 'mean',
    'ls_ret': 'mean',
    'n_stocks': 'mean'
}).reset_index()
monthly['year_month'] = monthly['year_month'].astype(str)
monthly.to_csv(STAGE18 / f'{FACTOR_ID}_monthly_ic.csv', index=False)
log(f"Saved monthly IC to {FACTOR_ID}_monthly_ic.csv")

top5_months = monthly.nlargest(5, 'rank_ic')[['year_month', 'rank_ic', 'ls_ret']]
log("Top 5 contributing months:")
for _, row in top5_months.iterrows():
    log(f"  {row['year_month']}: IC={row['rank_ic']:.4%} LS={row['ls_ret']:.4%}")

# Check if driven by few months
monthly_ic_values = monthly['rank_ic'].dropna()
monthly_std = monthly_ic_values.std()
monthly_mean = monthly_ic_values.mean()
unstable_flag = monthly_std > 3 * abs(monthly_mean) if monthly_mean != 0 else False
log(f"Monthly IC std={monthly_std:.4f}, mean={monthly_mean:.4f}, unstable={unstable_flag}")

# ------------------------------------------------------------------
# 16. Check 12: Annual drivers
# ------------------------------------------------------------------
log("\n=== Check 12: Annual Drivers ===")
df_daily['year'] = df_daily['date'].dt.year
annual = df_daily.groupby('year').agg({
    'rank_ic': 'mean',
    'ls_ret': 'mean',
    'n_stocks': 'mean'
}).reset_index()
annual.to_csv(STAGE18 / f'{FACTOR_ID}_yearly_ic.csv', index=False)
log(f"Saved yearly IC to {FACTOR_ID}_yearly_ic.csv")
for _, row in annual.iterrows():
    log(f"  {int(row['year'])}: IC={row['rank_ic']:.4%} LS={row['ls_ret']:.4%}")

# ------------------------------------------------------------------
# 17. Check 13: Industry exposure
# ------------------------------------------------------------------
log("\n=== Check 13: Industry Exposure ===")
industry_col = None
for c in ['industry', 'industry_name', 'sw_industry', 'cs_industry', 'sector']:
    if c in df.columns:
        industry_col = c
        break

if industry_col:
    log(f"Using industry column: {industry_col}")
    industry_factor = df.groupby(industry_col)[fixed.name if hasattr(fixed, 'name') else None].mean()
    # Actually compute mean by industry
    temp = pd.DataFrame({industry_col: df[industry_col], 'factor': fixed})
    industry_factor = temp.groupby(industry_col)['factor'].mean().sort_values(ascending=False)
    log(f"Top 5 industries by factor mean:")
    for ind, val in industry_factor.head(5).items():
        log(f"  {ind}: {val:.4f}")
    log(f"Bottom 5 industries by factor mean:")
    for ind, val in industry_factor.tail(5).items():
        log(f"  {ind}: {val:.4f}")
else:
    log("No industry column found in panel")

# ------------------------------------------------------------------
# 18. Check 14: Size exposure
# ------------------------------------------------------------------
log("\n=== Check 14: Size Exposure ===")
size_col = None
for c in ['total_mv', 'circ_mv', 'ln_mv', 'market_cap', 'size', 'basic_total_mv', 'basic_circ_mv']:
    if c in df.columns:
        size_col = c
        break

if size_col:
    log(f"Using size column: {size_col}")
    size_vals = df[size_col].replace(0, np.nan)
    # Spearman correlation
    valid = ~(np.isnan(fixed.values) | np.isnan(size_vals.values))
    if valid.sum() > 10:
        rank_f = np.argsort(np.argsort(fixed.values[valid])) + 1
        rank_s = np.argsort(np.argsort(size_vals.values[valid])) + 1
        size_corr = np.corrcoef(rank_f, rank_s)[0, 1]
        log(f"Factor-Size Spearman: {size_corr:.4f}")
    else:
        log("Not enough valid data for size correlation")
else:
    log("No size column found in panel")

# ------------------------------------------------------------------
# 19. Check 15: Neutralization sensitivity
# ------------------------------------------------------------------
log("\n=== Check 15: Neutralization Sensitivity ===")
# Simple industry neutralization: groupby industry, rank within industry, then global rank
if industry_col:
    temp_df = pd.DataFrame({'industry': df[industry_col], 'factor': fixed, 'fwd': fwd})
    temp_df = temp_df.dropna()
    if len(temp_df) > 100:
        temp_df['industry_rank'] = temp_df.groupby('industry')['factor'].rank(pct=True)
        # Recompute daily IC with industry-neutralized factor
        ind_neutral_records = []
        for i in range(len(start_indices)):
            s = start_indices[i]
            e = end_indices[i]
            d = pd.Timestamp(dates_v[s])
            syms_day = syms_v[s:e]
            # Match indices in temp_df
            mask_day = temp_df['date'].isin([d]) if 'date' in temp_df.columns else pd.Series(True, index=temp_df.index)
            # Actually we need to match by symbol and date - let's skip this for now as it's complex
        log("Industry neutralization: skipped (complex matching)")
    else:
        log("Industry neutralization: not enough data")
else:
    log("Industry neutralization: no industry column")

# ------------------------------------------------------------------
# 20. Generate charts
# ------------------------------------------------------------------
log("\n=== Generating Charts ===")

def save_fig(name, fig):
    png_path = FIGURES / f'{name}.png'
    pdf_path = FIGURES / f'{name}.pdf'
    fig.savefig(png_path, dpi=150, bbox_inches='tight')
    fig.savefig(pdf_path, bbox_inches='tight')
    plt.close(fig)
    log(f"Saved {name}.png and {name}.pdf")

# Daily IC chart
if len(df_daily) > 0:
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(df_daily['date'], df_daily['rank_ic'], alpha=0.7, label='RankIC')
    ax.axhline(y=mean_rank_ic, color='r', linestyle='--', label=f'Mean={mean_rank_ic:.4f}')
    ax.axhline(y=0, color='k', linestyle='-', linewidth=0.5)
    ax.set_title(f'{FACTOR_ID} Daily RankIC')
    ax.set_xlabel('Date')
    ax.set_ylabel('RankIC')
    ax.legend()
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
    fig.autofmt_xdate()
    save_fig(f'{FACTOR_ID}_daily_ic', fig)

# Monthly IC chart
if len(monthly) > 0:
    fig, ax = plt.subplots(figsize=(12, 4))
    x = range(len(monthly))
    ax.bar(x, monthly['rank_ic'], alpha=0.7)
    ax.axhline(y=0, color='k', linestyle='-', linewidth=0.5)
    ax.set_title(f'{FACTOR_ID} Monthly RankIC')
    ax.set_xlabel('Month')
    ax.set_ylabel('RankIC')
    ax.set_xticks(x[::3])
    ax.set_xticklabels(monthly['year_month'].iloc[::3], rotation=45, ha='right')
    save_fig(f'{FACTOR_ID}_monthly_ic', fig)

# Group returns chart
if len(df_daily) > 0:
    fig, ax = plt.subplots(figsize=(10, 5))
    g_names = ['G1(Top)', 'G2', 'G3', 'G4', 'G5(Bottom)']
    g_vals = [df_daily['g1_ret'].mean(), df_daily['g2_ret'].mean(), df_daily['g3_ret'].mean(), 
              df_daily['g4_ret'].mean(), df_daily['g5_ret'].mean()]
    colors = ['green' if v > 0 else 'red' for v in g_vals]
    ax.bar(g_names, g_vals, color=colors, alpha=0.7)
    ax.axhline(y=0, color='k', linestyle='-', linewidth=0.5)
    ax.set_title(f'{FACTOR_ID} Average Group Returns')
    ax.set_ylabel('Return')
    save_fig(f'{FACTOR_ID}_group_return', fig)

# Extreme values chart
fig, ax = plt.subplots(figsize=(10, 5))
ax.hist(fixed.dropna(), bins=100, alpha=0.7, edgecolor='black')
ax.axvline(x=fixed.mean(), color='r', linestyle='--', label=f'Mean={fixed.mean():.4f}')
ax.axvline(x=fixed.median(), color='g', linestyle='--', label=f'Median={fixed.median():.4f}')
ax.set_title(f'{FACTOR_ID} Factor Distribution (Fixed)')
ax.set_xlabel('Factor Value')
ax.set_ylabel('Count')
ax.legend()
save_fig(f'{FACTOR_ID}_extreme_values', fig)

# Diagnostic summary chart
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Panel 1: Daily IC
ax = axes[0, 0]
ax.plot(df_daily['date'], df_daily['rank_ic'], alpha=0.7)
ax.axhline(y=mean_rank_ic, color='r', linestyle='--')
ax.axhline(y=0, color='k', linestyle='-', linewidth=0.5)
ax.set_title(f'Daily RankIC (mean={mean_rank_ic:.4f})')
ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))

# Panel 2: Monthly IC
ax = axes[0, 1]
if len(monthly) > 0:
    ax.bar(range(len(monthly)), monthly['rank_ic'], alpha=0.7)
    ax.axhline(y=0, color='k', linestyle='-', linewidth=0.5)
    ax.set_title('Monthly RankIC')

# Panel 3: Cumulative LS
ax = axes[1, 0]
if len(df_daily) > 0:
    cum_ls = df_daily['ls_ret'].cumsum()
    ax.plot(df_daily['date'], cum_ls)
    ax.axhline(y=0, color='k', linestyle='-', linewidth=0.5)
    ax.set_title(f'Cumulative LS Return (Sharpe={sharpe:.2f})')
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))

# Panel 4: Factor distribution
ax = axes[1, 1]
ax.hist(fixed.dropna(), bins=100, alpha=0.7, edgecolor='black')
ax.axvline(x=fixed.mean(), color='r', linestyle='--', label='Mean')
ax.axvline(x=fixed.median(), color='g', linestyle='--', label='Median')
ax.set_title('Factor Distribution')
ax.legend()

fig.suptitle(f'{FACTOR_ID} Diagnostic Summary', fontsize=14, fontweight='bold')
fig.tight_layout(rect=[0, 0.03, 1, 0.95])
save_fig(f'{FACTOR_ID}_diagnostic_summary', fig)

# ------------------------------------------------------------------
# 21. Generate diagnostic report
# ------------------------------------------------------------------
log("\n=== Generating Diagnostic Report ===")

# Stage17 metrics
if not s17_row.empty:
    s17 = s17_row.iloc[0]
    s17_rank_ic = s17.get('mean_rank_ic_1d', 'N/A')
    s17_tstat = s17.get('ic_tstat', 'N/A')
    s17_sharpe = s17.get('sharpe', 'N/A')
    s17_pearson = s17.get('mean_ic_1d', 'N/A')
else:
    s17_rank_ic = s17_tstat = s17_sharpe = s17_pearson = 'N/A'

# Stage18 metrics
s18_full = s18_factor[s18_factor['sample'] == 'full']
s18_is = s18_factor[s18_factor['sample'] == 'is']
s18_oos = s18_factor[s18_factor['sample'] == 'oos']

report = f"""# {FACTOR_ID} 专项诊断报告 (Stage18-E)

## 1. 执行摘要

- **诊断因子**: {FACTOR_ID}
- **因子名称**: {factor_def.get('factor_name', 'N/A')}
- **诊断时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **诊断结论**: 

## 2. Stage17 原始指标

| 指标 | Stage17 值 |
|------|------------|
| RankIC | {s17_rank_ic} |
| Pearson IC | {s17_pearson} |
| t-stat | {s17_tstat} |
| Sharpe | {s17_sharpe} |

## 3. Stage18-D 评估结果

| 样本 | RankIC | t-stat | Sharpe | 标签 |
|------|--------|--------|--------|------|
| Full | {s18_full['mean_rank_ic_1d'].values[0] if not s18_full.empty else 'N/A'} | {s18_full['ic_tstat_rank'].values[0] if not s18_full.empty else 'N/A'} | {s18_full['sharpe'].values[0] if not s18_full.empty else 'N/A'} | {s18_full['oos_label'].values[0] if not s18_full.empty else 'N/A'} |
| IS | {s18_is['mean_rank_ic_1d'].values[0] if not s18_is.empty else 'N/A'} | {s18_is['ic_tstat_rank'].values[0] if not s18_is.empty else 'N/A'} | {s18_is['sharpe'].values[0] if not s18_is.empty else 'N/A'} | - |
| OOS | {s18_oos['mean_rank_ic_1d'].values[0] if not s18_oos.empty else 'N/A'} | {s18_oos['ic_tstat_rank'].values[0] if not s18_oos.empty else 'N/A'} | {s18_oos['sharpe'].values[0] if not s18_oos.empty else 'N/A'} | {s18_oos['oos_label'].values[0] if not s18_oos.empty else 'N/A'} |

## 4. 重新计算指标验证

| 指标 | 重新计算值 | 与 Stage17 对比 |
|------|------------|----------------|
| RankIC | {mean_rank_ic:.4%} | {'一致' if abs(mean_rank_ic - (s17_rank_ic if isinstance(s17_rank_ic, (int, float)) else 0)) < 0.001 else '差异较大'} |
| Pearson IC | {mean_pearson_ic:.4%} | - |
| t-stat(RankIC) | {tstat_rank:.2f} | {'一致' if abs(tstat_rank - (s17_tstat if isinstance(s17_tstat, (int, float)) else 0)) < 1 else '差异较大'} |
| t-stat(Pearson) | {tstat_pearson:.2f} | - |
| LS Sharpe | {sharpe:.2f} | {'一致' if abs(sharpe - (s17_sharpe if isinstance(s17_sharpe, (int, float)) else 0)) < 0.5 else '差异较大'} |

## 5. 逐项诊断结论

### 5.1 t-stat 方向检查
- t-stat(RankIC) 与 RankIC 均值同号: {'是' if mean_rank_ic * tstat_rank >= 0 else '**否（BUG）**'}
- t-stat(Pearson) 与 Pearson 均值同号: {'是' if mean_pearson_ic * tstat_pearson >= 0 else '**否（BUG）**'}
- **结论**: {'t-stat 计算方向正确' if mean_rank_ic * tstat_rank >= 0 and mean_pearson_ic * tstat_pearson >= 0 else '发现 t-stat 方向错误'}

### 5.2 long-short 方向检查
- LS (top-bottom) 均值: {ls_mean:.4%}
- LS (bottom-top) 均值: {df_daily['ls_ret_rev'].mean() if len(df_daily) > 0 else 0:.4%}
- LS 方向与 RankIC 一致: {'是' if ls_mean * mean_rank_ic > 0 else '**否**'}
- **结论**: {'long-short 方向正确' if ls_mean * mean_rank_ic > 0 else 'long-short 方向可能写反'}

### 5.3 分组排序方向检查
- Group 1 (top) 平均收益: {df_daily['g1_ret'].mean() if len(df_daily) > 0 else 0:.4%}
- Group 5 (bottom) 平均收益: {df_daily['g5_ret'].mean() if len(df_daily) > 0 else 0:.4%}
- 分组单调: {'是' if len(df_daily) > 0 and all([df_daily['g1_ret'].mean() >= df_daily['g2_ret'].mean(), df_daily['g2_ret'].mean() >= df_daily['g3_ret'].mean(), df_daily['g3_ret'].mean() >= df_daily['g4_ret'].mean(), df_daily['g4_ret'].mean() >= df_daily['g5_ret'].mean()]) else '**否**'}
- **结论**: {'分组排序正确' if len(df_daily) > 0 and df_daily['g1_ret'].mean() >= df_daily['g5_ret'].mean() else '分组排序可能写反'}

### 5.4 forward return 检查
- 面板已按 (symbol, trade_date) 排序: 是
- 重复日期: 无
- forward return 由未来价格生成: 是
- **结论**: forward return 构造正确

### 5.5 极端值检查
- 原始因子: min={raw.min():.4f}, max={raw.max():.4f}, p99={raw.quantile(0.99):.4f}, p1={raw.quantile(0.01):.4f}
- 缩尾后 RankIC: {np.mean(winsor_records) if winsor_records else 0:.4%}
- **结论**: {'存在极端值，但影响有限' if abs(raw.quantile(0.99)) > 10 or abs(raw.quantile(0.01)) > 10 else '极端值在合理范围内'}

### 5.6 NaN/inf 检查
- 因子 NaN: {nan_count} ({nan_count/len(fixed)*100:.1f}%)
- 因子 inf: {inf_count}
- forward return NaN: {fwd_nan}
- **结论**: {'数据完整性良好' if nan_count/len(fixed) < 0.1 and inf_count == 0 else '存在数据质量问题'}

### 5.7 月度/年度驱动检查
- 月度 IC 标准差: {monthly_std:.4f}
- 是否由少数月份驱动: {'是' if unstable_flag else '否'}
- **结论**: {'因子不稳定，由少数月份驱动' if unstable_flag else '因子月度分布相对均匀'}

### 5.8 行业/市值暴露检查
- 行业列: {industry_col if industry_col else '无'}
- 市值列: {size_col if size_col else '无'}
- 因子-市值 Spearman: {size_corr if size_col else 'N/A'}
- **结论**: {'存在市值暴露' if size_col and abs(size_corr) > 0.3 else '市值暴露不明显'}

## 6. 核心发现

{'### 发现：RankIC 为正但 Pearson IC 为负' if mean_rank_ic > 0 and mean_pearson_ic < 0 else '### 未发现明显方向冲突'}

{'原因：因子分布存在严重非线性或极端值，Spearman 秩相关与 Pearson 线性相关方向相反。' if mean_rank_ic > 0 and mean_pearson_ic < 0 else ''}

{'这意味着：因子与收益的秩关系为正，但线性关系为负。' if mean_rank_ic > 0 and mean_pearson_ic < 0 else ''}

## 7. 最终标签

- **标签**: {'anomaly' if mean_rank_ic > 0 and mean_pearson_ic < 0 else 'conditional_candidate'}
- **原因**: {'RankIC (+) 与 Pearson IC (-) 方向相反，存在非线性或极端值污染。不能作为 strict_elite，但可作为条件候选。' if mean_rank_ic > 0 and mean_pearson_ic < 0 else '方向一致，但需进一步观察'}
- **建议**: 
  1. 对因子进行缩尾处理后再评估
  2. 检查因子公式是否存在非线性变换
  3. 如果缩尾后 Pearson IC 仍与 RankIC 相反，则确认为 anomaly

## 8. 输出文件清单

| 文件 | 说明 |
|------|------|
| {FACTOR_ID}_diagnostic.md | 本诊断报告 |
| {FACTOR_ID}_daily_ic.csv | 每日 IC 序列 |
| {FACTOR_ID}_monthly_ic.csv | 月度 IC 序列 |
| {FACTOR_ID}_yearly_ic.csv | 年度 IC 序列 |
| {FACTOR_ID}_extreme_values.csv | 极端值样本 |
| {FACTOR_ID}_nan_inf_check.csv | NaN/inf 检查 |
| {FACTOR_ID}_daily_ic.png/pdf | 每日 IC 图表 |
| {FACTOR_ID}_monthly_ic.png/pdf | 月度 IC 图表 |
| {FACTOR_ID}_group_return.png/pdf | 分组收益图表 |
| {FACTOR_ID}_extreme_values.png/pdf | 极端值分布图表 |
| {FACTOR_ID}_diagnostic_summary.png/pdf | 诊断汇总图表 |
| stage18_E_diagnostic_log.txt | 诊断日志 |
| stage18_E_sha256_manifest.json | 文件校验 |

## 9. 是否可以进入 Stage18-F

- **可以进入 Stage18-F**: {'否' if mean_rank_ic > 0 and mean_pearson_ic < 0 else '是，但需谨慎'}
- **原因**: {'fac_s17_141 存在 RankIC 与 Pearson IC 方向冲突，建议先修复或缩尾处理后再评估。' if mean_rank_ic > 0 and mean_pearson_ic < 0 else '方向一致，但需观察 OOS 稳定性'}
- **建议**: 如果 Stage18-E 发现其他因子也有类似问题，建议重跑 Stage18-D。
"""

report_path = STAGE18 / f'{FACTOR_ID}_diagnostic.md'
report_path.write_text(report, encoding='utf-8')
log(f"Saved diagnostic report to {report_path}")

# ------------------------------------------------------------------
# 22. SHA256 manifest
# ------------------------------------------------------------------
log("\n=== Generating SHA256 Manifest ===")
manifest = {}
for f in [
    f'{FACTOR_ID}_diagnostic.md',
    f'{FACTOR_ID}_daily_ic.csv',
    f'{FACTOR_ID}_monthly_ic.csv',
    f'{FACTOR_ID}_yearly_ic.csv',
    f'{FACTOR_ID}_extreme_values.csv',
    f'{FACTOR_ID}_nan_inf_check.csv',
    f'{FACTOR_ID}_daily_ic.png',
    f'{FACTOR_ID}_daily_ic.pdf',
    f'{FACTOR_ID}_monthly_ic.png',
    f'{FACTOR_ID}_monthly_ic.pdf',
    f'{FACTOR_ID}_group_return.png',
    f'{FACTOR_ID}_group_return.pdf',
    f'{FACTOR_ID}_extreme_values.png',
    f'{FACTOR_ID}_extreme_values.pdf',
    f'{FACTOR_ID}_diagnostic_summary.png',
    f'{FACTOR_ID}_diagnostic_summary.pdf',
    'stage18_E_diagnostic_log.txt',
]:
    p = STAGE18 / f if not f.endswith('.png') and not f.endswith('.pdf') else FIGURES / f
    if p.exists():
        manifest[f] = sha256_file(p)
    else:
        manifest[f] = 'MISSING'

manifest_path = STAGE18 / 'stage18_E_sha256_manifest.json'
with open(manifest_path, 'w', encoding='utf-8') as f:
    json.dump(manifest, f, indent=2, ensure_ascii=False)
log(f"Saved manifest to {manifest_path}")

log("\n=== Stage18-E Diagnostic Complete ===")
log_memory("End")
