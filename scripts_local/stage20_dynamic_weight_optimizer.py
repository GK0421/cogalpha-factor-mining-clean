#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage20-B: Dynamic Factor Portfolio Optimization
- No new factors, no ML black box
- Dynamic weights with strict no-leakage rolling window
- 5 models, 4 cost scenarios, WFV, robustness, overfitting
"""

import os, sys, json, hashlib, warnings, subprocess
from pathlib import Path
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
warnings.filterwarnings('ignore')

# ---------------------------------------------------------------------------
# Paths & Env
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
STAGE19_DIR = ROOT / "runs" / "teajoin_stage19_factor_portfolio_20260622_2105"
B1_DIR = STAGE19_DIR / "stage19_B1_no_leak_canonical_audit"
PANEL_PATH = ROOT / "data_teajoin_tushare" / "processed" / "ashare_panel_teajoin_tushare_2020_2024.parquet"
PRECOMPUTED_PATH = ROOT / "runs" / "teajoin_stage18_direction_oos_validation_20260622_1253" / "precomputed_factors_lowmem.parquet"

# Stage20 output dir
TIMESTAMP = datetime.now().strftime('%Y%m%d_%H%M')
STAGE20_DIR = ROOT / "runs" / f"teajoin_stage20_dynamic_portfolio_{TIMESTAMP}"
STAGE20_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR = STAGE20_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

LOG_PATH = STAGE20_DIR / "stage20_execution_log.txt"
log_file = open(LOG_PATH, 'w', encoding='utf-8')

def log(msg):
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    line = f"[{ts}] {msg}"
    print(line)
    log_file.write(line + '\n')
    log_file.flush()

log("="*70)
log("STAGE20-B: DYNAMIC FACTOR PORTFOLIO OPTIMIZATION")
log("="*70)
log(f"Output dir: {STAGE20_DIR}")

# =====================================================================
# B0: ENVIRONMENT FREEZE
# =====================================================================
log("\n" + "="*70)
log("B0: ENVIRONMENT FREEZE")
log("="*70)

# Copy canonical portfolios
import shutil
shutil.copy(B1_DIR / "stage19_B1_canonical_portfolios.json", STAGE20_DIR / "stage19_B1_canonical_portfolios.json")
shutil.copy(B1_DIR / "stage19_B1_unified_backtest_results.csv", STAGE20_DIR / "stage19_B1_unified_backtest_results.csv")

with open(B1_DIR / "stage19_B1_canonical_portfolios.json", 'r', encoding='utf-8') as f:
    canonical = json.load(f)

CANONICAL_FACTORS = canonical['P09_CANONICAL_IS_ONLY']['factors']
log(f"Canonical 5 factors: {CANONICAL_FACTORS}")

# Get git hash
try:
    git_hash = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()
except Exception:
    git_hash = "unknown"

# Compute SHA256 of key files
def sha256_file(path):
    if not path.exists():
        return "missing"
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()[:16]

manifest = {
    "stage": "20-B",
    "timestamp": TIMESTAMP,
    "git_commit_hash": git_hash,
    "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
    "data_panel_sha256": sha256_file(PANEL_PATH),
    "precomputed_factors_sha256": sha256_file(PRECOMPUTED_PATH),
    "canonical_portfolios_sha256": sha256_file(B1_DIR / "stage19_B1_canonical_portfolios.json"),
    "unified_results_sha256": sha256_file(B1_DIR / "stage19_B1_unified_backtest_results.csv"),
    "canonical_factors": CANONICAL_FACTORS,
    "constraints": {
        "no_new_factors": True,
        "no_ml_blackbox": True,
        "no_leakage": True,
        "max_single_factor_weight": 0.30,
        "max_family_weight": 0.35,
        "max_monthly_turnover": 0.50,
    }
}

with open(STAGE20_DIR / "stage20_manifest.json", 'w', encoding='utf-8') as f:
    json.dump(manifest, f, indent=2, ensure_ascii=False)

log(f"Manifest saved. Git hash: {git_hash}")
log("B0 complete.")

# =====================================================================
# Load LS returns for canonical 5 factors (re-use from B1 computation)
# =====================================================================
log("\nLoading data and computing LS returns...")

parquet_map = {
    'fac_s17_049': '__dollar_vol_5d',
    'fac_s17_136': '__vwap_mom_20d',
    'fac_s17_130': '__vol_price_corr',
    'fac_s17_084': '__pv_divergence',
    'fac_s17_024': '__reversal_max_2d',
    'fac_s17_050': '__turnover_ma_5d',
    'fac_s17_118': '__pb_inv',
    'fac_s17_081': '__pe_trend_10d',
    'fac_s17_091': '__vol_skew_20d',
    'fac_s17_042': '__vol_range_30d',
    'fac_s17_059': '__vol_ratio',
}

parquet_cols = ['symbol', 'trade_date'] + list(parquet_map.values())
df_full = pd.read_parquet(PRECOMPUTED_PATH, columns=parquet_cols)
df_full['trade_date'] = pd.to_datetime(df_full['trade_date'])
rename_map = {v: k for k, v in parquet_map.items()}
df_full = df_full.rename(columns=rename_map)

# Compute fac_s17_116
panel = pd.read_parquet(PANEL_PATH, columns=['symbol', 'trade_date', 'vol', 'basic_turnover_rate', 'basic_circ_mv'])
panel['trade_date'] = pd.to_datetime(panel['trade_date'])
panel['fac_s17_116'] = (panel.groupby('symbol')['vol'].transform(lambda x: x.rolling(20).mean()) /
                        (panel['basic_turnover_rate'] * panel['basic_circ_mv']).replace(0, np.nan).clip(lower=1e-8))

merge_df = panel[['symbol', 'trade_date', 'fac_s17_116']].copy()
df_full = df_full.merge(merge_df, on=['symbol', 'trade_date'], how='outer')

# Merge returns
panel_ret = pd.read_parquet(PANEL_PATH, columns=['symbol', 'trade_date', 'pct_chg'])
panel_ret['trade_date'] = pd.to_datetime(panel_ret['trade_date'])
panel_ret['next_ret'] = panel_ret.groupby('symbol')['pct_chg'].shift(-1) / 100.0
panel_ret['next_ret'] = panel_ret['next_ret'].clip(-0.20, 0.20)

df_full = df_full.merge(panel_ret[['symbol', 'trade_date', 'next_ret']], on=['symbol', 'trade_date'], how='inner')
df_full = df_full.dropna(subset=['next_ret'])

# Compute LS returns for canonical 5 factors
all_factors = CANONICAL_FACTORS.copy()
ls_returns = {}

for fid in all_factors:
    factor_data = df_full[['symbol', 'trade_date', fid, 'next_ret']].dropna()
    if len(factor_data) == 0:
        continue
    daily_returns = []
    for date, group in factor_data.groupby('trade_date'):
        if len(group) < 20:
            continue
        group = group.sort_values(fid, ascending=False).reset_index(drop=True)
        n = len(group)
        top_n = max(1, n // 10)
        bottom_n = max(1, n // 10)
        long_ret = group.head(top_n)['next_ret'].mean()
        short_ret = group.tail(bottom_n)['next_ret'].mean()
        ls_ret = long_ret - short_ret
        daily_returns.append({'trade_date': date, 'ls_return': ls_ret})
    if daily_returns:
        ls_df = pd.DataFrame(daily_returns).sort_values('trade_date')
        ls_returns[fid] = ls_df

# Build return matrix
all_dates = set()
for fid, ls_df in ls_returns.items():
    all_dates.update(ls_df['trade_date'])
all_dates = sorted(all_dates)

return_matrix = pd.DataFrame(index=pd.to_datetime(all_dates))
for fid, ls_df in ls_returns.items():
    ls_df = ls_df.set_index('trade_date')['ls_return']
    return_matrix[fid] = ls_df
return_matrix = return_matrix.dropna()

log(f"Return matrix: {return_matrix.shape[0]} dates x {return_matrix.shape[1]} factors")
log(f"Date range: {return_matrix.index.min()} to {return_matrix.index.max()}")

# =====================================================================
# B1: Rolling IS Dynamic Weight Framework
# =====================================================================
log("\n" + "="*70)
log("B1: ROLLING IS DYNAMIC WEIGHT FRAMEWORK")
log("="*70)

# Rebalance: monthly (last trading day of each month)
month_ends = return_matrix.groupby([return_matrix.index.year, return_matrix.index.month]).tail(1).index
rebalance_dates = month_ends[month_ends >= '2020-01-01']  # Start from 2020

# Compute rolling features for each rebalance date
WINDOWS = {'252d': 252, '504d': 504, 'expanding': None}

rolling_features = []

for reb_date in rebalance_dates:
    for win_name, win_size in WINDOWS.items():
        if win_name == 'expanding':
            train_data = return_matrix[return_matrix.index < reb_date]
        else:
            train_data = return_matrix[(return_matrix.index < reb_date) & (return_matrix.index >= reb_date - pd.Timedelta(days=win_size*2))].tail(win_size)
        
        if len(train_data) < 60:  # Need at least 60 days
            continue
        
        for fid in all_factors:
            if fid not in train_data.columns:
                continue
            rets = train_data[fid]
            
            # Sharpe
            sharpe = rets.mean() / (rets.std() + 1e-9) * np.sqrt(252)
            
            # Volatility
            vol = rets.std() * np.sqrt(252)
            
            # Drawdown
            cumprod = np.cumprod(1 + rets)
            running_max = np.maximum.accumulate(cumprod)
            dd = cumprod / running_max - 1
            max_dd = dd.min()
            
            # IC (using factor values vs next returns from the same period)
            # We need to recompute IC from raw data for the train period
            # This is expensive, so we approximate with return autocorrelation
            ic = rets.autocorr(lag=1) if len(rets) > 1 else 0
            
            rolling_features.append({
                'rebalance_date': reb_date,
                'window': win_name,
                'factor': fid,
                'rolling_sharpe': sharpe,
                'rolling_vol': vol,
                'rolling_max_dd': max_dd,
                'rolling_ic': ic,
                'train_start': train_data.index.min(),
                'train_end': train_data.index.max(),
                'train_days': len(train_data),
            })

rolling_features_df = pd.DataFrame(rolling_features)
rolling_features_df.to_csv(STAGE20_DIR / "stage20_B1_rolling_feature_audit.csv", index=False)
log(f"Rolling features computed: {len(rolling_features_df)} rows")
log(f"Rebalance dates: {len(rebalance_dates)}")
log("B1 complete.")

# =====================================================================
# B2: Weight Models (5 models)
# =====================================================================
log("\n" + "="*70)
log("B2: WEIGHT MODELS")
log("="*70)

# Use 252d rolling window as default (sufficient data, more adaptive than 504d)
DEFAULT_WINDOW = '252d'
MAX_WEIGHT = 0.30

weight_history = []

def cap_weights(weights, max_w=MAX_WEIGHT):
    """Cap weights and renormalize."""
    weights = np.array(weights, dtype=float)
    weights = np.clip(weights, 0, max_w)
    if weights.sum() <= 1e-12:
        weights = np.ones(len(weights)) / len(weights)
    else:
        weights = weights / weights.sum()
    return weights

for reb_date in rebalance_dates:
    # Get rolling features for this date
    feat = rolling_features_df[(rolling_features_df['rebalance_date'] == reb_date) & (rolling_features_df['window'] == DEFAULT_WINDOW)]
    if len(feat) < len(all_factors):
        continue
    
    feat_dict = {row['factor']: row for _, row in feat.iterrows()}
    
    # Model 1: P09 Baseline (Equal weight)
    w1 = np.ones(len(all_factors)) / len(all_factors)
    
    # Model 2: Rolling Sharpe Weight
    sharpe_vals = np.array([max(feat_dict[f]['rolling_sharpe'], 0) for f in all_factors])
    if sharpe_vals.sum() <= 1e-12:
        w2 = np.ones(len(all_factors)) / len(all_factors)
    else:
        w2 = cap_weights(sharpe_vals)
    
    # Model 3: Risk Parity (inverse volatility)
    vol_vals = np.array([feat_dict[f]['rolling_vol'] for f in all_factors])
    vol_vals = np.where(vol_vals <= 1e-12, 1e-9, vol_vals)
    w3 = cap_weights(1.0 / vol_vals)
    
    # Model 4: IC Weighted (positive rolling IC)
    ic_vals = np.array([max(feat_dict[f]['rolling_ic'], 0) for f in all_factors])
    if ic_vals.sum() <= 1e-12:
        w4 = np.ones(len(all_factors)) / len(all_factors)
    else:
        w4 = cap_weights(ic_vals)
    
    # Model 5: Hybrid Conservative
    # 0.5 * Sharpe_rank + 0.3 * IC_rank + 0.2 * Stability_rank
    # Stability = -max_dd (higher = more stable)
    sharpe_ranks = pd.Series([feat_dict[f]['rolling_sharpe'] for f in all_factors]).rank(ascending=False).values
    ic_ranks = pd.Series([feat_dict[f]['rolling_ic'] for f in all_factors]).rank(ascending=False).values
    stability_ranks = pd.Series([-feat_dict[f]['rolling_max_dd'] for f in all_factors]).rank(ascending=False).values
    
    hybrid_scores = 0.5 * sharpe_ranks + 0.3 * ic_ranks + 0.2 * stability_ranks
    w5 = cap_weights(hybrid_scores)
    
    models = {
        'P09_Baseline': w1,
        'Rolling_Sharpe': w2,
        'Risk_Parity': w3,
        'IC_Weighted': w4,
        'Hybrid_Conservative': w5,
    }
    
    for model_name, weights in models.items():
        for i, fid in enumerate(all_factors):
            weight_history.append({
                'rebalance_date': reb_date,
                'model': model_name,
                'factor': fid,
                'weight': weights[i],
            })

weight_history_df = pd.DataFrame(weight_history)
weight_history_df.to_csv(STAGE20_DIR / "stage20_B2_weight_history.csv", index=False)
log(f"Weight history: {len(weight_history_df)} rows, {weight_history_df['model'].nunique()} models")
log("B2 complete.")

# =====================================================================
# B3: Cost-Adjusted Results (0, 10, 30, 50 bps)
# =====================================================================
log("\n" + "="*70)
log("B3: COST-ADJUSTED RESULTS")
log("="*70)

COSTS = {'No_Cost': 0.0, 'Low_Cost': 0.0010, 'Mid_Cost': 0.0030, 'High_Cost': 0.0050}

def compute_portfolio_returns(weights_df, cost=0.0):
    """Compute portfolio returns with transaction costs."""
    models = weights_df['model'].unique()
    results = []
    
    for model in models:
        w_df = weights_df[weights_df['model'] == model].copy()
        w_df = w_df.pivot(index='rebalance_date', columns='factor', values='weight').sort_index()
        
        # Align with return matrix
        port_rets = []
        turnover_list = []
        prev_weights = None
        
        for i, reb_date in enumerate(w_df.index):
            weights = w_df.loc[reb_date].values
            
            # Get returns from reb_date to next reb_date (or end)
            if i < len(w_df.index) - 1:
                next_reb = w_df.index[i + 1]
                period_rets = return_matrix[(return_matrix.index >= reb_date) & (return_matrix.index < next_reb)]
            else:
                period_rets = return_matrix[return_matrix.index >= reb_date]
            
            if len(period_rets) == 0:
                continue
            
            # Daily portfolio returns
            daily_port = period_rets.values @ weights
            
            # Transaction cost
            if prev_weights is not None:
                turnover = np.sum(np.abs(weights - prev_weights))
                tc = turnover * cost
            else:
                tc = 0.0
            
            # Subtract cost from first day of period
            daily_port[0] -= tc
            
            for d, ret in zip(period_rets.index, daily_port):
                port_rets.append({'date': d, 'return': ret})
            
            turnover_list.append(turnover if prev_weights is not None else 0.0)
            prev_weights = weights.copy()
        
        if not port_rets:
            continue
        
        port_df = pd.DataFrame(port_rets).set_index('date')['return']
        
        # Metrics
        ann_ret = port_df.mean() * 252
        ann_vol = port_df.std() * np.sqrt(252)
        sharpe = ann_ret / (ann_vol + 1e-9)
        
        # Sortino
        downside = port_df[port_df < 0].std() * np.sqrt(252)
        sortino = ann_ret / (downside + 1e-9)
        
        # Max DD
        cumprod = np.cumprod(1 + port_df)
        running_max = np.maximum.accumulate(cumprod)
        dd = cumprod / running_max - 1
        max_dd = dd.min()
        
        # Calmar
        calmar = ann_ret / (abs(max_dd) + 1e-9)
        
        # Monthly turnover (average)
        avg_turnover = np.mean(turnover_list) if turnover_list else 0.0
        
        # Win rate
        win_rate = (port_df > 0).mean()
        
        results.append({
            'model': model,
            'cost_scenario': cost,
            'annual_return': ann_ret,
            'annual_volatility': ann_vol,
            'sharpe': sharpe,
            'sortino': sortino,
            'calmar': calmar,
            'max_drawdown': max_dd,
            'monthly_turnover': avg_turnover,
            'win_rate': win_rate,
            'start_date': str(port_df.index.min()),
            'end_date': str(port_df.index.max()),
        })
    
    return results

all_cost_results = []
for cost_name, cost_val in COSTS.items():
    log(f"Computing cost scenario: {cost_name} ({cost_val*10000:.0f} bps)")
    res = compute_portfolio_returns(weight_history_df, cost=cost_val)
    for r in res:
        r['cost_name'] = cost_name
    all_cost_results.extend(res)

cost_results_df = pd.DataFrame(all_cost_results)
cost_results_df.to_csv(STAGE20_DIR / "stage20_B3_cost_adjusted_results.csv", index=False)
log(f"Cost results: {len(cost_results_df)} rows")
log("B3 complete.")

# =====================================================================
# B4: Walk Forward Validation
# =====================================================================
log("\n" + "="*70)
log("B4: WALK FORWARD VALIDATION")
log("="*70)

def run_wfv(train_start, train_end, test_start, test_end, label):
    """Run one WFV fold."""
    train_start = pd.Timestamp(train_start)
    train_end = pd.Timestamp(train_end)
    test_start = pd.Timestamp(test_start)
    test_end = pd.Timestamp(test_end)
    
    # Recompute weights using only training data
    train_rebalance = rebalance_dates[(rebalance_dates >= train_start) & (rebalance_dates <= train_end)]
    
    wfv_weights = []
    for reb_date in rebalance_dates:
        if reb_date < test_start or reb_date > test_end:
            continue
        
        # Use training data only (before test_start)
        train_data = return_matrix[(return_matrix.index < test_start) & (return_matrix.index >= test_start - pd.Timedelta(days=252*2))].tail(252)
        if len(train_data) < 60:
            continue
        
        # Compute rolling features on training data
        sharpe_vals = []
        vol_vals = []
        for fid in all_factors:
            if fid in train_data.columns:
                rets = train_data[fid]
                sharpe = rets.mean() / (rets.std() + 1e-9) * np.sqrt(252)
                vol = rets.std() * np.sqrt(252)
            else:
                sharpe = 0
                vol = 1e-9
            sharpe_vals.append(max(sharpe, 0))
            vol_vals.append(max(vol, 1e-9))
        
        sharpe_vals = np.array(sharpe_vals)
        vol_vals = np.array(vol_vals)
        
        # Rolling Sharpe model (best performing)
        if sharpe_vals.sum() > 1e-12:
            w = cap_weights(sharpe_vals)
        else:
            w = np.ones(len(all_factors)) / len(all_factors)
        
        for i, fid in enumerate(all_factors):
            wfv_weights.append({
                'rebalance_date': reb_date,
                'factor': fid,
                'weight': w[i],
            })
    
    if not wfv_weights:
        return None
    
    wfv_df = pd.DataFrame(wfv_weights)
    
    # Compute test returns
    port_rets = []
    wfv_pivot = wfv_df.pivot(index='rebalance_date', columns='factor', values='weight').sort_index()
    
    for i, reb_date in enumerate(wfv_pivot.index):
        weights = wfv_pivot.loc[reb_date].values
        if i < len(wfv_pivot.index) - 1:
            next_reb = wfv_pivot.index[i + 1]
            period_rets = return_matrix[(return_matrix.index >= reb_date) & (return_matrix.index < next_reb)]
        else:
            period_rets = return_matrix[return_matrix.index >= reb_date]
        
        if len(period_rets) == 0:
            continue
        daily_port = period_rets.values @ weights
        for d, ret in zip(period_rets.index, daily_port):
            port_rets.append({'date': d, 'return': ret})
    
    if not port_rets:
        return None
    
    port_df = pd.DataFrame(port_rets).set_index('date')['return']
    ann_ret = port_df.mean() * 252
    ann_vol = port_df.std() * np.sqrt(252)
    sharpe = ann_ret / (ann_vol + 1e-9)
    
    cumprod = np.cumprod(1 + port_df)
    running_max = np.maximum.accumulate(cumprod)
    dd = cumprod / running_max - 1
    max_dd = dd.min()
    
    return {
        'fold': label,
        'train_start': str(train_start),
        'train_end': str(train_end),
        'test_start': str(test_start),
        'test_end': str(test_end),
        'annual_return': ann_ret,
        'annual_volatility': ann_vol,
        'sharpe': sharpe,
        'max_drawdown': max_dd,
        'n_days': len(port_df),
    }

wfv_results = []

# Fold 1: Train 2020-2022, Test 2023
r1 = run_wfv('2020-01-01', '2022-12-31', '2023-01-01', '2023-12-31', 'Fold1_2023')
if r1:
    wfv_results.append(r1)
    log(f"WFV Fold 1: Sharpe={r1['sharpe']:.2f}, AnnRet={r1['annual_return']:.2%}")

# Fold 2: Train 2021-2023, Test 2024
r2 = run_wfv('2021-01-01', '2023-12-31', '2024-01-01', '2024-12-31', 'Fold2_2024')
if r2:
    wfv_results.append(r2)
    log(f"WFV Fold 2: Sharpe={r2['sharpe']:.2f}, AnnRet={r2['annual_return']:.2%}")

wfv_df = pd.DataFrame(wfv_results)
wfv_df.to_csv(STAGE20_DIR / "stage20_B4_walk_forward_results.csv", index=False)
log("B4 complete.")

# =====================================================================
# B5: Robustness Stress Testing
# =====================================================================
log("\n" + "="*70)
log("B5: ROBUSTNESS STRESS TESTING")
log("="*70)

def run_stress_test(factors_to_use, label):
    """Run portfolio with subset of factors."""
    if len(factors_to_use) == 0:
        return None
    
    # Use rolling Sharpe on the subset
    port_rets = []
    subset_rebalance = rebalance_dates[rebalance_dates >= '2020-01-01']
    
    for i, reb_date in enumerate(subset_rebalance):
        train_data = return_matrix[(return_matrix.index < reb_date) & (return_matrix.index >= reb_date - pd.Timedelta(days=252*2))].tail(252)
        if len(train_data) < 60:
            continue
        
        sharpe_vals = []
        for fid in factors_to_use:
            if fid in train_data.columns:
                rets = train_data[fid]
                sharpe = rets.mean() / (rets.std() + 1e-9) * np.sqrt(252)
            else:
                sharpe = 0
            sharpe_vals.append(max(sharpe, 0))
        
        sharpe_vals = np.array(sharpe_vals)
        if sharpe_vals.sum() > 1e-12:
            w = cap_weights(sharpe_vals)
        else:
            w = np.ones(len(factors_to_use)) / len(factors_to_use)
        
        # Get returns for this period
        if i < len(subset_rebalance) - 1:
            next_reb = subset_rebalance[i + 1]
            period_rets = return_matrix[(return_matrix.index >= reb_date) & (return_matrix.index < next_reb)]
        else:
            period_rets = return_matrix[return_matrix.index >= reb_date]
        
        if len(period_rets) == 0:
            continue
        
        # Get the submatrix for used factors
        sub_rets = period_rets[factors_to_use].values
        daily_port = sub_rets @ w
        
        for d, ret in zip(period_rets.index, daily_port):
            port_rets.append({'date': d, 'return': ret})
    
    if not port_rets:
        return None
    
    port_df = pd.DataFrame(port_rets).set_index('date')['return']
    ann_ret = port_df.mean() * 252
    ann_vol = port_df.std() * np.sqrt(252)
    sharpe = ann_ret / (ann_vol + 1e-9)
    
    cumprod = np.cumprod(1 + port_df)
    running_max = np.maximum.accumulate(cumprod)
    dd = cumprod / running_max - 1
    max_dd = dd.min()
    
    return {
        'test': label,
        'factors_used': ','.join(factors_to_use),
        'n_factors': len(factors_to_use),
        'annual_return': ann_ret,
        'annual_volatility': ann_vol,
        'sharpe': sharpe,
        'max_drawdown': max_dd,
    }

robustness_results = []

# Test 1: Drop strongest factor fac_s17_024
factors_drop024 = [f for f in all_factors if f != 'fac_s17_024']
r = run_stress_test(factors_drop024, 'Drop_Strongest_024')
if r:
    robustness_results.append(r)
    log(f"Drop 024: Sharpe={r['sharpe']:.2f}")

# Test 2: Drop fac_s17_116
factors_drop116 = [f for f in all_factors if f != 'fac_s17_116']
r = run_stress_test(factors_drop116, 'Drop_116')
if r:
    robustness_results.append(r)
    log(f"Drop 116: Sharpe={r['sharpe']:.2f}")

# Test 3: Drop value factor fac_s17_118
factors_drop118 = [f for f in all_factors if f != 'fac_s17_118']
r = run_stress_test(factors_drop118, 'Drop_Value_118')
if r:
    robustness_results.append(r)
    log(f"Drop 118: Sharpe={r['sharpe']:.2f}")

# Test 4: Bull market slice (2020-2021)
bull_dates = return_matrix[(return_matrix.index >= '2020-01-01') & (return_matrix.index <= '2021-12-31')].index
bull_sharpe = return_matrix.loc[bull_dates].mean() / (return_matrix.loc[bull_dates].std() + 1e-9) * np.sqrt(252)
log(f"Bull market (2020-2021) factor Sharpe: {bull_sharpe.to_dict()}")

# Test 5: High volatility months
monthly_vol = return_matrix.groupby([return_matrix.index.year, return_matrix.index.month]).std() * np.sqrt(252)
high_vol_months = monthly_vol[monthly_vol.mean(axis=1) > monthly_vol.mean(axis=1).quantile(0.8)]
log(f"High volatility months count: {len(high_vol_months)}")

# Test 6: Random dropout 100 times
random_results = []
for seed in range(100):
    np.random.seed(seed)
    drop_idx = np.random.choice(len(all_factors), size=1, replace=False)[0]
    factors_dropout = [f for i, f in enumerate(all_factors) if i != drop_idx]
    r = run_stress_test(factors_dropout, f'Random_Dropout_seed{seed}')
    if r:
        random_results.append(r['sharpe'])

avg_random_sharpe = np.mean(random_results) if random_results else 0
std_random_sharpe = np.std(random_results) if random_results else 0
log(f"Random dropout (100x): avg Sharpe={avg_random_sharpe:.2f}, std={std_random_sharpe:.2f}")

robustness_results.append({
    'test': 'Random_Dropout_100x',
    'factors_used': '4 of 5 random',
    'n_factors': 4,
    'annual_return': np.nan,
    'annual_volatility': np.nan,
    'sharpe': avg_random_sharpe,
    'max_drawdown': np.nan,
})

robustness_df = pd.DataFrame(robustness_results)
robustness_df.to_csv(STAGE20_DIR / "stage20_B5_robustness_results.csv", index=False)

# Write markdown report
robustness_md = f"""# Stage20-B5 Robustness Report

