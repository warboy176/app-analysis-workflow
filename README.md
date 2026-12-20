<img src="cover.png" alt="app-analysis-workflow" width="100%">

# app-analysis-workflow

**A free, local workflow that turns notes on an existing app's features into a scaffolded original app — no paid API key required.**

An Instagram post ("ai.flow_lab") is handing out a workflow for studying successful software, writing down what you learn, and building your own original product from it. That's a reasonable thing to want: study supported features, document the gap, build something of your own, test it. This is that idea, rebuilt as code you can actually run, with the vague parts made concrete: "study features" means feeding it text you legally copied from somewhere public, and "build your own app" means it writes a real, runnable scaffold to disk.

## What it does

1. **Analyze**: `analyzer.py` reads a plain-text file of an app's public feature notes (a changelog, an app-store description, a features page, your own review — never anything behind a login) and extracts:
   - explicit feature lists (`Features: a, b, c` lines)
   - feature keywords found anywhere in the text (sync, export, offline mode, dark mode, etc.)
   - pain-point sentences (slow, confusing, expensive, limited, missing, "no X")
   - a "do it better" idea for each pain point found
   This runs entirely on regex and keyword matching — zero cost, zero network, deterministic.
2. **Enrich (optional)**: if you point `FORGE_ENDPOINT` at an OpenAI-compatible chat endpoint (an [Ollama](https://ollama.com) server by default), the analyzer asks it to find anything the heuristics missed and merges the reply in. If the endpoint doesn't answer, the heuristic result stands on its own — nothing breaks.
3. **Build**: `app_builder.py` writes an original scaffold: a small stdlib-only Python CLI with one stub command per feature you decided to build, plus a `PRODUCT.md` recording what was studied and where your version should do better. It is a scaffold, not a clone — every command body is a `TODO` for you to fill in.

## Run it

```bash
python3 main.py examples/taskflow_notes.txt --name "My Original App"
```

This studies the included sample notes (a fictional task-management app) and writes a scaffold to `./build/my_original_app/`. Run the result:

```bash
python3 build/my_original_app/main.py --list-features
python3 build/my_original_app/main.py "dark mode"
```

To skip LLM enrichment entirely (the default already falls back gracefully, but to force heuristics-only):

```bash
python3 main.py examples/taskflow_notes.txt --no-llm
```

To use a local model for enrichment, run Ollama and set:

```bash
export FORGE_ENDPOINT="http://localhost:11434/v1"
export FORGE_MODEL="llama3.2"
```

Verify the whole thing works end to end:

```bash
python3 selftest.py
```

## What it is not

- Not a SaaS-cloning tool. It never fetches, scrapes, or reverse-engineers anything — you supply the notes, and they must come from something public and legal to read.
- Not a code generator that writes a finished app. The scaffold is stub functions and a product doc; the actual feature logic is yours to write.
- Not a "million-dollar app" machine. It's a way to turn "I studied X" into a runnable starting point instead of a vague intention.
- Not dependent on any paid API. The default path needs nothing but Python's standard library.

## The honest limits

- The heuristics are simple regex and keyword matching, not real language understanding. Longer or oddly-phrased notes will produce awkward, sometimes grammatically rough "ideas" — that's the cost of zero-cost, zero-dependency analysis.
- The feature vocabulary is a fixed list of ~30 common software-feature words. Anything outside that list only gets picked up if it's in an explicit `Features:` line.
- LLM enrichment is additive, not corrective — it can add features and ideas the heuristics missed, but it doesn't currently rewrite or fix awkward heuristic phrasing.
- The generated scaffold is deliberately minimal (one CLI, one doc). It's a starting skeleton, not a framework.

## How it fits together

| File | Role |
|---|---|
| `main.py` | CLI entry point: reads notes, runs analysis, writes the scaffold |
| `analyzer.py` | Heuristic feature/pain-point extraction + optional LLM merge |
| `app_builder.py` | Templates the analysis into a runnable CLI scaffold + `PRODUCT.md` |
| `utils.py` | Regex helpers, the LLM HTTP call, file I/O |
| `config.py` | Env-var defaults (`FORGE_ENDPOINT`, `FORGE_MODEL`, `FORGE_API_KEY`) |
| `examples/taskflow_notes.txt` | Sample input notes for a fictional app |
| `selftest.py` | End-to-end proof it works, no network or real LLM needed |

Built by Warboy. Free, and it stays free.
