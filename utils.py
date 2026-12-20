"""Heuristic text-mining helpers and the optional local-LLM call.

None of this touches the network unless you explicitly ask for LLM
enrichment, and even then it only talks to the endpoint you configured
in config.py (an Ollama server by default).
"""
import json
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional

from config import FORGE_API_KEY, FORGE_ENDPOINT, FORGE_MODEL, FORGE_TIMEOUT_SECONDS

# Words that show up when people describe a feature of a piece of software.
FEATURE_VOCAB = [
    "dashboard", "sync", "export", "import", "notification", "offline",
    "search", "calendar", "attachment", "integration", "template",
    "collaboration", "automation", "dark mode", "api", "mobile", "recurring",
    "billing", "subscription", "backup", "encryption", "report", "analytics",
    "reminder", "tagging", "comment", "share", "workflow", "login", "sso",
    "widget", "plugin", "webhook",
]

# (regex that flags a complaint, idea template, which side of the match names
# the subject: "before" for "X is slow", "after" for "no X" / "lacks X")
PAIN_PATTERNS = [
    (re.compile(r"\bslow\b", re.I), "Make {subject} faster — the original is reported as slow.", "before"),
    (re.compile(r"\bconfusing\b", re.I), "Simplify {subject} so it isn't confusing.", "before"),
    (re.compile(r"\bexpensive\b", re.I), "Price {subject} fairly for the users priced out of the original.", "before"),
    (re.compile(r"\blimited\b", re.I), "Remove the artificial limit on {subject}.", "before"),
    (re.compile(r"\bno\s+(\w+(?:\s+\w+)?)", re.I), "Add what's missing: {subject}.", "after"),
    (re.compile(r"\blacks?\s+(\w+(?:\s+\w+)?)", re.I), "Build the {subject} the original lacks.", "after"),
    (re.compile(r"\bdoesn'?t support\s+(\w+(?:\s+\w+)?)", re.I), "Support {subject}.", "after"),
    (re.compile(r"\bcan'?t\b", re.I), "Make {subject} possible.", "before"),
    (re.compile(r"\bmissing\s+(\w+(?:\s+\w+)?)", re.I), "Fill the gap: add {subject}.", "after"),
    (re.compile(r"\bhard to\b", re.I), "Make {subject} easy.", "before"),
    (re.compile(r"\bbuggy\b|\bcrash", re.I), "Make {subject} stable.", "before"),
]


def split_sentences(text: str) -> list:
    text = text.replace("\n", " ")
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if p.strip()]


def extract_listed_features(text: str) -> list:
    """Pull out an explicit 'Features: a, b, c' line if the notes have one."""
    found = []
    for line in text.splitlines():
        m = re.match(r"\s*features?\s*:\s*(.+)", line, re.I)
        if m:
            items = re.split(r"[,;]", m.group(1))
            found.extend(i.strip().rstrip(".") for i in items if i.strip())
    return found


def extract_keyword_features(text: str) -> list:
    lower = text.lower()
    return sorted({kw for kw in FEATURE_VOCAB if kw in lower})


def extract_pain_points(text: str) -> list:
    hits = []
    for sentence in split_sentences(text):
        for pattern, _, _ in PAIN_PATTERNS:
            if pattern.search(sentence):
                hits.append(sentence)
                break
    return hits


def generate_ideas(pain_points: list) -> list:
    ideas = []
    for sentence in pain_points:
        for pattern, template, side in PAIN_PATTERNS:
            m = pattern.search(sentence)
            if not m:
                continue
            if side == "after" and m.groups():
                subject = m.group(1).strip()
            elif side == "after":
                subject = sentence[m.end():].strip().strip(",") or "it"
            else:
                subject = sentence[: m.start()].strip().strip(",") or "it"
            if len(subject) > 60:
                subject = subject[-60:]
            ideas.append(template.format(subject=subject))
            break
    # de-duplicate while keeping order
    seen = set()
    unique = []
    for idea in ideas:
        if idea not in seen:
            seen.add(idea)
            unique.append(idea)
    return unique


def call_forge_llm(system_prompt: str, user_prompt: str) -> Optional[str]:
    """POST to an OpenAI-compatible /chat/completions endpoint.

    Returns the assistant text, or None if the endpoint isn't reachable
    (no local model running, no network, whatever). Callers must treat
    None as "fall back to heuristics" -- this is enrichment, not a
    requirement.
    """
    url = FORGE_ENDPOINT.rstrip("/") + "/chat/completions"
    payload = {
        "model": FORGE_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {FORGE_API_KEY}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=FORGE_TIMEOUT_SECONDS) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]
    except (urllib.error.URLError, TimeoutError, OSError, KeyError, ValueError, json.JSONDecodeError):
        return None


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return slug or "app"
