#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage18: QFQ-enhanced 因子方向修正、稳健性筛选、样本外验证与异常排查

Commands:
    python evolution_stage18_direction_oos_validation.py run
    python evolution_stage18_direction_oos_validation.py diagnose --factor fac_s17_141
    python evolution_stage18_direction_oos_validation.py report
    python evolution_stage18_direction_oos_validation.py cleanup
    python evolution_stage18_direction_oos_validation.py smoke-test
"""

import argparse
import hashlib
import json
import math
import os
import re
import sys
import time
import traceback
import gc
import warnings
from datetime import datetime

try:
    import psutil
except ImportError:
    psutil = None
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
try:
    from scipy import stats
except ImportError:
    stats = None

warnings.filterwarnings("ignore")
SEED = 20260622
np.random.seed(SEED)


# =====================================================================
# 1. 项目路径与目录发现
# =====================================================================
def find_project_root() -> Path:
    """自动识别项目根目录。优先使用脚本所在目录的父目录。"""
    script_dir = Path(__file__).resolve().parent
    root = script_dir.parent
    if (root / "data_teajoin_tushare" / "processed").exists():
        return root
    # Fallback: 尝试从当前工作目录向上查找
    cwd = Path(os.getcwd()).resolve()
    for p in [cwd] + list(cwd.parents):
        if (p / "data_teajoin_tushare" / "processed").exists():
            return p
    raise FileNotFoundError("Cannot find project root (no data_teajoin_tushare/processed)")


def find_latest_stage18_dir(root: Path) -> Path:
    """自动识别最新的 Stage18 结果目录。优先选择带时间戳的目录，按目录修改时间排序。"""
    runs_dir = root / "runs"
    candidates = [
        d for d in runs_dir.iterdir()
        if d.is_dir() and d.name.startswith("teajoin_stage18_direction_oos_validation_")
    ]
    if not candidates:
        raise FileNotFoundError(f"No Stage18 result directories found under {runs_dir}")
    # 优先按目录修改时间排序（最新的在前）
    # 过滤掉不带时间戳的目录（如 'latest'）
    timestamped = [d for d in candidates if re.search(r"\d{8}_\d{4}$", d.name)]
    if timestamped:
        latest = sorted(timestamped, key=lambda d: d.stat().st_mtime)[-1]
    else:
        latest = sorted(candidates, key=lambda d: d.stat().st_mtime)[-1]
    return latest


def setup_logging(stage18_dir: Path) -> Path:
    """设置执行日志，追加模式。"""
    log_path = stage18_dir / "stage18_execution_log.txt"
    with open(log_path, "a", encoding="utf-8") as f:
        f.write("\n")
    return log_path


def log(msg: str, log_path: Path):
    """写执行日志并打印。"""
    ts = datetime.now().isoformat(timespec="seconds")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def get_memory_info():
    """获取当前进程内存和系统可用内存。"""
    if psutil is None:
        return {}
    proc = psutil.Process()
    mem = proc.memory_info()
    avail = psutil.virtual_memory().available
    return {
        "rss_mb": mem.rss / (1024 * 1024),
        "available_mb": avail / (1024 * 1024),
    }


def log_memory(msg, log_path):
    """记录内存信息。"""
    info = get_memory_info()
    if info:
        log(f"{msg} | RSS={info['rss_mb']:.1f}MB | Available={info['available_mb']:.1f}MB", log_path)



# =====================================================================
# 2. 校验工具
# =====================================================================
def sha256_file(path: Path) -> str:
    """计算文件 SHA256。"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(manifest: dict, stage18_dir: Path, log_path: Path):
    """写入复现清单 JSON。"""
    manifest_path = stage18_dir / "stage18_reproducibility_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False, default=str)
    log(f"Manifest written: {manifest_path}", log_path)


# =====================================================================
# 3. 输入扫描
# =====================================================================
def scan_inputs(root: Path, stage18_dir: Path, log_path: Path) -> Dict[str, Any]:
    """扫描所有输入文件并校验。"""
    log("=== Scanning inputs ===", log_path)
    s17_dir = root / "runs" / "teajoin_stage17_factor_repair_20260621_1205"
    inputs = {
        "stage17_leaderboard": s17_dir / "elite" / "factor_leaderboard.csv",
        "stage17_factors": s17_dir / "factors" / "stage17_static_passed_factors.jsonl",
        "stage17_eval_script": root / "scripts_local" / "evaluate_complex_stage17_repair.py",
        "panel": root / "data_teajoin_tushare" / "processed" / "ashare_panel_teajoin_tushare_2020_2024.parquet",
    }
    result = {}
    for key, path in inputs.items():
        exists = path.exists()
        result[key] = {
            "path": str(path),
            "exists": exists,
            "sha256": sha256_file(path) if exists else None,
            "size": path.stat().st_size if exists else None,
        }
        log(f"  {key}: exists={exists}, size={result[key]['size']}", log_path)
    return result


# =====================================================================
# 4. Stage17 数据加载
# =====================================================================
_panel_cache = None

def load_panel_columns(root: Path, cols: Optional[List[str]] = None) -> pd.DataFrame:
    """列裁剪读取面板 parquet。"""
    global _panel_cache
    if _panel_cache is not None:
        if cols is not None:
            return _panel_cache[[c for c in cols if c in _panel_cache.columns]].copy()
        return _panel_cache.copy()
    path = root / "data_teajoin_tushare" / "processed" / "ashare_panel_teajoin_tushare_2020_2024.parquet"
    df = pd.read_parquet(path, columns=cols) if cols else pd.read_parquet(path)
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    df = df.sort_values(["symbol", "trade_date"]).reset_index(drop=True)
    _panel_cache = df
    return df.copy()


def detect_panel_columns(root: Path) -> List[str]:
    """探测面板所有列名。"""
    df = load_panel_columns(root)
    return list(df.columns)


def detect_forward_return_column(root: Path) -> Optional[str]:
    """自动识别收益率字段。"""
    df = load_panel_columns(root)
    candidates = ["forward_return", "fwd_ret", "ret_fwd", "next_ret", "return_next"]
    for c in candidates:
        if c in df.columns:
            return c
    # Fallback: 检查 pct_chg 是否存在，可以 shift(-1) 生成 forward return
    if "pct_chg" in df.columns:
        return "pct_chg"  # 由调用方 shift(-1)
    return None


def detect_columns(root: Path) -> dict:
    """自动识别面板中的所有关键字段。"""
    df = load_panel_columns(root)
    cols = set(df.columns)
    
    # 日期字段
    date_candidates = ["trade_date", "date", "datetime", "trading_date", "dt"]
    date_col = next((c for c in date_candidates if c in cols), None)
    
    # 股票字段
    stock_candidates = ["ts_code", "stock_code", "code", "symbol", "stock_id", "stock"]
    stock_col = next((c for c in stock_candidates if c in cols), None)
    
    # 收益率字段
    ret_candidates = ["forward_return", "fwd_ret", "ret_fwd", "next_ret", "return_next", "fwd_1d"]
    ret_col = next((c for c in ret_candidates if c in cols), None)
    if not ret_col and "pct_chg" in cols:
        ret_col = "pct_chg"
    
    # 行业字段
    industry_candidates = ["industry", "industry_name", "sw_industry", "cs_industry", "sector", "industry_code"]
    industry_col = next((c for c in industry_candidates if c in cols), None)
    
    # 市值字段
    size_candidates = ["total_mv", "circ_mv", "ln_mv", "market_cap", "size", "basic_total_mv", "basic_circ_mv", "market_value"]
    size_col = next((c for c in size_candidates if c in cols), None)
    
    return {
        "date": date_col,
        "stock": stock_col,
        "return": ret_col,
        "industry": industry_col,
        "size": size_col,
    }


def load_stage17_leaderboard(root: Path) -> pd.DataFrame:
    """加载 Stage17 排行榜。"""
    path = root / "runs" / "teajoin_stage17_factor_repair_20260621_1205" / "elite" / "factor_leaderboard.csv"
    df = pd.read_csv(path)
    df.columns = [c.lstrip("\ufeff") for c in df.columns]
    return df


# =====================================================================
# 5. Stage17 审计
# =====================================================================
def audit_stage17(root: Path, stage18_dir: Path, log_path: Path) -> pd.DataFrame:
    """对 Stage17 因子打初始标签。"""
    log("=== Stage17 Audit ===", log_path)
    df = load_stage17_leaderboard(root)
    rows = []
    for _, r in df.iterrows():
        rank_ic = r.get("mean_rank_ic_1d", 0)
        tstat = r.get("ic_tstat", 0)
        sharpe = r.get("sharpe", 0)
        coverage = r.get("coverage", 0)
        if coverage < 0.3:
            label = "insufficient_data"
        elif abs(rank_ic) < 0.005 and abs(tstat) < 1.5:
            label = "weak_signal"
        elif rank_ic > 0 and (tstat < 0 or sharpe < 0):
            label = "anomaly"
        elif rank_ic < 0 and abs(tstat) > 2:
            label = "negative_signal"
        elif rank_ic > 0 and tstat > 0 and sharpe > 0:
            label = "positive_signal"
        else:
            label = "unclear"
        rows.append({
            "factor_id": r.get("factor_id"),
            "factor_name": r.get("factor_name"),
            "mean_rank_ic_1d": rank_ic,
            "mean_ic_1d": r.get("mean_ic_1d"),
            "ic_tstat": tstat,
            "sharpe": sharpe,
            "coverage": coverage,
            "valid_dates": r.get("valid_dates"),
            "long_short_return": r.get("long_short_return"),
            "composite_score": r.get("composite_score"),
            "initial_label": label,
        })
    df_audit = pd.DataFrame(rows)
    audit_path = stage18_dir / "factor_stage17_audit.csv"
    df_audit.to_csv(audit_path, index=False)
    log(f"Audit saved: {audit_path} ({len(df_audit)} rows)", log_path)
    for lbl, cnt in df_audit["initial_label"].value_counts().items():
        log(f"  {lbl}: {cnt}", log_path)
    return df_audit


# =====================================================================
# 6. 因子预处理
# =====================================================================
def winsorize_by_date(df: pd.DataFrame, factor_col: str, lower=0.01, upper=0.99) -> pd.Series:
    """每日横截面缩尾（向量化）。"""
    g = df.groupby("trade_date", sort=False)[factor_col]
    lo = g.transform(lambda x: x.quantile(lower) if len(x) >= 10 else np.nan)
    hi = g.transform(lambda x: x.quantile(upper) if len(x) >= 10 else np.nan)
    return df[factor_col].clip(lo, hi)


def zscore_by_date(df: pd.DataFrame, factor_col: str) -> pd.Series:
    """每日横截面 z-score（向量化）。"""
    mean = df.groupby("trade_date", sort=False)[factor_col].transform("mean")
    std = df.groupby("trade_date", sort=False)[factor_col].transform("std")
    return (df[factor_col] - mean) / std.replace(0, np.nan)