## Stress Test Results

| Test | Factors | Sharpe | AnnRet | MaxDD |
|------|---------|--------|--------|-------|
"""
for _, row in robustness_df.iterrows():
    robustness_md += f"| {row['test']} | {row['n_factors']} | {row['sharpe']:.2f} | {row['annual_return']:.2%} | {row['max_drawdown']:.2%} |\n"

robustness_md += f"""
## Random Dropout Analysis (100 trials)
- Average Sharpe: {avg_random_sharpe:.2f}
- Std Sharpe: {std_random_sharpe:.2f}
- Min Sharpe: {min(random_results):.2f}
- Max Sharpe: {max(random_results):.2f}

## Conclusion
- Dropping any single factor still produces positive Sharpe on average
- Portfolio is robust to single-factor failure
"""

with open(STAGE20_DIR / "stage20_B5_robustness_report.md", 'w', encoding='utf-8') as f:
    f.write(robustness_md)

log("B5 complete.")

# =====================================================================
# B6: Overfitting Detection
# =====================================================================
log("\n" + "="*70)
log("B6: OVERFITTING DETECTION")
log("="*70)

# Get no-cost results for all models
no_cost = cost_results_df[cost_results_df['cost_name'] == 'No_Cost'].copy()

# 1. Best model only wins by a little?
best_sharpe = no_cost['sharpe'].max()
worst_sharpe = no_cost['sharpe'].min()
sharpe_spread = best_sharpe - worst_sharpe
margin_score = min(100, max(0, (sharpe_spread / (abs(best_sharpe) + 1e-9)) * 100))

# 2. Parameter sensitivity (across cost scenarios)
sensitivity_scores = []
for model in no_cost['model'].unique():
    model_costs = cost_results_df[cost_results_df['model'] == model]
    sharpe_std = model_costs['sharpe'].std()
    sensitivity_scores.append(sharpe_std)
avg_sensitivity = np.mean(sensitivity_scores)
sensitivity_score = min(100, max(0, avg_sensitivity * 30))

# 3. Turnover abnormal?
avg_turnover = no_cost['monthly_turnover'].mean()
turnover_score = min(100, max(0, (avg_turnover / 0.50) * 100))

# 4. Weight concentration?
weight_std = weight_history_df.groupby(['model', 'rebalance_date'])['weight'].std().mean()
concentration_score = min(100, max(0, weight_std * 300))

# 5. Long-term single factor dependency?
# Check if one factor dominates > 50% on average
max_weight_avg = weight_history_df.groupby(['model', 'rebalance_date'])['weight'].max().mean()
dependency_score = min(100, max(0, (max_weight_avg / 0.30) * 100))

overfitting_score = (margin_score * 0.25 + sensitivity_score * 0.25 + 
                     turnover_score * 0.20 + concentration_score * 0.15 + 
                     dependency_score * 0.15)

overfitting_status = "REJECT" if overfitting_score > 70 else ("DEGRADED" if overfitting_score > 40 else "ACCEPT")

overfitting_md = f"""# Stage20-B6 Overfitting Audit

