"""Tests for Stage21.7 public archive safety and completeness."""
import os, glob, re, pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC_EXPORT = os.path.join(PROJECT_ROOT, "github_export", "cogalpha-factor-mining-clean-public-stage21_7")
FINAL_ARCHIVE = os.path.join(PROJECT_ROOT, "final_archive", "stage21_7_research_strong_production_reject")
RUN_DIR = os.path.join(PROJECT_ROOT, "runs", "teajoin_stage21_7_final_archive_20260623_1127")

def test_final_verdict_exists():
    path = os.path.join(FINAL_ARCHIVE, "FINAL_PROJECT_VERDICT.md")
    assert os.path.exists(path), f"FINAL_PROJECT_VERDICT.md not found at {path}"

def test_final_verdict_contains_research_strong_production_reject():
    path = os.path.join(FINAL_ARCHIVE, "FINAL_PROJECT_VERDICT.md")
    content = open(path, "r", encoding="utf-8").read()
    assert "Research Strong / Production Reject" in content, "Verdict missing expected status"
    assert "REJECT_PRODUCTION" in content, "Verdict missing REJECT_PRODUCTION"

def test_deprecated_register_exists():
    path = os.path.join(FINAL_ARCHIVE, "DEPRECATED_RESULTS_REGISTER.md")
    assert os.path.exists(path), "DEPRECATED_RESULTS_REGISTER.md not found"

def test_public_readme_contains_no_production_claim():
    path = os.path.join(PUBLIC_EXPORT, "README.md")
    content = open(path, "r", encoding="utf-8").read()
    bad_words = ["production ready", "ready for live trading", "deployable alpha", "promising trading strategy"]
    for word in bad_words:
        assert word.lower() not in content.lower(), f"README contains forbidden phrase: {word}"
    assert "REJECT_PRODUCTION" in content, "README should mention REJECT_PRODUCTION"

def test_release_notes_contains_production_reject():
    path = os.path.join(PUBLIC_EXPORT, "RELEASE_NOTES_v2026.06.23-stage21.7.md")
    content = open(path, "r", encoding="utf-8").read()
    assert "REJECT_PRODUCTION" in content, "Release notes missing REJECT_PRODUCTION"
    assert "Production Reject" in content, "Release notes missing Production Reject"

def test_public_export_has_no_env():
    env_files = glob.glob(os.path.join(PUBLIC_EXPORT, "**", ".env*"), recursive=True)
    assert len(env_files) == 0, f".env files found: {env_files}"

def test_public_export_has_no_parquet():
    parquet_files = glob.glob(os.path.join(PUBLIC_EXPORT, "**", "*.parquet"), recursive=True)
    assert len(parquet_files) == 0, f"Parquet files found: {parquet_files}"

def test_public_export_has_no_raw_data():
    raw_patterns = ["*.feather", "*.pkl", "*.pickle", "*.db", "*.sqlite"]
    for pattern in raw_patterns:
        files = glob.glob(os.path.join(PUBLIC_EXPORT, "**", pattern), recursive=True)
        assert len(files) == 0, f"Raw data files ({pattern}) found: {files}"

def test_public_export_has_no_local_absolute_paths():
    for root, dirs, files in os.walk(PUBLIC_EXPORT):
        for file in files:
            if file.endswith((".md", ".txt", ".rst")):
                content = open(os.path.join(root, file), "r", encoding="utf-8", errors="replace").read()
                # Allow <LOCAL_PATH> sanitized paths
                content_clean = content.replace("<LOCAL_PATH>", "")
                # Use non-raw string for regex to avoid raw string backslash issues
                matches = re.findall("[C-DE]:\\\\", content_clean) or re.findall("[C-DE]:/", content_clean)
                assert len(matches) == 0, f"Local path found in {file}: {matches[:3]}"

def test_public_export_has_no_real_tokens():
    token_patterns = [
        r"sk-[a-zA-Z0-9]{20,}",
        r"DEEPSEEK_API_KEY\s*=\s*['\"]\S+['\"](?!\s*#.*Set via)",
        r"OPENAI_API_KEY\s*=\s*['\"]\S+['\"](?!\s*#.*Set via)",
    ]
    for root, dirs, files in os.walk(PUBLIC_EXPORT):
        for file in files:
            if file.endswith(".py"):
                content = open(os.path.join(root, file), "r", encoding="utf-8", errors="replace").read()
                for pattern in token_patterns:
                    matches = re.findall(pattern, content)
                    for m in matches:
                        if "YOUR" not in m and "TEST" not in m and "DUMMY" not in m:
                            assert False, f"Possible token in {file}: {m[:30]}"

def test_final_manifest_exists():
    path = os.path.join(FINAL_ARCHIVE, "FINAL_FILE_MANIFEST.csv")
    assert os.path.exists(path), "FINAL_FILE_MANIFEST.csv not found"

def test_cleanup_rollback_exists():
    path = os.path.join(RUN_DIR, "stage21_7_K_cleanup_rollback.csv")
    assert os.path.exists(path), "Cleanup rollback file not found"

def test_stage21_old_results_marked_deprecated():
    path = os.path.join(FINAL_ARCHIVE, "DEPRECATED_RESULTS_REGISTER.md")
    content = open(path, "r", encoding="utf-8").read()
    assert "Stage21 old" in content, "Deprecated register missing Stage21 old entry"
    assert "DEPRECATED" in content, "Deprecated register missing DEPRECATED status"

def test_stage22_not_allowed():
    path = os.path.join(FINAL_ARCHIVE, "FINAL_PROJECT_VERDICT.md")
    content = open(path, "r", encoding="utf-8").read()
    assert "Stage22 allowed: False" in content, "Verdict missing Stage22 not allowed"

def test_no_push_recorded():
    path = os.path.join(RUN_DIR, "stage21_7_M_git_status_report.md")
    assert os.path.exists(path), "Git status report not found"
    content = open(path, "r", encoding="utf-8").read()
    assert "PUSH = FALSE" in content or "push status = false" in content.lower(), "Git report should record no push"