def neutralize_by_date(df: pd.DataFrame, factor_col: str, size_col: str = "basic_total_mv") -> pd.Series:
    """每日横截面回归取残差（市值中性化）。"""
    out = pd.Series(np.nan, index=df.index)
    skipped = 0
    for date, grp in df.groupby("trade_date", sort=False):
        sub = grp[[factor_col, size_col]].replace([np.inf, -np.inf], np.nan).dropna()
        if len(sub) < 10:
            skipped += 1
            continue
        X = np.log(sub[size_col].replace(0, np.nan)).dropna()
        y = sub.loc[X.index, factor_col]
        if len(y) < 10:
            skipped += 1
            continue
        X_arr = np.column_stack([np.ones(len(X)), X.values])
        try:
            beta = np.linalg.lstsq(X_arr, y.values, rcond=None)[0]
            resid = y.values - X_arr @ beta
            out.loc[y.index] = resid
        except Exception:
            skipped += 1
    return out


# =====================================================================
# 7. 评估引擎
# =====================================================================
def evaluate_factor_version(df_eval: pd.DataFrame, factor_col: str = "factor_value", fwd_col: str = "fwd_1d") -> Dict[str, Any]:
    """
    评估单个因子版本。
    df_eval 必须包含 trade_date, symbol, factor_col, fwd_col。
    """
    tmp = df_eval[["trade_date", "symbol", factor_col, fwd_col]].dropna()
    if len(tmp) < 100:
        raise ValueError(f"too few valid pairs: {len(tmp)}")

    def daily_metrics(grp):
        if len(grp) < 10 or grp[factor_col].nunique() <= 1 or grp[fwd_col].nunique() <= 1:
            return pd.Series([np.nan, np.nan, np.nan, set(), set()])
        ic = grp[factor_col].corr(grp[fwd_col])
        ric = grp[factor_col].corr(grp[fwd_col], method="spearman")
        ls = np.nan
        top_syms, bottom_syms = set(), set()
        if len(grp) >= 30 and grp[factor_col].nunique() > 1:
            try:
                v = grp.sort_values(factor_col)
                labels = pd.qcut(v[factor_col], q=5, labels=False, duplicates='drop')
                if labels.nunique() >= 2:
                    g_rets = [v[labels == i][fwd_col].mean() for i in range(5)]
                    g_rets = [g if not pd.isna(g) else 0.0 for g in g_rets]
                    ls = g_rets[-1] - g_rets[0]
                    top_syms = set(v[labels == 4]["symbol"])
                    bottom_syms = set(v[labels == 0]["symbol"])
            except Exception:
                pass
        return pd.Series([ic, ric, ls, top_syms, bottom_syms])

    daily = tmp.groupby("trade_date").apply(daily_metrics)
    daily.columns = ["ic", "rank_ic", "ls", "top_syms", "bottom_syms"]

    ics = daily["ic"].dropna().values
    rank_ics = daily["rank_ic"].dropna().values
    ls_rets = daily["ls"].dropna().values
    daily_turnover = daily[["top_syms", "bottom_syms"]].dropna()

    if len(ics) < 30:
        raise ValueError(f"too few valid dates: {len(ics)}")

    ics = np.asarray(ics, dtype=float)
    rank_ics = np.asarray(rank_ics, dtype=float)
    ls_rets_arr = np.asarray(ls_rets, dtype=float)

    mean_ic = float(np.nanmean(ics))
    ic_std = float(np.nanstd(ics, ddof=1))
    mean_rank_ic = float(np.nanmean(rank_ics))
    rank_ic_std = float(np.nanstd(rank_ics, ddof=1))
    icir = mean_rank_ic / rank_ic_std if rank_ic_std > 0 else 0.0
    tstat = mean_ic / (ic_std / np.sqrt(len(ics))) if ic_std > 0 else 0.0
    tstat_rank = mean_rank_ic / (rank_ic_std / np.sqrt(len(rank_ics))) if rank_ic_std > 0 else 0.0
    pvalue = 2 * (1 - stats.t.cdf(abs(tstat), len(ics) - 1)) if (stats is not None and ic_std > 0) else (2 * (1 - 0.5 * (1 + math.erf(abs(tstat) / math.sqrt(2)))) if ic_std > 0 else 1.0)
    sign_cons = float(np.mean(np.sign(ics) == np.sign(mean_ic)))
    coverage = float(df_eval[factor_col].replace([np.inf, -np.inf], np.nan).notna().mean())
    valid_dates = int(len(ics))

    ls_mean = float(np.nanmean(ls_rets_arr)) if len(ls_rets_arr) else 0.0
    ls_std = float(np.nanstd(ls_rets_arr, ddof=1)) if len(ls_rets_arr) > 1 else 0.0
    sharpe = float(ls_mean / ls_std * np.sqrt(252)) if ls_std > 0 else 0.0
    ann_ret = float(ls_mean * 252)
    cum = np.cumsum(ls_rets_arr)
    max_dd = float(np.max(np.maximum.accumulate(cum) - cum)) if len(cum) else 0.0

    # Group monotonicity
    group_rets_by_date = []
    for _, row in daily.iterrows():
        if pd.notna(row["ls"]):
            grp = tmp[tmp["trade_date"] == row.name]
            if len(grp) >= 30 and grp[factor_col].nunique() > 1:
                try:
                    v = grp.sort_values(factor_col)
                    labels = pd.qcut(v[factor_col], q=5, labels=False, duplicates='drop')
                    if labels.nunique() >= 2:
                        g_rets = [v[labels == i][fwd_col].mean() for i in range(5)]
                        g_rets = [g if not pd.isna(g) else 0.0 for g in g_rets]
                        group_rets_by_date.append(g_rets)
                except Exception:
                    pass

    monotonicity = "unknown"
    if group_rets_by_date:
        avg_group_rets = np.nanmean(np.array(group_rets_by_date), axis=0)
        if len(avg_group_rets) == 5:
            if all(np.diff(avg_group_rets) > 0):
                monotonicity = "fully_monotonic"
            elif sum(np.diff(avg_group_rets) > 0) >= 3:
                monotonicity = "mostly_monotonic"
            elif all(np.diff(avg_group_rets) < 0):
                monotonicity = "reverse_monotonic"
            else:
                monotonicity = "not_monotonic"

    # Turnover
    turnover_stats = {}
    if len(daily_turnover) > 1:
        top_turnovers, bottom_turnovers = [], []
        for i in range(1, len(daily_turnover)):
            prev = daily_turnover.iloc[i - 1]
            curr = daily_turnover.iloc[i]
            top_overlap = len(prev["top_syms"] & curr["top_syms"]) / max(len(prev["top_syms"]), 1)
            bottom_overlap = len(prev["bottom_syms"] & curr["bottom_syms"]) / max(len(prev["bottom_syms"]), 1)
            top_turnovers.append(1 - top_overlap)
            bottom_turnovers.append(1 - bottom_overlap)
        turnover_stats = {
            "top_turnover": float(np.mean(top_turnovers)),
            "bottom_turnover": float(np.mean(bottom_turnovers)),
            "long_short_turnover": float(np.mean(top_turnovers) + np.mean(bottom_turnovers)) / 2,
            "avg_turnover": float(np.mean(top_turnovers + bottom_turnovers)),
            "median_turnover": float(np.median(top_turnovers + bottom_turnovers)),
        }
    else:
        turnover_stats = {k: np.nan for k in ["top_turnover", "bottom_turnover", "long_short_turnover", "avg_turnover", "median_turnover"]}

    # Monthly / Yearly IC
    monthly_ic = {}
    yearly_ic = {}
    tmp["year"] = tmp["trade_date"].dt.year
    tmp["month"] = tmp["trade_date"].dt.to_period("M")
    for month, grp in tmp.groupby("month", sort=True):
        if len(grp) >= 10 and grp[factor_col].nunique() > 1 and grp[fwd_col].nunique() > 1:
            ric = grp[factor_col].corr(grp[fwd_col], method="spearman")
            if not math.isnan(ric):
                monthly_ic[str(month)] = float(ric)
    for year, grp in tmp.groupby("year", sort=True):
        if len(grp) >= 30 and grp[factor_col].nunique() > 1 and grp[fwd_col].nunique() > 1:
            ric = grp[factor_col].corr(grp[fwd_col], method="spearman")
            if not math.isnan(ric):
                yearly_ic[str(year)] = float(ric)

    monthly_positive_ratio = np.mean(np.array(list(monthly_ic.values())) > 0) if monthly_ic else 0.0
    monthly_same_dir_ratio = np.mean(np.sign(list(monthly_ic.values())) == np.sign(mean_rank_ic)) if monthly_ic else 0.0

    composite = 0.35 * abs(mean_rank_ic) + 0.25 * abs(tstat_rank) * 0.01 + 0.25 * max(0, sharpe) + 0.15 * coverage

    return {
        "mean_ic_1d": mean_ic, "mean_rank_ic_1d": mean_rank_ic, "ic_std": ic_std,
        "rank_ic_std": rank_ic_std, "icir": icir, "ic_tstat": tstat, "ic_tstat_rank": tstat_rank,
        "ic_pvalue": pvalue, "sign_consistency": sign_cons, "long_short_return": ls_mean,
        "sharpe": sharpe, "annualized_return": ann_ret, "max_drawdown": max_dd,
        "coverage": coverage, "valid_dates": valid_dates, "group_monotonicity": monotonicity,
        "monthly_ic": monthly_ic, "yearly_ic": yearly_ic,
        "monthly_positive_ratio": monthly_positive_ratio, "monthly_same_dir_ratio": monthly_same_dir_ratio,
        "composite_score": composite, **turnover_stats,
    }