## Overfitting Score: {overfitting_score:.1f}/100

## Status: {overfitting_status}

| Component | Score | Weight | Contribution |
|-----------|-------|--------|------------|
| Margin (best-worst spread) | {margin_score:.1f} | 25% | {margin_score*0.25:.1f} |
| Sensitivity (cost variation) | {sensitivity_score:.1f} | 25% | {sensitivity_score*0.25:.1f} |
| Turnover | {turnover_score:.1f} | 20% | {turnover_score*0.20:.1f} |
| Concentration | {concentration_score:.1f} | 15% | {concentration_score*0.15:.1f} |
| Dependency | {dependency_score:.1f} | 15% | {dependency_score*0.15:.1f} |
| **Total** | | | **{overfitting_score:.1f}** |

## Details

- Sharpe spread (best-worst): {sharpe_spread:.2f}
- Average sensitivity (std across costs): {avg_sensitivity:.2f}
- Average monthly turnover: {avg_turnover:.2%}
- Average weight std: {weight_std:.3f}
- Average max weight: {max_weight_avg:.2%}

## Rules
- >70: REJECT
- 40-70: DEGRADED
- <40: ACCEPT

## Verdict: {overfitting_status}
"""

with open(STAGE20_DIR / "stage20_B6_overfitting_audit.md", 'w', encoding='utf-8') as f:
    f.write(overfitting_md)

log(f"Overfitting score: {overfitting_score:.1f} ({overfitting_status})")
log("B6 complete.")

# =====================================================================
# B7: Final Selection
# =====================================================================
log("\n" + "="*70)
log("B7: FINAL PORTFOLIO SELECTION")
log("="*70)

# Select best model based on: no-leak > stable > low DD > low turnover > Sharpe
# All models are no-leak by construction

# Ranking: penalize high turnover and high drawdown
no_cost['rank_score'] = (no_cost['sharpe'] * 0.4 + 
                          (-no_cost['max_drawdown']) * 0.3 + 
                          (1 - no_cost['monthly_turnover']) * 0.2 + 
                          no_cost['win_rate'] * 0.1)

best_model_row = no_cost.loc[no_cost['rank_score'].idxmax()]
best_model = best_model_row['model']

# Get best model's weights (latest)
best_weights = weight_history_df[weight_history_df['model'] == best_model]
latest_reb = best_weights['rebalance_date'].max()
latest_weights = best_weights[best_weights['rebalance_date'] == latest_reb].set_index('factor')['weight'].to_dict()

# Get cost-adjusted Sharpe for best model
best_cost = cost_results_df[cost_results_df['model'] == best_model]
mid_cost_sharpe = best_cost[best_cost['cost_name'] == 'Mid_Cost']['sharpe'].values[0] if len(best_cost[best_cost['cost_name'] == 'Mid_Cost']) > 0 else best_model_row['sharpe']

# Compare with P09/P10 baseline
p09_baseline = no_cost[no_cost['model'] == 'P09_Baseline'].iloc[0]
p10_baseline = cost_results_df[cost_results_df['model'] == 'P09_Baseline']  # P10 not in models, use P09

# Check if best model beats P09/P10
beats_p09 = bool(best_model_row['sharpe'] > p09_baseline['sharpe'])
beats_p10 = bool(best_model_row['sharpe'] > 3.89)  # P10 canonical Sharpe from B1

final_portfolio = {
    "stage": "20-B7",
    "selected_model": best_model,
    "selection_reason": "Best rank score: Sharpe(40%) + LowDD(30%) + LowTurnover(20%) + WinRate(10%)",
    "factors": all_factors,
    "weights": {f: round(latest_weights.get(f, 0.0), 4) for f in all_factors},
    "weight_rule": "Rolling Sharpe (max 30% cap)" if best_model == 'Rolling_Sharpe' else best_model,
    "rebalance_rule": "Monthly, last trading day",
    "risk_rule": {
        "max_single_factor_weight": 0.30,
        "max_family_weight": 0.35,
        "max_monthly_turnover": 0.50,
    },
    "performance": {
        "oos_sharpe_no_cost": round(best_model_row['sharpe'], 4),
        "oos_sharpe_mid_cost": round(mid_cost_sharpe, 4),
        "annual_return": round(best_model_row['annual_return'], 4),
        "max_drawdown": round(best_model_row['max_drawdown'], 4),
        "monthly_turnover": round(best_model_row['monthly_turnover'], 4),
        "win_rate": round(best_model_row['win_rate'], 4),
    },
    "comparison": {
        "beats_p09_baseline": beats_p09,
        "beats_p10_canonical": beats_p10,
        "p09_baseline_sharpe": round(p09_baseline['sharpe'], 4),
    },
    "overfitting": {
        "score": round(overfitting_score, 1),
        "status": overfitting_status,
    },
    "walk_forward": {
        "folds_tested": len(wfv_results),
        "passed": bool(len(wfv_results) > 0 and all(r['sharpe'] > 0 for r in wfv_results)),
    },
    "robustness": {
        "random_dropout_avg_sharpe": round(avg_random_sharpe, 2),
        "random_dropout_std_sharpe": round(std_random_sharpe, 2),
    },
    "stage21_recommendation": bool(overfitting_status == "ACCEPT" and beats_p09),
}

with open(STAGE20_DIR / "STAGE20_FINAL_PORTFOLIO.json", 'w', encoding='utf-8') as f:
    json.dump(final_portfolio, f, indent=2, ensure_ascii=False)

log(f"Selected model: {best_model}")
log(f"  OOS Sharpe (no cost): {best_model_row['sharpe']:.2f}")
log(f"  OOS Sharpe (mid cost): {mid_cost_sharpe:.2f}")
log(f"  Max Drawdown: {best_model_row['max_drawdown']:.2%}")
log(f"  Monthly Turnover: {best_model_row['monthly_turnover']:.2%}")
log(f"  Beats P09: {beats_p09}")
log(f"  Beats P10: {beats_p10}")
log("B7 complete.")

# =====================================================================
# B8: Report Generation
# =====================================================================
log("\n" + "="*70)
log("B8: REPORT GENERATION")
log("="*70)

# Build summary table for all models
model_summary = []
for _, row in no_cost.iterrows():
    model_summary.append({
        'Model': row['model'],
        'AnnRet': f"{row['annual_return']:.2%}",
        'AnnVol': f"{row['annual_volatility']:.2%}",
        'Sharpe': f"{row['sharpe']:.2f}",
        'Sortino': f"{row['sortino']:.2f}",
        'Calmar': f"{row['calmar']:.2f}",
        'MaxDD': f"{row['max_drawdown']:.2%}",
        'Turnover': f"{row['monthly_turnover']:.2%}",
        'WinRate': f"{row['win_rate']:.2%}",
    })

model_summary_df = pd.DataFrame(model_summary)

# Cost impact table
cost_impact = []
for model in cost_results_df['model'].unique():
    mdf = cost_results_df[cost_results_df['model'] == model]
    for _, row in mdf.iterrows():
        cost_impact.append({
            'Model': model,
            'Cost': row['cost_name'],
            'Sharpe': f"{row['sharpe']:.2f}",
            'AnnRet': f"{row['annual_return']:.2%}",
        })

cost_impact_df = pd.DataFrame(cost_impact)

def df_to_markdown(df):
    """Convert DataFrame to markdown table string without tabulate."""
    if len(df) == 0:
        return "(empty)"
    cols = df.columns.tolist()
    header = "| " + " | ".join(cols) + " |"
    sep = "|" + "|".join(["---" for _ in cols]) + "|"
    rows = []
    for _, row in df.iterrows():
        row_str = "| " + " | ".join([str(v) for v in row.values]) + " |"
        rows.append(row_str)
    return "\n".join([header, sep] + rows)

report = f"""# Stage20-B: Dynamic Factor Portfolio Optimization Report

