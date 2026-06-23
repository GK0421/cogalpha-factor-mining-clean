"""Winsorization utility.
"""
from __future__ import annotations

import pandas as pd
import numpy as np


def winsorize(
    s: pd.Series,
    lower: float = 0.01,
    upper: float = 0.99,
) -> pd.Series:
    """Winsorize a Series at given quantiles."""
    q_low = s.quantile(lower)
    q_high = s.quantile(upper)
    return s.clip(lower=q_low, upper=q_high)