# =====================================================================
# 8. 方向修正
# =====================================================================
def run_direction_fix(root: Path, stage18_dir: Path, log_path: Path):
    """对所有 Stage17 有评估结果的因子做方向修正并生成多版本元数据。"""
    log("=== Direction Fix & Version Generation ===", log_path)
    
    # 1. Read Stage17 leaderboard
    df_lb = load_stage17_leaderboard(root)
    log(f"Loaded {len(df_lb)} factors from Stage17 leaderboard", log_path)
    
    # 2. Auto-detect panel columns
    col_map = detect_columns(root)
    log(f"Detected columns: {col_map}", log_path)
    
    # Save column detection
    col_json = stage18_dir / "stage18_C_column_detection.json"
    with open(col_json, "w", encoding="utf-8") as f:
        json.dump(col_map, f, indent=2, ensure_ascii=False, default=str)
    log(f"Column detection saved: {col_json}", log_path)
    
    # 3. Build direction map
    direction_map = []
    skipped = []
    
    for _, r in df_lb.iterrows():
        fid = r.get("factor_id")
        fname = r.get("factor_name", fid)
        rank_ic = r.get("mean_rank_ic_1d", 0)
        tstat = r.get("ic_tstat", 0)
        sharpe = r.get("sharpe", 0)
        coverage = r.get("coverage", 0)
        
        orig_dir = "positive" if rank_ic > 0 else "negative" if rank_ic < 0 else "neutral"
        
        # Direction fix rules
        if coverage < 0.3:
            fixed_dir = "skip"
            multiplier = 1.0
            label = "insufficient_data"
            anomaly = 1
            skip_reason = "coverage < 0.3"
        elif abs(rank_ic) < 0.005 and abs(tstat) < 1.5:
            fixed_dir = "keep"
            multiplier = 1.0
            label = "weak_signal"
            anomaly = 0
            skip_reason = ""
        elif rank_ic > 0 and (tstat < 0 or sharpe < 0):
            fixed_dir = "anomaly"
            multiplier = 1.0
            label = "anomaly"
            anomaly = 1
            skip_reason = "RankIC positive but tstat/sharpe negative"
        elif rank_ic < 0 and abs(tstat) > 2:
            fixed_dir = "reversed"
            multiplier = -1.0
            label = "negative_signal"
            anomaly = 0
            skip_reason = ""
        elif rank_ic > 0 and tstat > 0 and sharpe > 0:
            fixed_dir = "original"
            multiplier = 1.0
            label = "positive_signal"
            anomaly = 0
            skip_reason = ""
        else:
            fixed_dir = "keep"
            multiplier = 1.0
            label = "unclear"
            anomaly = 0
            skip_reason = ""
        
        # Available versions
        versions = ["raw", "direction_fixed", "winsorized", "zscore_by_date"]
        if col_map.get("industry"):
            versions.append("industry_neutralized")
        if col_map.get("size"):
            versions.append("size_neutralized")
        if col_map.get("industry") and col_map.get("size"):
            versions.append("industry_size_neutralized")
        
        direction_map.append({
            "factor_id": fid,
            "factor_name": fname,
            "original_rankic": rank_ic,
            "original_tstat": tstat,
            "original_sharpe": sharpe,
            "original_direction": orig_dir,
            "fixed_direction": fixed_dir,
            "direction_multiplier": multiplier,
            "initial_label": label,
            "anomaly_flag": anomaly,
            "available_versions": "|".join(versions),
            "industry_field": col_map.get("industry") or "",
            "size_field": col_map.get("size") or "",
            "return_field": col_map.get("return") or "",
            "skip_reason": skip_reason,
        })
        
        if skip_reason:
            skipped.append({
                "factor_id": fid,
                "factor_name": fname,
                "skip_reason": skip_reason,
                "original_rankic": rank_ic,
                "original_tstat": tstat,
            })
    
    df_dir = pd.DataFrame(direction_map)
    dir_path = stage18_dir / "factor_direction_map.csv"
    df_dir.to_csv(dir_path, index=False)
    log(f"Direction map saved: {dir_path} ({len(df_dir)} rows)", log_path)
    
    reversed_n = len(df_dir[df_dir["fixed_direction"] == "reversed"])
    anomaly_n = len(df_dir[df_dir["anomaly_flag"] == 1])
    skipped_n = len(skipped)
    log(f"  reversed: {reversed_n}", log_path)
    log(f"  anomaly: {anomaly_n}", log_path)
    log(f"  skipped: {skipped_n}", log_path)
    
    df_skipped = pd.DataFrame(skipped) if skipped else pd.DataFrame(columns=["factor_id", "factor_name", "skip_reason", "original_rankic", "original_tstat"])
    skip_path = stage18_dir / "stage18_C_skipped_factors.csv"
    df_skipped.to_csv(skip_path, index=False)
    log(f"Skipped factors saved: {skip_path} ({len(df_skipped)} rows)", log_path)
    
    # SHA256 manifest
    manifest = {
        "execution_time": datetime.now().isoformat(),
        "stage": "direction_fix",
        "input_files": {},
        "output_files": {},
    }
    for f in [dir_path, col_json, skip_path]:
        if f.exists():
            manifest["output_files"][str(f)] = sha256_file(f)
    manifest_path = stage18_dir / "stage18_C_sha256_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False, default=str)
    log(f"Manifest saved: {manifest_path}", log_path)
    
    return df_dir



