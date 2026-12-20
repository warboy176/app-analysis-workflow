"""End-to-end self-test. No network, no real LLM call -- the LLM path is
exercised with a clearly-labelled canned reply. Prints SELFTEST PASS only
if every check holds; otherwise raises and exits non-zero.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import analyzer
from app_builder import build_scaffold

# CANNED model reply -- not a real LLM call. Used only to prove the JSON
# merge path works without touching a network.
CANNED_LLM_REPLY = json.dumps({
    "extra_features": ["public api"],
    "extra_ideas": ["Ship a documented public API from day one."],
})

SAMPLE_NOTES = Path("examples/taskflow_notes.txt").read_text()


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError("FAIL: " + message)


def main() -> int:
    # 1. Heuristic-only analysis (no LLM involved at all).
    heuristic = analyzer.analyze_notes(SAMPLE_NOTES, app_name="TaskFlow", use_llm=False)
    check(heuristic["llm_used"] is False, "heuristic-only run must not claim LLM use")
    check("recurring tasks" in heuristic["features"], "explicit 'Features:' line should be parsed")
    check("dark mode" in heuristic["features"], "keyword scan should catch 'dark mode'")
    check(len(heuristic["pain_points"]) >= 3, "should find multiple pain points in the sample notes")
    check(any("missing" in i for i in heuristic["ideas"]), "should turn the 'no dark mode' complaint into an idea")

    # 2. LLM-enrichment path, with the network call mocked to a canned reply.
    with patch("analyzer.call_forge_llm", return_value=CANNED_LLM_REPLY):
        enriched = analyzer.analyze_notes(SAMPLE_NOTES, app_name="TaskFlow", use_llm=True)
    check(enriched["llm_used"] is True, "canned reply should be merged and flagged")
    check("public api" in enriched["features"], "canned extra_features should be merged in")
    check(enriched["source"] == "heuristic+llm", "source should reflect the merge")

    # 2b. If the endpoint is unreachable, the heuristic result must stand alone.
    with patch("analyzer.call_forge_llm", return_value=None):
        offline = analyzer.analyze_notes(SAMPLE_NOTES, app_name="TaskFlow", use_llm=True)
    check(offline["llm_used"] is False, "unreachable endpoint must fall back cleanly")
    check(offline["features"] == heuristic["features"], "fallback must match the heuristic-only result")

    # 3. Build a real scaffold from the heuristic analysis and run it for real.
    tmp_dir = tempfile.mkdtemp(prefix="co_app_analysis_selftest_")
    try:
        manifest = build_scaffold(heuristic, tmp_dir)
        main_path = Path(manifest["main"])
        product_path = Path(manifest["product_doc"])
        check(main_path.exists(), "scaffold main.py should be written")
        check(product_path.exists(), "scaffold PRODUCT.md should be written")

        product_text = product_path.read_text()
        check("dark mode" in product_text, "PRODUCT.md should list the studied features")
        check("Add what's missing: dark mode." in product_text, "PRODUCT.md should list the ideas")

        result = subprocess.run(
            [sys.executable, str(main_path), "--list-features"],
            capture_output=True, text=True, timeout=30,
        )
        check(result.returncode == 0, f"generated scaffold should run cleanly, got: {result.stderr}")
        check("dark mode" in result.stdout, "scaffold --list-features should print the features it stubs out")

        result2 = subprocess.run(
            [sys.executable, str(main_path), "dark mode"],
            capture_output=True, text=True, timeout=30,
        )
        check(result2.returncode == 0, "running a generated feature stub should exit cleanly")
        check("dark mode" in result2.stdout, "the stub should name the feature it's standing in for")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