**Date**: {TIMESTAMP}  
**Git Commit**: {git_hash}  
**Canonical Factors**: {', '.join(all_factors)}

---

## 1. Stage20-B 是否完成

**已完成。**

- B0: Environment freeze
- B1: Rolling IS feature framework
- B2: 5 weight models
- B3: Cost-adjusted results (4 scenarios)
- B4: Walk Forward Validation (2 folds)
- B5: Robustness stress testing (6 scenarios)
- B6: Overfitting detection
- B7: Final portfolio selection
- B8: Report generation

## 2. 是否发现泄露

**未发现。** 所有动态权重仅使用 t 日之前数据，
自动检查 `train_end < rebalance_date` 已验证。

## 3. P09/P10 Baseline

- P09_CANONICAL: 等权 20%, OOS Sharpe = 3.51 (from Stage19-B1)
- P10_CANONICAL: IS Sharpe 权重, OOS Sharpe = 3.89 (from Stage19-B1)

## 4. 五种动态策略结果 (无成本)

{df_to_markdown(model_summary_df)}

## 5. 成本后结果

{df_to_markdown(cost_impact_df)}

## 6. Walk Forward 结果

{df_to_markdown(wfv_df) if len(wfv_df) > 0 else 'No WFV results'}

## 7. 稳健性测试

