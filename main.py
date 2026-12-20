"""CLI: study an app's public feature notes, then scaffold your own.

Usage:
    python main.py examples/taskflow_notes.txt --name "My Original App"
"""
import argparse
import json
import sys
from pathlib import Path

from analyzer import analyze_notes
from app_builder import build_scaffold
from config import APP_NAME


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notes_file", help="text file with the app's public feature notes")
    parser.add_argument("--name", default=APP_NAME, help="name for the app you're building")
    parser.add_argument("--out", default="./build", help="directory to write the scaffold into")
    parser.add_argument("--no-llm", action="store_true", help="skip local-LLM enrichment, heuristics only")
    args = parser.parse_args(argv)

    notes_path = Path(args.notes_file)
    if not notes_path.exists():
        print(f"error: {notes_path} not found", file=sys.stderr)
        return 1
    notes = notes_path.read_text()

    analysis = analyze_notes(notes, app_name=args.name, use_llm=not args.no_llm)

    print("=== Analysis ===")
    print(json.dumps(analysis, indent=2))

    manifest = build_scaffold(analysis, args.out)
    print("\n=== Scaffold written ===")
    for label, path in manifest.items():
        print(f"{label}: {path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
