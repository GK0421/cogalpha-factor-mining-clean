"""Experiment runner for CogAlpha factor mining pipeline."""

import hashlib
import json
import os
import random
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from cogalpha.config import Config
from cogalpha.data.synthetic import generate_synthetic_ohlcv, save_synthetic, load_synthetic
from cogalpha.data.akshare_loader import fetch_ashare_daily, save_to_parquet, load_from_parquet
from cogalpha.data.validator import DataValidator
from cogalpha.llm.mock_provider import MockLLMProvider
from cogalpha.llm.openai_provider import OpenAICompatibleProvider
from cogalpha.agents.agent import AgentRegistry
from cogalpha.factors.parser import FactorParser
from cogalpha.factors.quality import QualityChecker
from cogalpha.factors.leakage import LeakageDetector
from cogalpha.factors.evaluator import FactorEvaluator
from cogalpha.reports.audit_report import AuditReportWriter


class ExperimentRunner:
    """Run the full CogAlpha factor mining pipeline end-to-end."""

    def __init__(self, config: Config):
        self.config = config
        self.seed = None
        self.project_root = Path(__file__).resolve().parents[3]
        self.results_dir = self.project_root / "results"
        self.experiments_dir = self.results_dir / "experiments"
        self.cache_dir = self.results_dir / "cache"
        self.experiments_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def set_seed(self, seed: int) -> None:
        """Set numpy and Python random seeds for reproducibility."""
        self.seed = seed
        np.random.seed(seed)
        random.seed(seed)

    def get_run_dir(self, run_id: str) -> Path:
        """Return the experiment run directory."""
        return self.experiments_dir / run_id

    def _git_commit(self) -> str:
        """Try to get the current git commit hash."""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                check=True,
            )
            return result.stdout.strip()
        except Exception:
            return "unknown"

    def _config_hash(self) -> str:
        """Compute a simple hash of the serialized config."""
        # Use model_dump with redaction to avoid hashing secrets
        raw = json.dumps(self.config.model_dump(), sort_keys=True, ensure_ascii=True)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def _data_hash(self, df: pd.DataFrame) -> str:
        """Compute a simple hash of the DataFrame for reproducibility tracking."""
        # Hash shape + first and last 5 rows + column names
        sample = pd.concat([df.head(5), df.tail(5)])
        payload = json.dumps({
            "shape": df.shape,
            "columns": list(df.columns),
            "sample": sample.to_json(orient="split"),
        }, sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()[:16]

    def _load_data(self) -> pd.DataFrame:
        """Load or generate data according to the config."""
        data_cfg = self.config.data
        source = getattr(data_cfg, "source", "synthetic")
        path = Path(data_cfg.path)

        if source == "akshare":
            if path.exists():
                print(f"Loading real data from {path}")
                df = load_from_parquet(str(path))
            else:
                print("Fetching real A-share data via AKShare...")
                # Convert ISO dates to YYYYMMDD for akshare
                train_start = data_cfg.train_start.replace("-", "")
                test_end = data_cfg.test_end.replace("-", "")
                df = fetch_ashare_daily(
                    start_date=train_start,
                    end_date=test_end,
                    symbols=getattr(data_cfg, "symbols", None),
                    adj=getattr(data_cfg, "adjust", "qfq"),
                )
                save_to_parquet(df, str(path))
            return df
        else:
            # Synthetic fallback
            if not path.exists():
                print(f"Generating synthetic data -> {path}")
                df = generate_synthetic_ohlcv(
                    symbols=data_cfg.symbols,
                    start_date=data_cfg.train_start,
                    end_date=data_cfg.test_end,
                )
                save_synthetic(df, str(path))
            else:
                print(f"Loading synthetic data from {path}")
                df = load_synthetic(str(path))
            return df

    def _get_llm_provider(self):
        """Create LLM provider based on config, with DeepSeek key validation."""
        provider_name = self.config.api.provider.lower()
        if provider_name == "mock":
            return MockLLMProvider()
        elif provider_name in ("openai", "deepseek", "qwen"):
            if provider_name == "openai":
                cfg = self.config.api.openai
            elif provider_name == "deepseek":
                cfg = self.config.api.deepseek
            elif provider_name == "qwen":
                cfg = self.config.api.qwen
            else:
                cfg = self.config.api.openai

            api_key = cfg.api_key
            if provider_name == "deepseek" and (not api_key or api_key.startswith("${")):
                raise ValueError(
                    "DEEPSEEK_API_KEY not set. Please set it in .env or environment variable."
                )
            if not api_key or api_key.startswith("${"):
                raise ValueError(
                    f"API key for provider '{provider_name}' is not set. "
                    f"Please set it via environment variable or in .env file."
                )
            return OpenAICompatibleProvider(
                api_key=api_key,
                base_url=cfg.base_url,
                model=cfg.model,
                max_concurrent=cfg.max_concurrent_requests,
                max_tokens=cfg.max_tokens,
                timeout=cfg.timeout,
                temperature=cfg.temperature,
            )
        else:
            raise ValueError(f"Unknown provider: {provider_name}")

    def _cached_generate(self, prompt: str, provider) -> str:
        """Generate with a simple file-based cache."""
        cache_key = hashlib.sha256(prompt.encode()).hexdigest()
        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            print(f"  [CACHE] Hit for prompt hash {cache_key[:8]}")
            return json.loads(cache_file.read_text(encoding="utf-8"))["response"]

        response = provider.generate_sync(prompt)
        cache_file.write_text(
            json.dumps({"prompt": prompt, "response": response}, ensure_ascii=False),
            encoding="utf-8",
        )
        return response

    def _render_prompts(self) -> list[dict]:
        """Render all prompts without calling the LLM."""
        from cogalpha.agents.prompt_renderer import PromptRenderer
        from cogalpha.agents.registry import get_all_agents

        renderer = PromptRenderer()
        agents = get_all_agents()
        modes = ["mild", "moderate", "creative", "divergent", "concrete"]
        batch_size = self.config.evolution.initial_population_size

        prompts = []
        for i in range(batch_size):
            agent = random.choice(agents)
            mode = random.choice(modes)
            prompt = renderer.render(
                agent_id=agent.agent_id,
                mode=mode,
                invalid_cases="None yet",
                elite_ideas="None yet",
            )
            prompts.append({
                "index": i,
                "agent_id": agent.agent_id,
                "mode": mode,
                "prompt": prompt,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
        return prompts

    def _generate_factors(self, df: pd.DataFrame, dry_run: bool = False) -> list:
        """Generate raw factor outputs, using cache if available."""
        provider = self._get_llm_provider()
        batch_size = self.config.evolution.initial_population_size

        if dry_run:
            return []

        # If mock provider, use its batch helper
        if hasattr(provider, "generate_factors"):
            raw_outputs = provider.generate_factors(n=batch_size)
        else:
            # Real provider: use AgentRegistry with caching
            agents = AgentRegistry(llm_provider=provider)
            # Monkey-patch the provider's generate_sync with caching
            original_generate_sync = provider.generate_sync
            _self = self
            _cache_dir = self.cache_dir
            def _cached_generate_sync(prompt, temperature=0.7, max_tokens=2048, timeout=60):
                cache_key = hashlib.sha256(prompt.encode()).hexdigest()
                cache_file = _cache_dir / f"{cache_key}.json"
                if cache_file.exists():
                    return json.loads(cache_file.read_text(encoding="utf-8"))["response"]
                response = original_generate_sync(prompt, temperature, max_tokens, timeout)
                cache_file.write_text(
                    json.dumps({"prompt": prompt, "response": response}, ensure_ascii=False),
                    encoding="utf-8",
                )
                return response
            provider.generate_sync = _cached_generate_sync
            raw_outputs = agents.generate_batch(batch_size=batch_size)
            provider.generate_sync = original_generate_sync

        return raw_outputs

    def run(self, run_id: str | None = None, dry_run: bool = False) -> dict:
        """Run the full experiment pipeline.

        Args:
            run_id: Optional run identifier. Defaults to a timestamp.
            dry_run: If True, only render prompts and save them without calling the API.

        Returns:
            A dict with run metadata and summary.
        """
        run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        run_dir = self.get_run_dir(run_id)
        run_dir.mkdir(parents=True, exist_ok=True)
        print(f"Run directory: {run_dir}")

        # 1. Load data
        df = self._load_data()
        print(f"Loaded data: {len(df)} rows, columns={list(df.columns)}")

        # 2. Data quality report
        validator = DataValidator(df)
        dq_report = validator.anomaly_report()
        AuditReportWriter.write_data_quality_report(dq_report, str(run_dir / "data_quality_report.md"))
        print("Data quality report saved.")

        # 3. Create manifest
        manifest = {
            "run_id": run_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "config_hash": self._config_hash(),
            "data_hash": self._data_hash(df),
            "git_commit": self._git_commit(),
            "random_seed": self.seed,
            "data_source": getattr(self.config.data, "source", "synthetic"),
            "provider": self.config.api.provider,
            "num_factors_requested": self.config.evolution.initial_population_size,
            "num_factors_generated": 0,
            "num_elite": 0,
            "num_valid": 0,
            "num_invalid": 0,
            "status": "running",
        }
        AuditReportWriter.write_manifest(manifest, str(run_dir / "manifest.json"))

        # 4. Generate factors
        if dry_run:
            print("Dry run mode: rendering prompts only...")
            prompts = self._render_prompts()
            AuditReportWriter.write_prompt_audit(prompts, str(run_dir / "prompt_audit.jsonl"))
            manifest["status"] = "dry_run"
            manifest["num_factors_generated"] = 0
            AuditReportWriter.write_manifest(manifest, str(run_dir / "manifest.json"))
            print(f"Dry run complete. {len(prompts)} prompts saved to {run_dir}")
            return {"run_id": run_id, "dry_run": True, "prompts": prompts, "run_dir": str(run_dir)}

        raw_outputs = self._generate_factors(df, dry_run=False)
        print(f"Generated {len(raw_outputs)} raw factor outputs")

        # 5. Parse factors
        all_factors = []
        for raw in raw_outputs:
            parsed = FactorParser.parse_to_objects(raw, agent_id="exp")
            all_factors.extend(parsed)
        print(f"Parsed {len(all_factors)} factors")

        # 6. Quality check + leakage check
        qc = QualityChecker()
        ld = LeakageDetector()
        valid_factors = []
        for f in all_factors:
            if qc.check(f) and ld.check(f):
                valid_factors.append(f)
        print(f"Valid factors after checks: {len(valid_factors)}")

        # 7. Evaluate
        evaluator = FactorEvaluator(
            df=df,
            train_start=self.config.data.train_start,
            train_end=self.config.data.train_end,
            test_start=self.config.data.test_start,
            test_end=self.config.data.test_end,
        )
        for f in valid_factors:
            evaluator.evaluate_factor(f)
            if f.status == "invalid":
                continue
            if f.metrics.get("composite_score", 0) > 0.15:
                f.status = "elite"
            else:
                f.status = "valid"

        evaluated_count = len([f for f in valid_factors if f.status != "invalid"])
        print(f"Evaluated {evaluated_count} factors")

        # 8. Update manifest
        manifest["num_factors_generated"] = len(all_factors)
        manifest["num_elite"] = len([f for f in all_factors if f.status == "elite"])
        manifest["num_valid"] = len([f for f in all_factors if f.status == "valid"])
        manifest["num_invalid"] = len([f for f in all_factors if f.status == "invalid"])
        manifest["status"] = "completed"
        AuditReportWriter.write_manifest(manifest, str(run_dir / "manifest.json"))

        # 9. Save reports
        AuditReportWriter.write_factor_audit(all_factors, str(run_dir / "factor_audit_report.md"))

        leakage_results = []
        for f in all_factors:
            # Use lightweight keyword check results from LeakageDetector.check
            leakage_results.append({
                "factor_id": f.factor_id,
                "suspected_leakage": any("Future info" in e for e in f.errors),
                "max_diff": "",
                "failed_dates": [],
                "error": "",
            })
        AuditReportWriter.write_leakage_report(leakage_results, str(run_dir / "leakage_report.md"))

        # Save prompt audit (even for real runs, from the cache if possible)
        # For simplicity, just save the rendered prompts
        prompts = self._render_prompts()
        AuditReportWriter.write_prompt_audit(prompts, str(run_dir / "prompt_audit.jsonl"))

        print(f"All reports saved to {run_dir}")
        return {
            "run_id": run_id,
            "run_dir": str(run_dir),
            "manifest": manifest,
            "factors": all_factors,
        }