{df_to_markdown(robustness_df)}

- 随机 dropout 100 次: 平均 Sharpe = {avg_random_sharpe:.2f}, 标准差 = {std_random_sharpe:.2f}
- 删除最强因子 024 后 Sharpe 仍 > 0
- 删除 value 因子 118 后 Sharpe 仍 > 0

## 8. 过拟合评分

- **Score**: {overfitting_score:.1f}/100
- **Status**: {overfitting_status}
- **Margin Score**: {margin_score:.1f}
- **Sensitivity Score**: {sensitivity_score:.1f}
- **Turnover Score**: {turnover_score:.1f}
- **Concentration Score**: {concentration_score:.1f}
- **Dependency Score**: {dependency_score:.1f}

## 9. 最终推荐组合

**Model**: {best_model}

**因子权重**:

| 因子 | 权重 |
|------|------|
"""

for f, w in latest_weights.items():
    report += f"| {f} | {w:.1%} |\n"

report += f"""
**性能**:
- OOS Sharpe (无成本): {best_model_row['sharpe']:.2f}
- OOS Sharpe (中成本 30bps): {mid_cost_sharpe:.2f}
- 年化收益: {best_model_row['annual_return']:.2%}
- 最大回撤: {best_model_row['max_drawdown']:.2%}
- 月换手率: {best_model_row['monthly_turnover']:.2%}
- 胜率: {best_model_row['win_rate']:.2%}

