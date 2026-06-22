"""Factor execution sandbox.

Runs factor code in a restricted namespace.
Never passes forward_return, test_metrics, or holdout data to the factor.
"""
from __future__ import annotations

import re
from typing import Any

import pandas as pd
import numpy as np


# Allowed imports for the sandbox
ALLOWED_NAMES = {
    "pd": pd,
    "np": np,
    "pandas": pd,
    "numpy": np,
    "math": __import__("math"),
    "sqrt": np.sqrt,
    "log": np.log,
    "exp": np.exp,
    "abs": np.abs,
    "sign": np.sign,
    "rank": lambda x: x.rank(),
    "zscore": lambda x: (x - x.mean()) / x.std(),
    "min": np.minimum,
    "max": np.maximum,
    "mean": np.mean,
    "std": np.std,
    "sum": np.sum,
    "cov": np.cov,
    "corr": np.corrcoef,
    "where": np.where,
    "clip": np.clip,
    "isnan": np.isnan,
    "isinf": np.isinf,
    "nan": np.nan,
    "inf": np.inf,
}

# Forbidden patterns in code string
FORBIDDEN_PATTERNS = [
    r"\beval\b",
    r"\bexec\b",
    r"\bopen\s*\(",
    r"\bos\.",
    r"\bsys\.",
    r"\bsubprocess\b",
    r"\bsocket\.",
    r"\brequests\.",
    r"\burllib\.",
    r"\bpathlib\b",
    r"\bpickle\b",
    r"\bimportlib\b",
    r"\b__import__\b",
    r"\bcompile\b",
    r"\binput\b",
    r"\bprint\b",
    r"\bwrite\b",
    r"\bappend\b",
]


def extract_function(code: str, func_name: str = "factor") -> str:
    """Extract a single function definition from raw code."""
    match = re.search(rf"def\s+{re.escape(func_name)}\s*\([^)]*\):\s*(.*?)(?=\ndef\s+|\Z)", code, re.DOTALL)
    if match:
        return f"def {func_name}{match.group(0).split(func_name, 1)[1]}"
    # If no function found, try to wrap the whole expression
    stripped = code.strip()
    if stripped:
        return f"def {func_name}(df):\n    return {stripped}"
    return ""


class FactorExecutor:
    """Execute factor code in a restricted sandbox."""

    def __init__(self, allowed_names: dict[str, Any] | None = None):
        self.allowed_names = allowed_names or ALLOWED_NAMES

    def _check_forbidden(self, code: str) -> str | None:
        """Return error message if forbidden pattern found, else None."""
        for pattern in FORBIDDEN_PATTERNS:
            if re.search(pattern, code, re.IGNORECASE):
                return f"Forbidden pattern detected: {pattern}"
        return None

    def _strip_prohibited_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove columns that factors should never see."""
        prohibited = {col for col in df.columns if col.startswith("fwd_")}
        prohibited |= {col for col in df.columns if col.startswith("test_")}
        prohibited |= {col for col in df.columns if col.startswith("holdout_")}
        prohibited |= {"future_return", "next_return", "target", "label"}
        if prohibited:
            return df.drop(columns=list(prohibited & set(df.columns)))
        return df

    def execute(self, code: str, df: pd.DataFrame) -> pd.Series | None:
        """Execute factor code on a DataFrame.

        Returns a pandas Series aligned with df's index, or None on error.
        """
        error = self._check_forbidden(code)
        if error:
            return None

        df_clean = self._strip_prohibited_columns(df)

        # Build restricted namespace
        namespace = dict(self.allowed_names)
        namespace["df"] = df_clean

        # Extract and compile function
        func_code = extract_function(code)
        if not func_code:
            return None

        try:
            exec(func_code, namespace)
        except Exception as e:
            return None

        func_name = re.search(r"def\s+(\w+)", func_code).group(1)
        func = namespace.get(func_name)
        if func is None:
            return None

        try:
            result = func(df_clean)
        except Exception as e:
            return None

        if result is None:
            return None

        # Ensure it's a pandas Series
        if not isinstance(result, pd.Series):
            try:
                result = pd.Series(result, index=df_clean.index)
            except Exception:
                return None

        return result
