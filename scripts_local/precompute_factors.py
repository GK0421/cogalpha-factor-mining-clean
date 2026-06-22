#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Precompute slow factors for Stage18-D lowmem evaluation.
This script vectorizes common .apply() patterns to avoid slow Python loops.
"""
import sys, time, gc
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, r'D:\workspace\cogalpha-factor-mining-clean\scripts_local')
from evolution_stage18_direction_oos_validation import load_panel_columns, load_factor_definitions

root = Path(r'D:\workspace\cogalpha-factor-mining-clean')
stage18 = root / 'runs' / 'teajoin_stage18_direction_oos_validation_20260622_1253'

# Load direction map to know which 107 factors to process
dir_map = pd.read_csv(stage18 / 'factor_direction_map.csv')
dir_map = dict(zip(dir_map['factor_id'], dir_map['direction_multiplier']))

# Load all factor definitions
factors = load_factor_definitions(root)
factors = [f for f in factors if f.get('factor_id') in dir_map]
print(f"Total factors to precompute: {len(factors)}")

# Load panel
needed_cols = ['symbol', 'trade_date', 'open', 'high', 'low', 'close', 'pre_close', 
               'pct_chg', 'vol', 'amount', 'basic_turnover_rate', 'basic_pe', 
               'basic_pb', 'basic_total_mv', 'basic_circ_mv']
df = load_panel_columns(root, cols=needed_cols)
df['trade_date'] = pd.to_datetime(df['trade_date'])
df['symbol'] = df['symbol'].astype('category')

# Precompute common derived series that many factors need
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
turnover = df['basic_turnover_rate']
pe = df['basic_pe']
pb = df['basic_pb']
total_mv = df['basic_total_mv']
circ_mv = df['basic_circ_mv']

# Precompute pct_change for close (used by many factors)
close_pct = pct  # already available

# Precompute common rolling stats
print("Precomputing common rolling stats...")
rolling_mean_5 = g['close'].transform(lambda x: x.rolling(5).mean())
rolling_mean_10 = g['close'].transform(lambda x: x.rolling(10).mean())
rolling_mean_20 = g['close'].transform(lambda x: x.rolling(20).mean())
rolling_mean_60 = g['close'].transform(lambda x: x.rolling(60).mean())
rolling_std_5 = g['close'].transform(lambda x: x.rolling(5).std())
rolling_std_10 = g['close'].transform(lambda x: x.rolling(10).std())
rolling_std_20 = g['close'].transform(lambda x: x.rolling(20).std())
rolling_std_60 = g['close'].transform(lambda x: x.rolling(60).std())
rolling_max_5 = g['close'].transform(lambda x: x.rolling(5).max())
rolling_max_10 = g['close'].transform(lambda x: x.rolling(10).max())
rolling_max_20 = g['close'].transform(lambda x: x.rolling(20).max())
rolling_max_60 = g['close'].transform(lambda x: x.rolling(60).max())
rolling_min_20 = g['close'].transform(lambda x: x.rolling(20).min())
rolling_min_60 = g['close'].transform(lambda x: x.rolling(60).min())

# Precompute RSI-like proxies (vectorized)
print("Precomputing RSI proxies...")
for window in [5, 10, 20, 60]:
    pos_sum = g['close'].transform(lambda x: x.pct_change().clip(lower=0).rolling(window).sum())
    abs_sum = g['close'].transform(lambda x: x.pct_change().abs().rolling(window).sum())
    rsi = (pos_sum / abs_sum.replace(0, np.nan)).fillna(0.5)
    df[f'__rsi_proxy_{window}d'] = rsi

# Precompute volatility_range (vectorized)
print("Precomputing volatility ranges...")
df['__range_ratio'] = ((high - low) / close).replace([np.inf, -np.inf], np.nan)
for window in [20, 30, 60, 120]:
    vol_range = g['__range_ratio'].transform(lambda x: x.rolling(window).mean())
    df[f'__vol_range_{window}d'] = vol_range

# Precompute other slow factors
print("Precomputing other slow factors...")
# earnings_yield_inverse: 1 / basic_pe
inv_pe = 1 / pe.replace(0, np.nan)
df['__earnings_yield_inv'] = inv_pe

# pe_inverse: -1 * clip(1/basic_pe, -1, 1)
df['__pe_inv'] = -1 * np.clip(1 / pe.replace(0, np.nan), -1, 1)

# pe_inverse_zscore
inv_pe_clip = (1 / pe.replace(0, np.nan)).clip(lower=1e-8)
df['__pe_inv_zscore'] = (inv_pe_clip - inv_pe_clip.rolling(20).mean()) / inv_pe_clip.rolling(20).std().replace(0, np.nan)

# fundamental_momentum: basic_total_mv / basic_total_mv.shift(19) - 1
mv_shift = g['basic_total_mv'].shift(19)
df['__fundamental_momentum'] = total_mv / mv_shift.replace(0, np.nan) - 1

# turnover_reversal_3d: -close.pct_change(3).shift(2)
df['__turnover_reversal_3d'] = -close.pct_change(3).shift(2)

# volume_price_correlation groupby
df['__vol_price_corr'] = g.apply(lambda x: x['vol'].rolling(20).corr(x['pct_chg'].clip(-1, 1))).reset_index(level=0, drop=True)

# Precompute amihud_illiquidity
df['__amihud'] = g.apply(lambda x: (abs(x['pct_chg']) / x['amount']).rolling(20).mean()).reset_index(level=0, drop=True)

# Precompute price_impact
df['__price_impact_5d'] = g.apply(lambda x: (abs(x['pct_chg']) / x['vol']).rolling(5).mean()).reset_index(level=0, drop=True)
df['__price_impact_10d'] = g.apply(lambda x: (abs(x['pct_chg']) / x['vol']).rolling(10).mean()).reset_index(level=0, drop=True)
df['__price_impact_20d'] = g.apply(lambda x: (abs(x['pct_chg']) / x['vol']).rolling(20).mean()).reset_index(level=0, drop=True)

# Precompute groupby apply factors that are slow
print("Precomputing groupby apply factors...")

# max_drawdown series
for window in [5, 10, 20, 60]:
    max_dd = g['close'].transform(lambda x: (x / x.rolling(window).max() - 1).rolling(window).min())
    df[f'__max_dd_{window}d'] = max_dd

# adx_proxy
for window in [10, 20, 60]:
    adx = g['close'].transform(lambda x: (x.pct_change().abs().rolling(window).mean() / (x.rolling(window).max() - x.rolling(window).min()).replace(0, np.nan))).shift(1)
    df[f'__adx_proxy_{window}d'] = adx

# bid_ask_proxy
for window in [5, 10, 20]:
    ba = g['close'].transform(lambda x: (x.pct_change().abs() / x).rolling(window).mean()).shift(1)
    df[f'__bid_ask_proxy_{window}d'] = ba

# gap_std
for window in [5, 10, 20]:
    gs = g['open'].transform(lambda x: (x / x.shift(1) - 1).rolling(window).std()).shift(1)
    df[f'__gap_std_{window}d'] = gs

# volatility_skew
for window in [5, 10, 20, 60]:
    skew = g['close'].transform(lambda x: x.pct_change().rolling(window).skew()).shift(1)
    df[f'__vol_skew_{window}d'] = skew

# ma_cross
for short, long in [(5,20), (5,60), (10,20), (10,60)]:
    ma_s = g['close'].transform(lambda x: x.rolling(short).mean()).shift(1)
    ma_l = g['close'].transform(lambda x: x.rolling(long).mean()).shift(1)
    df[f'__ma_cross_{short}_{long}'] = ma_s / ma_l - 1

# price_deviation
for window in [5, 10, 20, 60]:
    ma = g['close'].transform(lambda x: x.rolling(window).mean()).shift(1)
    std = g['close'].transform(lambda x: x.rolling(window).std()).shift(1)
    df[f'__price_dev_{window}d'] = (close - ma) / std.replace(0, np.nan)

# reversal_max
for window in [1, 2, 3, 5, 10, 15, 20]:
    rmax = g['high'].transform(lambda x: x.rolling(window).max()).shift(1) / close - 1
    df[f'__reversal_max_{window}d'] = -rmax

# close_to_high/low
for window in [20]:
    df[f'__close_to_high_{window}d'] = close / g['close'].transform(lambda x: x.rolling(window).max()).shift(1)
    df[f'__close_to_low_{window}d'] = close / g['close'].transform(lambda x: x.rolling(window).min()).shift(1)

# volume_turnover_ratio
for window in [5, 10, 20, 60]:
    df[f'__vol_turnover_{window}d'] = vol / g['vol'].transform(lambda x: x.rolling(window).mean()).shift(1)

# volume_trend
for short, long in [(5,15), (10,30), (20,60), (60,180)]:
    ma_s = g['vol'].transform(lambda x: x.rolling(short).mean()).shift(1)
    ma_l = g['vol'].transform(lambda x: x.rolling(long).mean()).shift(1)
    df[f'__vol_trend_{short}_{long}'] = ma_s / ma_l.replace(0, np.nan)

# dollar_volume
for window in [5, 10, 20, 60]:
    df[f'__dollar_vol_{window}d'] = g['amount'].transform(lambda x: x.rolling(window).mean()).shift(1)

# turnover_ma
for window in [5, 10, 20, 60]:
    df[f'__turnover_ma_{window}d'] = g['basic_turnover_rate'].transform(lambda x: x.rolling(window).mean()).shift(1)

# pe_trend
for window in [5, 10, 20]:
    df[f'__pe_trend_{window}d'] = g['basic_pe'].transform(lambda x: x.pct_change(window)).shift(1)

# pe_1m_change
for window in [20]:
    df[f'__pe_change_{window}d'] = pe.pct_change(window)

# pb_inverse
for window in [5]:
    df['__pb_inv'] = 1 / pb.replace(0, np.nan)

# mom_vol_adj
for window in [20]:
    mom = close.pct_change(window).shift(1)
    vol_ = g['close'].transform(lambda x: x.pct_change().rolling(window).std()).shift(1)
    df['__mom_vol_adj'] = mom / vol_.replace(0, np.nan)

# price_volume_divergence
for window in [20]:
    price_mom = close.pct_change(window).shift(1)
    vol_mom = g['vol'].transform(lambda x: x.pct_change(window)).shift(1)
    df['__pv_divergence'] = price_mom - vol_mom

# abnormal_volume
for window in [20]:
    ma = g['vol'].transform(lambda x: x.rolling(window).mean()).shift(1)
    std = g['vol'].transform(lambda x: x.rolling(window).std()).shift(1)
    df['__abnormal_vol'] = (vol - ma) / std.replace(0, np.nan)

# intraday_return
for window in [1]:
    df['__intraday_ret'] = close / open_ - 1

# intraday_range
for window in [1]:
    df['__intraday_range'] = (high - low) / close

# upper_shadow
for window in [1]:
    df['__upper_shadow'] = (high - pd.concat([close, open_], axis=1).max(axis=1)) / (high - low).replace(0, np.nan)

# lower_shadow
for window in [1]:
    df['__lower_shadow'] = (pd.concat([close, open_], axis=1).min(axis=1) - low) / (high - low).replace(0, np.nan)

# gap
for window in [1]:
    df['__gap'] = open_ / pre_close - 1

# short_term_price_reversal
for window in [1]:
    df['__short_term_price_rev'] = -(close - open_) / (high - low).clip(lower=1e-8)

# volume_weighted_price_momentum_20d
for window in [20]:
    df['__vwap_mom_20d'] = close.rolling(window).mean() / (amount / vol).rolling(window).mean().replace(0, np.nan)

# volatility_ratio
for window in [10]:
    df['__vol_ratio'] = (high - low).rolling(window).std() / close.rolling(window).std().replace(0, np.nan)

# volume_ratio_to_ma5
for window in [5]:
    df['__vol_ratio_ma5'] = vol / vol.rolling(window).mean().replace(0, np.nan)

# volatility_of_volume_ratio_10d
for window in [10]:
    df['__vol_of_vol_ratio'] = vol.rolling(window).std() / vol.rolling(window).mean().replace(0, np.nan)

# pe_to_pb_ratio
for window in [10]:
    pe_ma = g['basic_pe'].transform(lambda x: x.rolling(window).mean())
    pb_ma = g['basic_pb'].transform(lambda x: x.rolling(window).mean()).replace(0, np.nan)
    df['__pe_pb_ratio'] = pe_ma / pb_ma

# price_to_book_ratio_reversal_5d
for window in [5]:
    df['__pb_rev_5d'] = -pb.pct_change(window)

# float_ratio, free_float_ratio
for window in [1]:
    df['__float_ratio'] = df.get('basic_float_share', pd.Series(np.nan, index=df.index)) / df.get('basic_total_share', pd.Series(1, index=df.index)).replace(0, np.nan)
    df['__free_float_ratio'] = df.get('basic_free_share', pd.Series(np.nan, index=df.index)) / df.get('basic_total_share', pd.Series(1, index=df.index)).replace(0, np.nan)

# log_market_cap, log_circ_mv
for window in [1]:
    df['__log_total_mv'] = np.log(total_mv.replace(0, np.nan))
    df['__log_circ_mv'] = np.log(circ_mv.replace(0, np.nan))

# close_to_high_20d
for window in [20]:
    df['__close_to_high_20d'] = close / g['close'].transform(lambda x: x.rolling(window).max()).shift(1)

# close_to_low_20d
for window in [20]:
    df['__close_to_low_20d'] = close / g['close'].transform(lambda x: x.rolling(window).min()).shift(1)

# Save precomputed factors
print("Saving precomputed factors...")
precompute_path = stage18 / 'precomputed_factors_lowmem.parquet'
# Only save the precomputed columns plus symbol and trade_date
cols_to_save = ['symbol', 'trade_date'] + [c for c in df.columns if c.startswith('__')]
df[cols_to_save].to_parquet(precompute_path, index=False)
print(f"Saved precomputed factors to {precompute_path}")
print(f"Shape: {df[cols_to_save].shape}")
print(f"Columns: {cols_to_save}")