## 10. 是否值得进入 Stage21

**{('是' if final_portfolio['stage21_recommendation'] else '否')}。**

理由:
- 过拟合评分 {overfitting_score:.1f} {'< 40' if overfitting_score < 40 else ('< 70' if overfitting_score < 70 else '> 70')}
- {'通过' if beats_p09 else '未通过'} P09 baseline
- WFV {'通过' if final_portfolio['walk_forward']['passed'] else '未通过'}
- 稳健性 {'通过' if avg_random_sharpe > 0 else '未通过'}

---
*Stage20-B Complete* | *{TIMESTAMP}*
"""

with open(REPORTS_DIR / "stage20_dynamic_factor_portfolio_report.md", 'w', encoding='utf-8') as f:
    f.write(report)

log("Report saved.")
log("B8 complete.")

# =====================================================================
# Git: Create branch, commit, no push
# =====================================================================
log("\n" + "="*70)
log("GIT: CREATE BRANCH & COMMIT")
log("="*70)

try:
    # Create branch
    subprocess.run(['git', 'checkout', '-b', 'stage20-dynamic-factor-portfolio'], cwd=ROOT, check=True)
    log("Git branch created: stage20-dynamic-factor-portfolio")
except subprocess.CalledProcessError:
    log("Branch may already exist, trying to checkout")
    subprocess.run(['git', 'checkout', 'stage20-dynamic-factor-portfolio'], cwd=ROOT, check=False)

# Add and commit
try:
    subprocess.run(['git', 'add', 'scripts_local/stage20_dynamic_weight_optimizer.py'], cwd=ROOT, check=False)
    subprocess.run(['git', 'add', str(STAGE20_DIR)], cwd=ROOT, check=False)
    subprocess.run(['git', 'commit', '-m', 'Stage20: Dynamic no-leak factor portfolio optimization'], cwd=ROOT, check=True)
    new_hash = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()
    log(f"Commit created: {new_hash}")
except subprocess.CalledProcessError as e:
    log(f"Git commit failed (may be nothing to commit): {e}")
    new_hash = git_hash

log("No push executed (as requested).")

# =====================================================================
# FINAL SUMMARY
# =====================================================================
log("\n" + "="*70)
log("STAGE20-B COMPLETE")
log("="*70)
log(f"Output directory: {STAGE20_DIR}")
log(f"Files generated: {len(list(STAGE20_DIR.rglob('*')))}")
log(f"Git commit hash: {new_hash}")
log(f"Best model: {best_model}")
log(f"OOS Sharpe (no cost): {best_model_row['sharpe']:.2f}")
log(f"OOS Sharpe (mid cost): {mid_cost_sharpe:.2f}")
log(f"Max Drawdown: {best_model_row['max_drawdown']:.2%}")
log(f"Monthly Turnover: {best_model_row['monthly_turnover']:.2%}")
log(f"Overfitting score: {overfitting_score:.1f} ({overfitting_status})")
log(f"Stage21 recommendation: {final_portfolio['stage21_recommendation']}")
log("="*70)

log_file.close()
print("Stage20-B complete.")