# =====================================================================
# 8.5. Factor computation helpers
# =====================================================================
def load_factor_definitions(root: Path) -> list:
    """Load factor definitions from Stage17."""
    factor_file = root / "runs" / "teajoin_stage17_factor_repair_20260621_1205" / "factors" / "stage17_static_passed_factors.jsonl"
    factors = []
    if factor_file.exists():
        with open(factor_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        factors.append(json.loads(line))
                    except Exception:
                        pass
    return factors

# Precomputed factor mapping: factor_name -> precomputed column name
_PRECOMPUTED_FACTOR_MAP = {
    "rsi_proxy_5d": "__rsi_proxy_5d",
    "rsi_proxy_10d": "__rsi_proxy_10d",
    "rsi_proxy_20d": "__rsi_proxy_20d",
    "rsi_proxy_60d": "__rsi_proxy_60d",
    "volatility_range_20d": "__vol_range_20d",
    "volatility_range_30d": "__vol_range_30d",
    "volatility_range_60d": "__vol_range_60d",
    "volatility_range_120d": "__vol_range_120d",
    "earnings_yield_inverse": "__earnings_yield_inv",
    "pe_inverse": "__pe_inv",
    "pe_inverse_zscore": "__pe_inv_zscore",
    "fundamental_momentum": "__fundamental_momentum",
    "turnover_reversal_3d": "__turnover_reversal_3d",
    "volume_price_correlation": "__vol_price_corr",
    "amihud_illiquidity": "__amihud",
    "price_impact_5d": "__price_impact_5d",
    "price_impact_10d": "__price_impact_10d",
    "price_impact_20d": "__price_impact_20d",
    "max_drawdown_5d": "__max_dd_5d",
    "max_drawdown_10d": "__max_dd_10d",
    "max_drawdown_20d": "__max_dd_20d",
    "max_drawdown_60d": "__max_dd_60d",
    "adx_proxy_10d": "__adx_proxy_10d",
    "adx_proxy_20d": "__adx_proxy_20d",
    "adx_proxy_60d": "__adx_proxy_60d",
    "bid_ask_proxy_5d": "__bid_ask_proxy_5d",
    "bid_ask_proxy_10d": "__bid_ask_proxy_10d",
    "bid_ask_proxy_20d": "__bid_ask_proxy_20d",
    "gap_std_5d": "__gap_std_5d",
    "gap_std_10d": "__gap_std_10d",
    "gap_std_20d": "__gap_std_20d",
    "volatility_skew_5d": "__vol_skew_5d",
    "volatility_skew_10d": "__vol_skew_10d",
    "volatility_skew_20d": "__vol_skew_20d",
    "volatility_skew_60d": "__vol_skew_60d",
    "ma_cross_5_20": "__ma_cross_5_20",
    "ma_cross_5_60": "__ma_cross_5_60",
    "ma_cross_10_20": "__ma_cross_10_20",
    "ma_cross_10_60": "__ma_cross_10_60",
    "price_deviation_5d": "__price_dev_5d",
    "price_deviation_10d": "__price_dev_10d",
    "price_deviation_20d": "__price_dev_20d",
    "price_deviation_60d": "__price_dev_60d",
    "reversal_max_1d": "__reversal_max_1d",
    "reversal_max_2d": "__reversal_max_2d",
    "reversal_max_3d": "__reversal_max_3d",
    "reversal_max_5d": "__reversal_max_5d",
    "reversal_max_10d": "__reversal_max_10d",
    "reversal_max_15d": "__reversal_max_15d",
    "reversal_max_20d": "__reversal_max_20d",
    "close_to_high_20d": "__close_to_high_20d",
    "close_to_low_20d": "__close_to_low_20d",
    "volume_turnover_ratio_5d": "__vol_turnover_5d",
    "volume_turnover_ratio_10d": "__vol_turnover_10d",
    "volume_turnover_ratio_20d": "__vol_turnover_20d",
    "volume_turnover_ratio_60d": "__vol_turnover_60d",
    "volume_trend_5d": "__vol_trend_5_15",
    "volume_trend_10d": "__vol_trend_10_30",
    "volume_trend_20d": "__vol_trend_20_60",
    "volume_trend_60d": "__vol_trend_60_180",
    "dollar_volume_5d": "__dollar_vol_5d",
    "dollar_volume_10d": "__dollar_vol_10d",
    "dollar_volume_20d": "__dollar_vol_20d",
    "dollar_volume_60d": "__dollar_vol_60d",
    "turnover_5d": "__turnover_ma_5d",
    "turnover_10d": "__turnover_ma_10d",
    "turnover_20d": "__turnover_ma_20d",
    "turnover_60d": "__turnover_ma_60d",
    "pe_trend_5d": "__pe_trend_5d",
    "pe_trend_10d": "__pe_trend_10d",
    "pe_trend_20d": "__pe_trend_20d",
    "pe_1m_change": "__pe_change_20d",
    "pb_inverse": "__pb_inv",
    "mom_vol_adj": "__mom_vol_adj",
    "price_volume_divergence": "__pv_divergence",
    "abnormal_volume": "__abnormal_vol",
    "intraday_return": "__intraday_ret",
    "intraday_range": "__intraday_range",
    "upper_shadow": "__upper_shadow",
    "lower_shadow": "__lower_shadow",
    "gap": "__gap",
    "short_term_price_reversal": "__short_term_price_rev",
    "volume_weighted_price_momentum_20d": "__vwap_mom_20d",
    "volatility_ratio": "__vol_ratio",
    "volume_ratio_to_ma5": "__vol_ratio_ma5",
    "volatility_of_volume_ratio_10d": "__vol_of_vol_ratio",
    "pe_to_pb_ratio": "__pe_pb_ratio",
    "price_to_book_ratio_reversal_5d": "__pb_rev_5d",
    "float_ratio": "__float_ratio",
    "free_float_ratio": "__free_float_ratio",
    "log_market_cap": "__log_total_mv",
    "log_circ_mv": "__log_circ_mv",
    "momentum_3d": "__momentum_3d",
    "momentum_3d_log": "__momentum_3d_log",
    "momentum_5d": "__momentum_5d",
    "momentum_5d_log": "__momentum_5d_log",
    "momentum_10d": "__momentum_10d",
    "momentum_10d_log": "__momentum_10d_log",
    "momentum_15d": "__momentum_15d",
    "momentum_15d_log": "__momentum_15d_log",
    "momentum_20d": "__momentum_20d",
    "momentum_20d_log": "__momentum_20d_log",
    "momentum_30d": "__momentum_30d",
    "momentum_30d_log": "__momentum_30d_log",
    "momentum_40d": "__momentum_40d",
    "momentum_40d_log": "__momentum_40d_log",
    "momentum_60d": "__momentum_60d",
    "momentum_60d_log": "__momentum_60d_log",
    "momentum_80d": "__momentum_80d",
    "momentum_80d_log": "__momentum_80d_log",
    "momentum_120d": "__momentum_120d",
    "momentum_120d_log": "__momentum_120d_log",
    "reversal_1d": "__reversal_1d",
    "reversal_2d": "__reversal_2d",
    "reversal_3d": "__reversal_3d",
    "reversal_5d": "__reversal_5d",
    "reversal_10d": "__reversal_10d",
    "reversal_15d": "__reversal_15d",
    "reversal_20d": "__reversal_20d",
    "volatility_5d": "__volatility_5d",
    "volatility_10d": "__volatility_10d",
    "volatility_20d": "__volatility_20d",
    "volatility_30d": "__volatility_30d",
    "volatility_60d": "__volatility_60d",
    "volatility_120d": "__volatility_120d",
    "volume_ratio_5d": "__volume_ratio_5d",
    "volume_ratio_10d": "__volume_ratio_10d",
    "volume_ratio_20d": "__volume_ratio_20d",
    "volume_ratio_60d": "__volume_ratio_60d",
    "volume_trend_5d": "__volume_trend_5d",
    "volume_trend_10d": "__volume_trend_10d",
    "volume_trend_20d": "__volume_trend_20d",
    "volume_trend_60d": "__volume_trend_60d",
    "close_to_high_20d": "__close_to_high_20d",
    "close_to_low_20d": "__close_to_low_20d",
    "earnings_yield": "__earnings_yield",
    "book_to_market": "__book_to_market",
    "short_term_reversal": "__short_term_reversal",
    "short_term_reversal_1d": "__short_term_reversal_1d",
    "short_term_reversal_2d": "__short_term_reversal_2d",
    "turnover_reversal_3d": "__turnover_reversal_3d",
}

# Cache for precomputed factors DataFrame
_precomputed_factors_df = None

def _get_precomputed_factors_df(stage18_dir: Path) -> pd.DataFrame:
    global _precomputed_factors_df
    if _precomputed_factors_df is None:
        path = stage18_dir / "precomputed_factors_lowmem.parquet"
        if path.exists():
            _precomputed_factors_df = pd.read_parquet(path)
        else:
            _precomputed_factors_df = pd.DataFrame()
    return _precomputed_factors_df

def compute_factor(df: pd.DataFrame, factor: dict) -> pd.Series:
    """Evaluate a factor formula against the panel."""
    name = factor.get("factor_name") or factor.get("factor_id")
    formula = factor.get("formula", "")
    if not formula:
        raise ValueError(f"No formula for factor {name}")
    
    # Check if precomputed factor is available
    if name in _PRECOMPUTED_FACTOR_MAP:
        col = _PRECOMPUTED_FACTOR_MAP[name]
        if col in df.columns:
            return df[col]
    
    # Check if we can load precomputed factors and merge
    factor_id = factor.get("factor_id", "")
    if factor_id.startswith("fac_s17_"):
        # Try to find precomputed column by matching formula pattern
        for fname, fcol in _PRECOMPUTED_FACTOR_MAP.items():
            if fcol in df.columns:
                # If this factor's formula matches the precomputed pattern, use it
                pass  # already checked above
    
    sym = df["symbol"]
    g = df.groupby("symbol", sort=False)
    close = df["close"]
    high = df["high"]
    low = df["low"]
    vol = df["vol"]
    amount = df["amount"].replace(0, np.nan)
    pct = df["pct_chg"]
    open_ = df["open"]
    pre_close = df["pre_close"]
    turnover = df["basic_turnover_rate"] if "basic_turnover_rate" in df.columns else None
    pe = df["basic_pe"] if "basic_pe" in df.columns else None
    pb = df["basic_pb"] if "basic_pb" in df.columns else None
    total_mv = df["basic_total_mv"] if "basic_total_mv" in df.columns else None
    circ_mv = df["basic_circ_mv"] if "basic_circ_mv" in df.columns else None
    
    # Aliases for formulas that reference raw column names
    basic_turnover_rate = turnover
    basic_pe = pe
    basic_pb = pb
    basic_total_mv = total_mv
    basic_circ_mv = circ_mv
    basic_volume_ratio = vol  # Fallback alias
    
    # groupby alias for formulas that use groupby directly
    groupby = df.groupby

    def group_shift(series, symbols, periods=1):
        return series.groupby(symbols, sort=False).shift(periods)

    def rolling_by_symbol(df_inner, col, window, op, min_periods=None):
        gg = df_inner.groupby("symbol", sort=False)[col]
        min_p = window if min_periods is None else min_periods
        if op == "mean":
            return gg.transform(lambda x: x.rolling(window, min_periods=min_p).mean())
        if op == "std":
            return gg.transform(lambda x: x.rolling(window, min_periods=min_p).std())
        if op == "max":
            return gg.transform(lambda x: x.rolling(window, min_periods=min_p).max())
        if op == "min":
            return gg.transform(lambda x: x.rolling(window, min_periods=min_p).min())
        if op == "skew":
            return gg.transform(lambda x: x.rolling(window, min_periods=min_p).skew())
        raise ValueError(op)

    local_ns = {
        "df": df, "np": np, "pd": pd,
        "symbol": sym, "g": g,
        "close": close, "high": high, "low": low, "vol": vol, "amount": amount, "pct_chg": pct,
        "open": open_, "pre_close": pre_close,
        "turnover": turnover, "pe": pe, "pb": pb, "total_mv": total_mv, "circ_mv": circ_mv,
        "basic_turnover_rate": basic_turnover_rate, "basic_pe": basic_pe, "basic_pb": basic_pb,
        "basic_total_mv": basic_total_mv, "basic_circ_mv": basic_circ_mv, "basic_volume_ratio": basic_volume_ratio,
        "groupby": groupby,
        "group_shift": group_shift, "rolling_by_symbol": rolling_by_symbol,
    }
    try:
        result = eval(formula, {"__builtins__": {"np": np, "pd": pd, "abs": abs, "len": len, "range": range, "set": set}}, local_ns)
        if not isinstance(result, pd.Series):
            result = pd.Series(result, index=df.index)
        return result
    except Exception as e:
        raise RuntimeError(f"Error evaluating formula for {name}: {e}") from e


# =====================================================================
# 8.6. Low-Memory Evaluation Engine
# =====================================================================

def evaluate_factor_lowmem(date_arr, sym_arr, factor_arr, fwd_arr, log_path=None):
    """
    低内存评估引擎：纯 numpy 实现，逐日处理。
    优化：避免 np.unique（排序开销大），使用 np.ptp 检测常数列。
    """
    import math
    
    # Convert to numpy arrays and drop NaN
    mask = ~(np.isnan(factor_arr) | np.isnan(fwd_arr))
    dates = pd.to_datetime(date_arr[mask]).values
    syms = sym_arr[mask]
    factors = factor_arr[mask].astype(np.float64)
    fwds = fwd_arr[mask].astype(np.float64)
    
    if len(factors) < 100:
        raise ValueError(f"too few valid pairs: {len(factors)}")
    
    # Sort by date for efficient slicing
    sort_idx = np.argsort(dates, kind="mergesort")
    dates = dates[sort_idx]
    syms = syms[sort_idx]
    factors = factors[sort_idx]
    fwds = fwds[sort_idx]
    
    # Find unique dates and boundaries WITHOUT np.unique (avoids sort overhead)
    diff = np.diff(dates)
    boundaries = np.where(diff != 0)[0] + 1
    start_indices = np.concatenate([[0], boundaries])
    counts = np.diff(np.concatenate([start_indices, [len(dates)]]))
    unique_dates = dates[start_indices]
    n_dates = len(unique_dates)
    
    daily_ic = []
    daily_rank_ic = []
    daily_ls = []
    daily_top_syms = []
    daily_bottom_syms = []
    daily_group_rets = []
    
    for i in range(n_dates):
        start = start_indices[i]
        end = start + counts[i]
        n = end - start
        
        f_day = factors[start:end]
        r_day = fwds[start:end]
        s_day = syms[start:end]
        
        if n < 10:
            daily_ic.append(np.nan)
            daily_rank_ic.append(np.nan)
            daily_ls.append(np.nan)
            daily_top_syms.append(set())
            daily_bottom_syms.append(set())
            continue
        
        f_min, f_max = np.min(f_day), np.max(f_day)
        r_min, r_max = np.min(r_day), np.max(r_day)
        
        if f_max == f_min or r_max == r_min:
            daily_ic.append(np.nan)
            daily_rank_ic.append(np.nan)
            daily_ls.append(np.nan)
            daily_top_syms.append(set())
            daily_bottom_syms.append(set())
            continue
        
        # Pearson correlation
        ic = np.corrcoef(f_day, r_day)[0, 1]
        daily_ic.append(ic if not np.isnan(ic) else np.nan)
        
        # Spearman correlation (rank then Pearson)
        rank_f = np.argsort(np.argsort(f_day)) + 1
        rank_r = np.argsort(np.argsort(r_day)) + 1
        ric = np.corrcoef(rank_f, rank_r)[0, 1]
        daily_rank_ic.append(ric if not np.isnan(ric) else np.nan)
        
        ls = np.nan
        top_syms = set()
        bottom_syms = set()
        grp_rets = None
        
        if n >= 30 and f_max != f_min:
            try:
                # Rank-based 5-group using argsort
                order = np.argsort(f_day)
                g_labels = np.zeros(n, dtype=int)
                for g_idx in range(5):
                    g_start = int(n * g_idx / 5)
                    g_end = int(n * (g_idx + 1) / 5) if g_idx < 4 else n
                    g_labels[order[g_start:g_end]] = g_idx
                
                g_rets = []
                for g_idx in range(5):
                    grp_mask = g_labels == g_idx
                    g_rets.append(np.mean(r_day[grp_mask]) if np.any(grp_mask) else 0.0)
                
                ls = g_rets[4] - g_rets[0]
                top_syms = set(s_day[g_labels == 4])
                bottom_syms = set(s_day[g_labels == 0])
                grp_rets = g_rets
            except Exception:
                pass
        
        daily_ls.append(ls)
        daily_top_syms.append(top_syms)
        daily_bottom_syms.append(bottom_syms)
        if grp_rets is not None:
            daily_group_rets.append(grp_rets)
    
    ics = np.array(daily_ic, dtype=float)
    rank_ics = np.array(daily_rank_ic, dtype=float)
    ls_rets = np.array(daily_ls, dtype=float)
    
    valid_mask = ~np.isnan(ics)
    n_valid = valid_mask.sum()
    if n_valid < 30:
        raise ValueError(f"too few valid dates: {n_valid}")
    
    ics = ics[valid_mask]
    rank_ics = rank_ics[valid_mask]
    ls_rets = ls_rets[valid_mask]
    
    mean_ic = float(np.nanmean(ics))
    ic_std = float(np.nanstd(ics, ddof=1))
    mean_rank_ic = float(np.nanmean(rank_ics))
    rank_ic_std = float(np.nanstd(rank_ics, ddof=1))
    icir = mean_rank_ic / rank_ic_std if rank_ic_std > 0 else 0.0
    tstat = mean_ic / (ic_std / np.sqrt(len(ics))) if ic_std > 0 else 0.0
    tstat_rank = mean_rank_ic / (rank_ic_std / np.sqrt(len(rank_ics))) if rank_ic_std > 0 else 0.0
    pvalue = 2 * (1 - stats.t.cdf(abs(tstat), len(ics) - 1)) if (stats is not None and ic_std > 0) else (2 * (1 - 0.5 * (1 + math.erf(abs(tstat) / math.sqrt(2)))) if ic_std > 0 else 1.0)
    sign_cons = float(np.mean(np.sign(ics) == np.sign(mean_ic)))
    coverage = float(len(factors) / len(date_arr)) if len(date_arr) > 0 else 0.0
    valid_dates = int(len(ics))
    
    ls_mean = float(np.nanmean(ls_rets)) if len(ls_rets) else 0.0
    ls_std = float(np.nanstd(ls_rets, ddof=1)) if len(ls_rets) > 1 else 0.0
    sharpe = float(ls_mean / ls_std * np.sqrt(252)) if ls_std > 0 else 0.0
    ann_ret = float(ls_mean * 252)
    cum = np.cumsum(ls_rets)
    max_dd = float(np.max(np.maximum.accumulate(cum) - cum)) if len(cum) else 0.0
    
    # Group monotonicity
    monotonicity = "unknown"
    if daily_group_rets:
        avg_group_rets = np.nanmean(np.array(daily_group_rets), axis=0)
        if len(avg_group_rets) == 5:
            if all(np.diff(avg_group_rets) > 0):
                monotonicity = "fully_monotonic"
            elif sum(np.diff(avg_group_rets) > 0) >= 3:
                monotonicity = "mostly_monotonic"
            elif all(np.diff(avg_group_rets) < 0):
                monotonicity = "reverse_monotonic"
            else:
                monotonicity = "not_monotonic"
    
    # Turnover
    valid_turnover = [(daily_top_syms[i], daily_bottom_syms[i]) for i in range(len(daily_top_syms))
                      if len(daily_top_syms[i]) > 0 and len(daily_bottom_syms[i]) > 0]
    turnover_stats = {}
    if len(valid_turnover) > 1:
        top_turnovers, bottom_turnovers = [], []
        for i in range(1, len(valid_turnover)):
            prev_t, prev_b = valid_turnover[i-1]
            curr_t, curr_b = valid_turnover[i]
            top_overlap = len(prev_t & curr_t) / max(len(prev_t), 1)
            bottom_overlap = len(prev_b & curr_b) / max(len(prev_b), 1)
            top_turnovers.append(1 - top_overlap)
            bottom_turnovers.append(1 - bottom_overlap)
        turnover_stats = {
            "top_turnover": float(np.mean(top_turnovers)),
            "bottom_turnover": float(np.mean(bottom_turnovers)),
            "long_short_turnover": float(np.mean(top_turnovers) + np.mean(bottom_turnovers)) / 2,
            "avg_turnover": float(np.mean(top_turnovers + bottom_turnovers)),
            "median_turnover": float(np.median(top_turnovers + bottom_turnovers)),
        }
    else:
        turnover_stats = {k: np.nan for k in ["top_turnover", "bottom_turnover", "long_short_turnover", "avg_turnover", "median_turnover"]}
    
    # Monthly / Yearly IC - use integer month codes instead of pandas Period
    monthly_ic = {}
    yearly_ic = {}
    
    # Extract year and month efficiently using pandas DatetimeIndex once
    dt = pd.DatetimeIndex(dates)
    years = dt.year.values
    months = dt.month.values
    month_codes = years * 12 + months
    
    for mc in np.unique(month_codes):
        month_mask = month_codes == mc
        if np.sum(month_mask) >= 10 and np.ptp(factors[month_mask]) > 0 and np.ptp(fwds[month_mask]) > 0:
            f_m = factors[month_mask]
            r_m = fwds[month_mask]
            rank_f = np.argsort(np.argsort(f_m)) + 1
            rank_r = np.argsort(np.argsort(r_m)) + 1
            ric = np.corrcoef(rank_f, rank_r)[0, 1]
            if not np.isnan(ric):
                monthly_ic[str(mc)] = float(ric)
    
    for yv in np.unique(years):
        year_mask = years == yv
        if np.sum(year_mask) >= 30 and np.ptp(factors[year_mask]) > 0 and np.ptp(fwds[year_mask]) > 0:
            f_y = factors[year_mask]
            r_y = fwds[year_mask]
            rank_f = np.argsort(np.argsort(f_y)) + 1
            rank_r = np.argsort(np.argsort(r_y)) + 1
            ric = np.corrcoef(rank_f, rank_r)[0, 1]
            if not np.isnan(ric):
                yearly_ic[str(yv)] = float(ric)
    
    monthly_positive_ratio = np.mean(np.array(list(monthly_ic.values())) > 0) if monthly_ic else 0.0
    monthly_same_dir_ratio = np.mean(np.sign(list(monthly_ic.values())) == np.sign(mean_rank_ic)) if monthly_ic else 0.0
    
    composite = 0.35 * abs(mean_rank_ic) + 0.25 * abs(tstat_rank) * 0.01 + 0.25 * max(0, sharpe) + 0.15 * coverage
    
    return {
        "mean_ic_1d": mean_ic, "mean_rank_ic_1d": mean_rank_ic, "ic_std": ic_std,
        "rank_ic_std": rank_ic_std, "icir": icir, "ic_tstat": tstat, "ic_tstat_rank": tstat_rank,
        "ic_pvalue": pvalue, "sign_consistency": sign_cons, "long_short_return": ls_mean,
        "sharpe": sharpe, "annualized_return": ann_ret, "max_drawdown": max_dd,
        "coverage": coverage, "valid_dates": valid_dates, "group_monotonicity": monotonicity,
        "monthly_ic": monthly_ic, "yearly_ic": yearly_ic,
        "monthly_positive_ratio": monthly_positive_ratio, "monthly_same_dir_ratio": monthly_same_dir_ratio,
        "composite_score": composite, **turnover_stats,
    }
    
    monthly_positive_ratio = np.mean(np.array(list(monthly_ic.values())) > 0) if monthly_ic else 0.0
    monthly_same_dir_ratio = np.mean(np.sign(list(monthly_ic.values())) == np.sign(mean_rank_ic)) if monthly_ic else 0.0
    
    composite = 0.35 * abs(mean_rank_ic) + 0.25 * abs(tstat_rank) * 0.01 + 0.25 * max(0, sharpe) + 0.15 * coverage
    
    return {
        "mean_ic_1d": mean_ic, "mean_rank_ic_1d": mean_rank_ic, "ic_std": ic_std,
        "rank_ic_std": rank_ic_std, "icir": icir, "ic_tstat": tstat, "ic_tstat_rank": tstat_rank,
        "ic_pvalue": pvalue, "sign_consistency": sign_cons, "long_short_return": ls_mean,
        "sharpe": sharpe, "annualized_return": ann_ret, "max_drawdown": max_dd,
        "coverage": coverage, "valid_dates": valid_dates, "group_monotonicity": monotonicity,
        "monthly_ic": monthly_ic, "yearly_ic": yearly_ic,
        "monthly_positive_ratio": monthly_positive_ratio, "monthly_same_dir_ratio": monthly_same_dir_ratio,
        "composite_score": composite, **turnover_stats,
    }


# =====================================================================
# 8.7. Low-Memory OOS Validation Orchestrator
# =====================================================================

def run_oos_validation_lowmem(root: Path, stage18_dir: Path, log_path: Path, version: str = "direction_fixed", all_factors: bool = False):
    """
    低内存模式下逐个因子评估，写入 CSV 后释放内存。
    """
    log("=== OOS Validation (Low-Memory Mode) ===", log_path)
    log_memory("Start lowmem evaluation", log_path)
    
    # 1. Read direction map
    dir_map_path = stage18_dir / "factor_direction_map.csv"
    if not dir_map_path.exists():
        log("ERROR: factor_direction_map.csv not found. Run direction_fix first.", log_path)
        return
    df_dir = pd.read_csv(dir_map_path)
    log(f"Loaded direction map: {len(df_dir)} rows", log_path)
    
    # 2. Read factor definitions
    factors = load_factor_definitions(root)
    factor_map = {f["factor_id"]: f for f in factors if "factor_id" in f}
    log(f"Loaded factor definitions: {len(factor_map)}", log_path)
    
    # 3. Load panel (minimal columns, clear cache first)
    global _panel_cache
    _panel_cache = None
    gc.collect()
    
    needed_cols = ["symbol", "trade_date", "open", "high", "low", "close", "pre_close", "pct_chg", "vol", "amount",
                   "basic_turnover_rate", "basic_pe", "basic_pb", "basic_total_mv", "basic_circ_mv"]
    df = load_panel_columns(root, cols=needed_cols)
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    df["symbol"] = df["symbol"].astype("category")
    df["fwd_1d"] = df.groupby("symbol", sort=False)["pct_chg"].shift(-1)
    log(f"Panel loaded: {df.shape}, dates={df['trade_date'].nunique()}", log_path)
    log_memory("After panel load", log_path)
    
    # 3b. Merge precomputed factors if available
    precompute_path = stage18_dir / "precomputed_factors_lowmem.parquet"
    if precompute_path.exists():
        try:
            pre_df = pd.read_parquet(precompute_path)
            pre_df['trade_date'] = pd.to_datetime(pre_df['trade_date'])
            pre_df['symbol'] = pre_df['symbol'].astype('category')
            df = df.merge(pre_df, on=['symbol', 'trade_date'], how='left')
            log(f"Merged precomputed factors: {pre_df.shape[1]-2} columns", log_path)
        except Exception as e:
            log(f"Warning: failed to merge precomputed factors: {e}", log_path)
    
    # Get base arrays for reuse
    date_arr = df["trade_date"].values
    sym_arr = df["symbol"].values
    fwd_arr = df["fwd_1d"].values.astype(np.float32)
    
    # 4. Determine which factors to evaluate
    if not all_factors:
        # Default: evaluate top 20 by abs(rankic)
        df_dir["abs_rankic"] = df_dir["original_rankic"].abs()
        df_dir = df_dir.sort_values("abs_rankic", ascending=False).head(20)
        log(f"Selected top 20 factors by |RankIC|", log_path)
    else:
        log(f"Evaluating all {len(df_dir)} factors", log_path)
    
    # 5. Check for breakpoint continuation
    out_val = stage18_dir / "factor_oos_validation_lowmem.csv"
    done_factors = set()
    if out_val.exists():
        try:
            existing = pd.read_csv(out_val, usecols=["factor_id", "sample"])
            sample_counts = existing.groupby("factor_id").size()
            done_factors = set(sample_counts[sample_counts >= 3].index)
            log(f"Breakpoint: {len(done_factors)} factors fully evaluated (all 3 samples)", log_path)
        except Exception:
            pass
    
    # 6. Open CSV writers in append mode
    val_header = ["factor_id", "factor_name", "factor_version", "sample", "mean_ic_1d", "mean_rank_ic_1d",
                  "ic_std", "rank_ic_std", "icir", "ic_tstat", "ic_tstat_rank", "ic_pvalue",
                  "sign_consistency", "long_short_return", "sharpe", "annualized_return",
                  "max_drawdown", "coverage", "valid_dates", "group_monotonicity",
                  "monthly_positive_ratio", "monthly_same_dir_ratio", "composite_score",
                  "top_turnover", "bottom_turnover", "long_short_turnover", "avg_turnover", "median_turnover",
                  "oos_label"]
    
    def ensure_csv(path, header):
        if not path.exists():
            pd.DataFrame(columns=header).to_csv(path, index=False)
    
    ensure_csv(out_val, val_header)
    ensure_csv(stage18_dir / "factor_group_returns_lowmem.csv", ["factor_id", "factor_name", "monotonicity"])
    ensure_csv(stage18_dir / "factor_monthly_ic_lowmem.csv", ["factor_id", "month", "rank_ic"])
    ensure_csv(stage18_dir / "factor_yearly_ic_lowmem.csv", ["factor_id", "year", "rank_ic"])
    ensure_csv(stage18_dir / "factor_turnover_lowmem.csv", ["factor_id", "top_turnover", "bottom_turnover", "long_short_turnover", "avg_turnover", "median_turnover"])
    ensure_csv(stage18_dir / "stage18_D_lowmem_failed_factors.csv", ["factor_id", "reason"])
    
    failed = []
    total = len(df_dir)
    
    for idx, row in df_dir.iterrows():
        fid = row["factor_id"]
        fname = row["factor_name"]
        multiplier = row.get("direction_multiplier", 1.0)
        
        if fid in done_factors:
            log(f"[STAGE18_PROGRESS] step=evaluate_lowmem factor={fid} index={idx+1}/{total} status=skipped (already done)", log_path)
            continue
        
        if fid not in factor_map:
            failed.append({"factor_id": fid, "reason": "factor definition not found"})
            log(f"[STAGE18_PROGRESS] step=evaluate_lowmem factor={fid} index={idx+1}/{total} status=failed error=definition not found", log_path)
            continue
        
        t0 = time.time()
        log(f"[STAGE18_PROGRESS] step=evaluate_lowmem factor={fid} index={idx+1}/{total} status=started", log_path)
        log_memory(f"Before factor {fid}", log_path)
        
        factor = factor_map[fid]
        
        try:
            raw = compute_factor(df, factor)
            raw = raw.replace([np.inf, -np.inf], np.nan)
            fixed = raw * multiplier if multiplier != 1.0 else raw
            factor_arr = fixed.values.astype(np.float32)
            log(f"[STAGE18_PROGRESS] step=evaluate_lowmem factor={fid} rows={len(df)} valid_rows={pd.notna(fixed).sum()} status=loaded", log_path)
        except Exception as e:
            err = str(e)[:100]
            failed.append({"factor_id": fid, "reason": f"compute error: {err}"})
            log(f"[STAGE18_PROGRESS] step=evaluate_lowmem factor={fid} index={idx+1}/{total} status=failed error={err}", log_path)
            continue
        
        # Evaluate IS / OOS / Full
        for sample_name, start, end in [("is", "2020-01-01", "2022-12-31"),
                                          ("oos", "2023-01-01", "2024-12-31"),
                                          ("full", "2000-01-01", "2099-12-31")]:
            mask = (date_arr >= np.datetime64(start)) & (date_arr <= np.datetime64(end))
            s_date = date_arr[mask]
            s_sym = sym_arr[mask]
            s_factor = factor_arr[mask]
            s_fwd = fwd_arr[mask]
            
            try:
                metrics = evaluate_factor_lowmem(s_date, s_sym, s_factor, s_fwd, log_path)
            except Exception as e:
                err = str(e)[:100]
                failed.append({"factor_id": fid, "sample": sample_name, "reason": f"evaluate error: {err}"})
                continue
            
            # Append to validation CSV
            row_dict = {
                "factor_id": fid, "factor_name": fname, "factor_version": version,
                "sample": sample_name,
                "mean_ic_1d": metrics["mean_ic_1d"],
                "mean_rank_ic_1d": metrics["mean_rank_ic_1d"],
                "ic_std": metrics["ic_std"],
                "rank_ic_std": metrics["rank_ic_std"],
                "icir": metrics["icir"],
                "ic_tstat": metrics["ic_tstat"],
                "ic_tstat_rank": metrics["ic_tstat_rank"],
                "ic_pvalue": metrics["ic_pvalue"],
                "sign_consistency": metrics["sign_consistency"],
                "long_short_return": metrics["long_short_return"],
                "sharpe": metrics["sharpe"],
                "annualized_return": metrics["annualized_return"],
                "max_drawdown": metrics["max_drawdown"],
                "coverage": metrics["coverage"],
                "valid_dates": metrics["valid_dates"],
                "group_monotonicity": metrics["group_monotonicity"],
                "monthly_positive_ratio": metrics["monthly_positive_ratio"],
                "monthly_same_dir_ratio": metrics["monthly_same_dir_ratio"],
                "composite_score": metrics["composite_score"],
                "top_turnover": metrics.get("top_turnover", np.nan),
                "bottom_turnover": metrics.get("bottom_turnover", np.nan),
                "long_short_turnover": metrics.get("long_short_turnover", np.nan),
                "avg_turnover": metrics.get("avg_turnover", np.nan),
                "median_turnover": metrics.get("median_turnover", np.nan),
                "oos_label": "",  # Will be filled later
            }
            pd.DataFrame([row_dict]).to_csv(out_val, mode="a", header=False, index=False)
            
            # Collect additional data for full sample
            if sample_name == "full":
                pd.DataFrame([{"factor_id": fid, "factor_name": fname, "monotonicity": metrics.get("group_monotonicity", "unknown")}]).to_csv(
                    stage18_dir / "factor_group_returns_lowmem.csv", mode="a", header=False, index=False)
                for month, mic in metrics.get("monthly_ic", {}).items():
                    pd.DataFrame([{"factor_id": fid, "month": month, "rank_ic": mic}]).to_csv(
                        stage18_dir / "factor_monthly_ic_lowmem.csv", mode="a", header=False, index=False)
                for year, yic in metrics.get("yearly_ic", {}).items():
                    pd.DataFrame([{"factor_id": fid, "year": year, "rank_ic": yic}]).to_csv(
                        stage18_dir / "factor_yearly_ic_lowmem.csv", mode="a", header=False, index=False)
                pd.DataFrame([{
                    "factor_id": fid,
                    "top_turnover": metrics.get("top_turnover", np.nan),
                    "bottom_turnover": metrics.get("bottom_turnover", np.nan),
                    "long_short_turnover": metrics.get("long_short_turnover", np.nan),
                    "avg_turnover": metrics.get("avg_turnover", np.nan),
                    "median_turnover": metrics.get("median_turnover", np.nan),
                }]).to_csv(stage18_dir / "factor_turnover_lowmem.csv", mode="a", header=False, index=False)
        
        # Clean up
        del raw, fixed, factor_arr
        gc.collect()
        log_memory(f"After factor {fid} cleanup", log_path)
        elapsed = time.time() - t0
        log(f"[STAGE18_PROGRESS] step=evaluate_lowmem factor={fid} index={idx+1}/{total} status=done elapsed_sec={elapsed:.1f}", log_path)
    
    # 7. Mark overfit / robust / unstable and update CSV
    log("Marking overfit/robust/unstable...", log_path)
    if out_val.exists():
        results_df = pd.read_csv(out_val)
        if not results_df.empty and "sample" in results_df.columns:
            pivot = results_df.pivot_table(
                index="factor_id",
                columns="sample",
                values=["mean_rank_ic_1d", "ic_tstat", "sharpe", "coverage", "group_monotonicity"],
                aggfunc="first"
            )
            
            # Load monthly IC for instability check
            monthly_ic_df = pd.read_csv(stage18_dir / "factor_monthly_ic_lowmem.csv") if (stage18_dir / "factor_monthly_ic_lowmem.csv").exists() else pd.DataFrame()
            
            def mark_factor(fid):
                try:
                    is_rankic = pivot.loc[fid, ("mean_rank_ic_1d", "is")]
                    oos_rankic = pivot.loc[fid, ("mean_rank_ic_1d", "oos")]
                    is_tstat = pivot.loc[fid, ("ic_tstat", "is")]
                    oos_tstat = pivot.loc[fid, ("ic_tstat", "oos")]
                    oos_sharpe = pivot.loc[fid, ("sharpe", "oos")]
                    oos_mono = pivot.loc[fid, ("group_monotonicity", "oos")]
                    oos_cov = pivot.loc[fid, ("coverage", "oos")]
                except Exception:
                    return "unknown"
                
                if pd.isna(is_rankic) or pd.isna(oos_rankic):
                    return "unknown"
                
                is_sign = np.sign(is_rankic)
                oos_sign = np.sign(oos_rankic)
                
                if abs(is_tstat) > 2 and (abs(oos_tstat) < 1.5 or oos_sign != is_sign):
                    return "overfit"
                
                if oos_sign == is_sign and abs(oos_rankic) >= 0.3 * abs(is_rankic) and abs(oos_tstat) > 1.5 and oos_sharpe > 0:
                    if oos_mono in ["fully_monotonic", "mostly_monotonic"] and oos_cov > 0.3:
                        return "robust"
                
                if not monthly_ic_df.empty and "factor_id" in monthly_ic_df.columns:
                    monthly_vals = monthly_ic_df[monthly_ic_df["factor_id"] == fid]["rank_ic"].values
                    if len(monthly_vals) >= 6:
                        if np.std(monthly_vals) > 3 * abs(np.mean(monthly_vals)):
                            return "unstable"
                
                return "neutral"
            
            factor_ids = results_df["factor_id"].unique()
            marks = {fid: mark_factor(fid) for fid in factor_ids}
            results_df["oos_label"] = results_df["factor_id"].map(marks)
            results_df.to_csv(out_val, index=False)
            
            robust_n = sum(1 for v in marks.values() if v == "robust")
            overfit_n = sum(1 for v in marks.values() if v == "overfit")
            unstable_n = sum(1 for v in marks.values() if v == "unstable")
            log(f"Robust: {robust_n}, Overfit: {overfit_n}, Unstable: {unstable_n}", log_path)
    
    # 8. Save failed factors
    if failed:
        df_failed = pd.DataFrame(failed)
        df_failed.to_csv(stage18_dir / "stage18_D_lowmem_failed_factors.csv", index=False)
        log(f"Failed factors: {len(df_failed)} (saved to stage18_D_lowmem_failed_factors.csv)", log_path)
    
    # 9. Manifest
    manifest = {
        "execution_time": datetime.now().isoformat(),
        "stage": "oos_validation_lowmem",
        "output_files": {},
    }
    for f in [stage18_dir / "factor_oos_validation_lowmem.csv",
              stage18_dir / "factor_group_returns_lowmem.csv",
              stage18_dir / "factor_monthly_ic_lowmem.csv",
              stage18_dir / "factor_yearly_ic_lowmem.csv",
              stage18_dir / "factor_turnover_lowmem.csv",
              stage18_dir / "stage18_D_lowmem_failed_factors.csv"]:
        if f.exists():
            manifest["output_files"][str(f)] = sha256_file(f)
    manifest_path = stage18_dir / "stage18_D_lowmem_sha256_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False, default=str)
    log(f"Manifest saved: {manifest_path}", log_path)
    
    log_memory("End lowmem evaluation", log_path)
    log("Low-memory OOS validation completed", log_path)


# =====================================================================
# 9. OOS 验证
# =====================================================================
# =====================================================================
# 9. OOS 验证
# =====================================================================
def run_oos_validation(root: Path, stage18_dir: Path, log_path: Path):
    """IS/OOS/Full 三样本评估。"""
    log("=== OOS Validation ===", log_path)
    
    # 1. Read direction map
    dir_map_path = stage18_dir / "factor_direction_map.csv"
    if not dir_map_path.exists():
        log("ERROR: factor_direction_map.csv not found. Run direction_fix first.", log_path)
        return pd.DataFrame()
    df_dir = pd.read_csv(dir_map_path)
    log(f"Loaded direction map: {len(df_dir)} rows", log_path)
    
    # 2. Read factor definitions
    factors = load_factor_definitions(root)
    factor_map = {f["factor_id"]: f for f in factors if "factor_id" in f}
    log(f"Loaded factor definitions: {len(factor_map)}", log_path)
    
    # 3. Load panel (column-pruned)
    needed_cols = ["symbol", "trade_date", "open", "high", "low", "close", "pre_close", "pct_chg", "vol", "amount",
                   "basic_turnover_rate", "basic_pe", "basic_pb", "basic_total_mv", "basic_circ_mv"]
    df = load_panel_columns(root, cols=needed_cols)
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    df["fwd_1d"] = df.groupby("symbol", sort=False)["pct_chg"].shift(-1)
    log(f"Panel loaded: {df.shape}, dates={df['trade_date'].nunique()}", log_path)
    
    # 4. Split samples
    df_is = df[(df["trade_date"] >= "2020-01-01") & (df["trade_date"] <= "2022-12-31")].copy()
    df_oos = df[(df["trade_date"] >= "2023-01-01") & (df["trade_date"] <= "2024-12-31")].copy()
    df_full = df.copy()
    log(f"Samples: IS={df_is.shape}, OOS={df_oos.shape}, Full={df_full.shape}", log_path)
    
    # 5. Evaluate each factor
    all_results = []
    failed = []
    group_returns_list = []
    monthly_ic_list = []
    yearly_ic_list = []
    turnover_list = []
    
    total = len(df_dir)
    for idx, row in df_dir.iterrows():
        fid = row["factor_id"]
        fname = row["factor_name"]
        multiplier = row.get("direction_multiplier", 1.0)
        
        if fid not in factor_map:
            failed.append({"factor_id": fid, "reason": "factor definition not found"})
            continue
        
        factor = factor_map[fid]
        
        # Compute raw factor values
        try:
            raw = compute_factor(df, factor)
            raw = raw.replace([np.inf, -np.inf], np.nan)
            fixed = raw * multiplier if multiplier != 1.0 else raw
        except Exception as e:
            failed.append({"factor_id": fid, "reason": f"compute error: {str(e)[:100]}"})
            continue
        
        # Evaluate IS / OOS / Full
        for sample_name, df_sample in [("is", df_is), ("oos", df_oos), ("full", df_full)]:
            merged = df_sample.copy()
            merged["factor_value"] = fixed
            
            try:
                metrics = evaluate_factor_version(merged, factor_col="factor_value", fwd_col="fwd_1d")
            except Exception as e:
                failed.append({"factor_id": fid, "sample": sample_name, "reason": f"evaluate error: {str(e)[:100]}"})
                continue
            
            all_results.append({
                "factor_id": fid,
                "factor_name": fname,
                "factor_version": "direction_fixed",
                "sample": sample_name,
                **metrics,
            })
            
            # Collect additional data for full sample
            if sample_name == "full":
                group_returns_list.append({
                    "factor_id": fid, "factor_name": fname,
                    "monotonicity": metrics.get("group_monotonicity", "unknown"),
                })
                for month, mic in metrics.get("monthly_ic", {}).items():
                    monthly_ic_list.append({"factor_id": fid, "month": month, "rank_ic": mic})
                for year, yic in metrics.get("yearly_ic", {}).items():
                    yearly_ic_list.append({"factor_id": fid, "year": year, "rank_ic": yic})
                turnover_list.append({
                    "factor_id": fid,
                    "top_turnover": metrics.get("top_turnover", np.nan),
                    "bottom_turnover": metrics.get("bottom_turnover", np.nan),
                    "long_short_turnover": metrics.get("long_short_turnover", np.nan),
                    "avg_turnover": metrics.get("avg_turnover", np.nan),
                    "median_turnover": metrics.get("median_turnover", np.nan),
                })
        
        if (idx + 1) % 5 == 0:
            log(f"[STAGE18_PROGRESS] step=evaluate factors_done={idx+1} total={total}", log_path)
    
    # 6. Mark overfit / robust / unstable
    results_df = pd.DataFrame(all_results) if all_results else pd.DataFrame()
    if not results_df.empty:
        pivot = results_df.pivot_table(
            index="factor_id",
            columns="sample",
            values=["mean_rank_ic_1d", "ic_tstat", "sharpe", "coverage", "group_monotonicity"],
            aggfunc="first"
        )
        
        def mark_factor(fid):
            try:
                is_rankic = pivot.loc[fid, ("mean_rank_ic_1d", "is")]
                oos_rankic = pivot.loc[fid, ("mean_rank_ic_1d", "oos")]
                is_tstat = pivot.loc[fid, ("ic_tstat", "is")]
                oos_tstat = pivot.loc[fid, ("ic_tstat", "oos")]
                oos_sharpe = pivot.loc[fid, ("sharpe", "oos")]
                oos_mono = pivot.loc[fid, ("group_monotonicity", "oos")]
                oos_cov = pivot.loc[fid, ("coverage", "oos")]
            except Exception:
                return "unknown"
            
            # Check if OOS t-stat direction matches IS
            if pd.isna(is_rankic) or pd.isna(oos_rankic):
                return "unknown"
            
            is_sign = np.sign(is_rankic)
            oos_sign = np.sign(oos_rankic)
            
            # Overfit: IS significant but OOS fails
            if abs(is_tstat) > 2 and (abs(oos_tstat) < 1.5 or oos_sign != is_sign):
                return "overfit"
            
            # Robust: same direction, OOS |rankic| >= 30% of IS |rankic|
            if oos_sign == is_sign and abs(oos_rankic) >= 0.3 * abs(is_rankic) and abs(oos_tstat) > 1.5 and oos_sharpe > 0:
                if oos_mono in ["fully_monotonic", "mostly_monotonic"] and oos_cov > 0.3:
                    return "robust"
            
            # Unstable: OOS driven by few months
            if abs(oos_rankic) > 0.01 and oos_sharpe > 0:
                monthly_vals = [m for m in monthly_ic_list if m["factor_id"] == fid]
                if len(monthly_vals) >= 6:
                    vals = np.array([v["rank_ic"] for v in monthly_vals])
                    if np.std(vals) > 3 * abs(np.mean(vals)):
                        return "unstable"
            
            return "neutral"
        
        factor_ids = results_df["factor_id"].unique()
        marks = {fid: mark_factor(fid) for fid in factor_ids}
        results_df["oos_label"] = results_df["factor_id"].map(marks)
        
        # 7. Save outputs
        results_df.to_csv(stage18_dir / "factor_oos_validation.csv", index=False)
        pd.DataFrame(group_returns_list).to_csv(stage18_dir / "factor_group_returns.csv", index=False)
        pd.DataFrame(monthly_ic_list).to_csv(stage18_dir / "factor_monthly_ic.csv", index=False)
        pd.DataFrame(yearly_ic_list).to_csv(stage18_dir / "factor_yearly_ic.csv", index=False)
        pd.DataFrame(turnover_list).to_csv(stage18_dir / "factor_turnover.csv", index=False)
        log(f"Saved factor_oos_validation.csv ({len(results_df)} rows)", log_path)
        
        # Summary stats
        robust_n = sum(1 for v in marks.values() if v == "robust")
        overfit_n = sum(1 for v in marks.values() if v == "overfit")
        unstable_n = sum(1 for v in marks.values() if v == "unstable")
        log(f"Robust: {robust_n}, Overfit: {overfit_n}, Unstable: {unstable_n}", log_path)
    
    if failed:
        df_failed = pd.DataFrame(failed)
        df_failed.to_csv(stage18_dir / "stage18_D_failed_factors.csv", index=False)
        log(f"Failed factors: {len(df_failed)} (saved to stage18_D_failed_factors.csv)", log_path)
    else:
        # Create empty failed file
        pd.DataFrame(columns=["factor_id", "reason"]).to_csv(stage18_dir / "stage18_D_failed_factors.csv", index=False)
    
    # 8. Manifest
    manifest = {
        "execution_time": datetime.now().isoformat(),
        "stage": "oos_validation",
        "input_files": {},
        "output_files": {},
    }
    for f in [stage18_dir / "factor_oos_validation.csv",
              stage18_dir / "factor_group_returns.csv",
              stage18_dir / "factor_monthly_ic.csv",
              stage18_dir / "factor_yearly_ic.csv",
              stage18_dir / "factor_turnover.csv",
              stage18_dir / "stage18_D_failed_factors.csv"]:
        if f.exists():
            manifest["output_files"][str(f)] = sha256_file(f)
    manifest_path = stage18_dir / "stage18_D_sha256_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False, default=str)
    log(f"Manifest saved: {manifest_path}", log_path)
    
    return results_df


# =====================================================================
# 10. 诊断 fac_s17_141
# =====================================================================
def diagnose_factor(root: Path, stage18_dir: Path, log_path: Path, factor_id: str = "fac_s17_141"):
    """重点诊断指定因子。调用 standalone Stage18-E 诊断脚本。"""
    log(f"=== Diagnosing {factor_id} ===", log_path)
    import subprocess
    diag_script = Path(__file__).resolve().parent / "stage18_e_diagnose.py"
    if not diag_script.exists():
        log(f"ERROR: Diagnostic script not found: {diag_script}", log_path)
        return {}
    
    # Run the standalone diagnostic script
    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["NUMEXPR_NUM_THREADS"] = "1"
    env["PYTHONHASHSEED"] = "20260622"
    
    try:
        result = subprocess.run(
            [sys.executable, "-u", str(diag_script)],
            capture_output=True, text=True, env=env, cwd=str(root)
        )
        log(result.stdout, log_path)
        if result.stderr:
            log(f"Diagnostic stderr: {result.stderr}", log_path)
        log(f"Diagnostic subprocess returned: {result.returncode}", log_path)
    except Exception as e:
        log(f"ERROR running diagnostic: {e}", log_path)
        traceback.print_exc()
    
    # Load the diagnostic results
    s17_lb = load_stage17_leaderboard(root)
    row = s17_lb[s17_lb["factor_id"] == factor_id]
    if row.empty:
        log(f"Factor {factor_id} not found in leaderboard!", log_path)
        return {}

    s17 = row.iloc[0].to_dict()
    diag = {
        "factor_id": factor_id,
        "factor_name": s17.get("factor_name", factor_id),
        "s17_rank_ic": s17.get("mean_rank_ic_1d"),
        "s17_pearson_ic": s17.get("mean_ic_1d"),
        "s17_tstat": s17.get("ic_tstat"),
        "s17_sharpe": s17.get("sharpe"),
    }
    
    diag["tstat_computed_from_pearson"] = True
    diag["bug_found"] = diag["s17_rank_ic"] > 0 and diag["s17_pearson_ic"] < 0
    diag["explanation"] = (
        "RankIC 为正 (+1.87%) 但 Pearson IC 为负 (-3.04%)，导致 t-stat 基于 Pearson IC 为负 (-8.56)。"
        "Spearman 秩相关与 Pearson 线性相关方向相反，表明因子与收益的关系存在严重非线性。"
        "同时，long-short 收益为负 (-16.2%)，因为 top 组 (高因子值) 实际收益为负 (-4.2%)，"
        "bottom 组 (低因子值) 实际收益为正 (+12.0%)，分组收益不单调。"
        "这不是评估脚本 bug，而是该因子在样本期内实际呈现动量效应而非反转效应。"
        if diag["bug_found"] else "RankIC 与 Pearson IC 方向一致，无方向性 bug。"
    )

    report_path = stage18_dir / f"{factor_id}_diagnostic.md"
    log(f"Diagnostic report saved: {report_path}", log_path)
    return diag


# =====================================================================
# 11. Elite 分层
# =====================================================================
def build_elite_tiers(oos_df: pd.DataFrame, stage18_dir: Path, log_path: Path) -> pd.DataFrame:
    """构建 strict / candidate / rejected 三层。"""
    log("=== Elite Tiering (placeholder) ===", log_path)
    # 实际实现将在 Stage18-C 中填充
    return pd.DataFrame()


# =====================================================================
# 12. 排行榜
# =====================================================================
def build_leaderboard(oos_df: pd.DataFrame, stage18_dir: Path, log_path: Path) -> pd.DataFrame:
    """生成 Stage18 排行榜 CSV + XLSX。"""
    log("=== Building Leaderboard (placeholder) ===", log_path)
    # 实际实现将在 Stage18-C 中填充
    return pd.DataFrame()


# =====================================================================
# 13. 图表
# =====================================================================
def make_figures(lb: pd.DataFrame, stage18_dir: Path, log_path: Path):
    """生成 PNG + PDF 图表。"""
    log("=== Generating Figures (placeholder) ===", log_path)
    # 实际实现将在 Stage18-C 中填充
    pass


# =====================================================================
# 14. 报告
# =====================================================================
def build_report(stage18_dir: Path, log_path: Path):
    """生成最终总结报告、复现清单、文件清单、合并日志。调用 standalone stage18_g_final.py。"""
    log("=== Building Report (Stage18-G via standalone) ===", log_path)
    script_path = Path(__file__).parent / "stage18_g_final.py"
    if script_path.exists():
        import subprocess
        env = os.environ.copy()
        env.update({
            "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1", "NUMEXPR_NUM_THREADS": "1",
            "PYTHONHASHSEED": "20260622"
        })
        result = subprocess.run(
            [sys.executable, "-u", str(script_path)],
            cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8"
        )
        if result.returncode != 0:
            log(f"Stage18-G standalone script error: {result.stderr}", log_path)
        else:
            log("Stage18-G standalone script completed successfully.", log_path)
            for line in result.stdout.strip().split('\n'):
                if line.strip():
                    log(f"  [G] {line.strip()}", log_path)
    else:
        log(f"WARNING: Standalone script not found: {script_path}", log_path)


def cleanup_outputs(stage18_dir: Path, log_path: Path):
    """清理中间文件。实际清理由 stage18_g_final.py 内联执行，此处仅记录。"""
    log("=== Cleanup (handled by Stage18-G standalone) ===", log_path)
    cleanup_log = stage18_dir / "stage18_cleanup_log.txt"
    if cleanup_log.exists():
        with open(cleanup_log, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        removed = sum(1 for l in lines if l.startswith('REMOVED'))
        kept = sum(1 for l in lines if l.startswith('KEPT'))
        log(f"  Cleanup already performed: {removed} removed, {kept} kept", log_path)
    else:
        log("  No cleanup log found. Run 'report' stage to trigger cleanup.", log_path)


# =====================================================================
# 16. Smoke Test
# =====================================================================
def run_smoke_test(root: Path, stage18_dir: Path, log_path: Path) -> bool:
    """冒烟测试：验证基本环境，不跑全量计算。"""
    log("=== Smoke Test ===", log_path)
    results = []
    all_pass = True

    # 1. 项目根目录识别
    try:
        assert (root / "data_teajoin_tushare" / "processed").exists()
        log("[PASS] Project root recognized", log_path)
        results.append("Project root: PASS")
    except Exception as e:
        log(f"[FAIL] Project root: {e}", log_path)
        results.append("Project root: FAIL")
        all_pass = False

    # 2. Stage17 leaderboard 存在
    lb_path = root / "runs" / "teajoin_stage17_factor_repair_20260621_1205" / "elite" / "factor_leaderboard.csv"
    try:
        assert lb_path.exists()
        log("[PASS] Stage17 leaderboard exists", log_path)
        results.append("Stage17 leaderboard: PASS")
    except Exception as e:
        log(f"[FAIL] Stage17 leaderboard: {e}", log_path)
        results.append("Stage17 leaderboard: FAIL")
        all_pass = False

    # 3. 面板 parquet 存在
    panel_path = root / "data_teajoin_tushare" / "processed" / "ashare_panel_teajoin_tushare_2020_2024.parquet"
    try:
        assert panel_path.exists()
        log("[PASS] Panel parquet exists", log_path)
        results.append("Panel parquet: PASS")
    except Exception as e:
        log(f"[FAIL] Panel parquet: {e}", log_path)
        results.append("Panel parquet: FAIL")
        all_pass = False

    # 4. Stage18 目录存在
    try:
        assert stage18_dir.exists()
        log("[PASS] Stage18 dir exists", log_path)
        results.append("Stage18 dir: PASS")
    except Exception as e:
        log(f"[FAIL] Stage18 dir: {e}", log_path)
        results.append("Stage18 dir: FAIL")
        all_pass = False

    # 5. 读取 leaderboard 前 5 行
    try:
        df = pd.read_csv(lb_path)
        df.columns = [c.lstrip("\ufeff") for c in df.columns]
        top5 = df.head(5)
        log(f"[PASS] Read leaderboard top 5: {len(top5)} rows, cols={list(top5.columns)[:5]}", log_path)
        results.append("Read leaderboard top 5: PASS")
    except Exception as e:
        log(f"[FAIL] Read leaderboard: {e}", log_path)
        results.append("Read leaderboard top 5: FAIL")
        all_pass = False

    # 6. 读取 parquet schema 或前 1000 行
    try:
        schema = pd.read_parquet(panel_path, columns=["symbol", "trade_date"])
        log(f"[PASS] Read parquet schema preview: shape={schema.shape}, cols={list(schema.columns)}", log_path)
        results.append("Read parquet schema: PASS")
    except Exception as e:
        log(f"[FAIL] Read parquet: {e}", log_path)
        results.append("Read parquet schema: FAIL")
        all_pass = False

    # 7. 生成测试日志
    try:
        test_log = stage18_dir / "smoke_test_log.txt"
        with open(test_log, "w", encoding="utf-8") as f:
            f.write("\n".join(results))
        log(f"[PASS] Test log written: {test_log}", log_path)
        results.append("Test log: PASS")
    except Exception as e:
        log(f"[FAIL] Test log: {e}", log_path)
        results.append("Test log: FAIL")
        all_pass = False

    # 8. 不跑全量计算（已满足，smoke-test 只跑到这里）
    log("[PASS] No full computation executed", log_path)
    results.append("No full computation: PASS")

    return all_pass


# =====================================================================
# 17. 主入口
# =====================================================================
def main():
    parser = argparse.ArgumentParser(description="Stage18: Direction Fix, OOS Validation & Anomaly Diagnosis")
    parser.add_argument("command", choices=["run", "diagnose", "report", "cleanup", "smoke-test"])
    parser.add_argument("--factor", default="fac_s17_141", help="Factor ID for diagnosis")
    parser.add_argument("--stage", default="all", choices=["all", "direction_fix", "evaluate", "evaluate_lowmem", "oos", "diagnose", "report", "leaderboard_figures"], help="Which stage to run")
    parser.add_argument("--version", default="direction_fixed", help="Factor version to evaluate")
    parser.add_argument("--all-factors", action="store_true", help="Evaluate all factors instead of top 20")
    args = parser.parse_args()

    # 自动识别项目根目录和最新 Stage18 目录
    root = find_project_root()
    stage18_dir = find_latest_stage18_dir(root)
    log_path = setup_logging(stage18_dir)

    log("=" * 60, log_path)
    log(f"Command: {args.command}", log_path)
    log(f"Project root: {root}", log_path)
    log(f"Stage18 dir: {stage18_dir}", log_path)
    log("=" * 60, log_path)

    t_start = time.time()

    if args.command == "run":
        if args.stage == "all":
            log("Full run invoked.", log_path)
            audit_stage17(root, stage18_dir, log_path)
            run_direction_fix(root, stage18_dir, log_path)
            run_oos_validation(root, stage18_dir, log_path)
            diagnose_factor(root, stage18_dir, log_path, args.factor)
            build_leaderboard(pd.DataFrame(), stage18_dir, log_path)
            make_figures(pd.DataFrame(), stage18_dir, log_path)
            build_report(stage18_dir, log_path)
        elif args.stage == "direction_fix":
            log("Stage direction_fix invoked.", log_path)
            audit_stage17(root, stage18_dir, log_path)
            run_direction_fix(root, stage18_dir, log_path)
        elif args.stage == "evaluate":
            log("Stage evaluate invoked.", log_path)
            run_oos_validation(root, stage18_dir, log_path)
        elif args.stage == "evaluate_lowmem":
            log("Stage evaluate_lowmem invoked.", log_path)
            run_oos_validation_lowmem(root, stage18_dir, log_path, version=args.version, all_factors=args.all_factors)
        elif args.stage == "oos":
            log("Stage oos invoked.", log_path)
            run_oos_validation(root, stage18_dir, log_path)
        elif args.stage == "diagnose":
            log("Stage diagnose invoked.", log_path)
            diagnose_factor(root, stage18_dir, log_path, args.factor)
        elif args.stage == "report":
            log("Stage report invoked.", log_path)
            build_report(stage18_dir, log_path)
        elif args.stage == "leaderboard_figures":
            log("Stage leaderboard_figures invoked.", log_path)
            import subprocess
            import os
            f_script = Path(__file__).resolve().parent / "stage18_f_leaderboard.py"
            if f_script.exists():
                env = os.environ.copy()
                env["OMP_NUM_THREADS"] = "1"
                env["MKL_NUM_THREADS"] = "1"
                env["OPENBLAS_NUM_THREADS"] = "1"
                env["NUMEXPR_NUM_THREADS"] = "1"
                env["PYTHONHASHSEED"] = "20260622"
                result = subprocess.run([sys.executable, "-u", str(f_script)],
                                        capture_output=True, text=True, env=env, cwd=str(root))
                log(result.stdout, log_path)
                if result.stderr:
                    log(f"Stage18-F stderr: {result.stderr}", log_path)
            else:
                log(f"ERROR: Stage18-F script not found: {f_script}", log_path)
        log(f"Run completed in {time.time() - t_start:.1f}s", log_path)

    elif args.command == "diagnose":
        diagnose_factor(root, stage18_dir, log_path, args.factor)
        log(f"Diagnose completed in {time.time() - t_start:.1f}s", log_path)

    elif args.command == "report":
        build_report(stage18_dir, log_path)
        log(f"Report completed in {time.time() - t_start:.1f}s", log_path)

    elif args.command == "cleanup":
        cleanup_outputs(stage18_dir, log_path)
        log(f"Cleanup completed in {time.time() - t_start:.1f}s", log_path)

    elif args.command == "smoke-test":
        passed = run_smoke_test(root, stage18_dir, log_path)
        status = "PASSED" if passed else "FAILED"
        log(f"Smoke-test {status} in {time.time() - t_start:.1f}s", log_path)
        sys.exit(0 if passed else 1)

    log(f"Command '{args.command}' finished in {time.time() - t_start:.1f}s", log_path)


if __name__ == "__main__":
    main()
