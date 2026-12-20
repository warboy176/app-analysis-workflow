"""Study a piece of software's public feature notes and find the gap.

Feed it plain text you copied from somewhere public and legal: a changelog,
an app-store listing, a product's own "features" page, a review you wrote
yourself. It never fetches anything itself -- no scraping, no logins.

Analysis has two layers:
  1. Heuristics (regex + keyword matching). Always runs. Zero cost, zero
     network, deterministic.
  2. Optional LLM enrichment through utils.call_forge_llm. Only runs if
     use_llm=True and a local/compatible endpoint answers. If it doesn't
     answer, the heuristic result stands on its own.
"""
import json
from typing import Optional

from utils import (
    call_forge_llm,
    extract_keyword_features,
    extract_listed_features,
    extract_pain_points,
    generate_ideas,
)

SYSTEM_PROMPT = (
    "You study software feature lists and user complaints. Given notes about "
    "an existing app, reply with ONLY a JSON object with keys "
    "'extra_features' (array of strings) and 'extra_ideas' (array of strings, "
    "each a concrete way an original, unrelated app could do better). "
    "No prose, no markdown fences."
)


def _merge_llm_reply(analysis: dict, reply: Optional[str]) -> dict:
    if not reply:
        return analysis
    try:
        parsed = json.loads(reply)
    except (json.JSONDecodeError, TypeError):
        return analysis
    extra_features = [f for f in parsed.get("extra_features", []) if isinstance(f, str)]
    extra_ideas = [i for i in parsed.get("extra_ideas", []) if isinstance(i, str)]
    for f in extra_features:
        if f not in analysis["features"]:
            analysis["features"].append(f)
    for i in extra_ideas:
        if i not in analysis["ideas"]:
            analysis["ideas"].append(i)
    if extra_features or extra_ideas:
        analysis["llm_used"] = True
    return analysis


def analyze_notes(notes: str, app_name: str = "the subject app", use_llm: bool = True) -> dict:
    """Run the heuristic pass, then optionally fold in LLM enrichment."""
    listed = extract_listed_features(notes)
    keyword_hits = extract_keyword_features(notes)
    features = []
    for f in listed + keyword_hits:
        if f not in features:
            features.append(f)

    pain_points = extract_pain_points(notes)
    ideas = generate_ideas(pain_points)

    analysis = {
        "app_name": app_name,
        "features": features,
        "pain_points": pain_points,
        "ideas": ideas,
        "llm_used": False,
        "source": "heuristic",
    }

    if use_llm:
        user_prompt = (
            f"App being studied: {app_name}\n\nNotes:\n{notes}\n\n"
            f"Heuristic features already found: {features}\n"
            f"Heuristic pain points already found: {pain_points}\n"
            "Add anything the heuristics missed."
        )
        reply = call_forge_llm(SYSTEM_PROMPT, user_prompt)
        analysis = _merge_llm_reply(analysis, reply)
        if analysis["llm_used"]:
            analysis["source"] = "heuristic+llm"

    return analysis
