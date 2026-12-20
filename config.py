"""Configuration for the app-analysis-workflow.

Everything here has a free, local default. No paid API key is required:
the analyzer works fully offline on heuristics alone. If you want an LLM
to sharpen the wording, point FORGE_ENDPOINT at any OpenAI-compatible
chat endpoint (Ollama's default is used below) and set FORGE_MODEL.
"""
import os

FORGE_ENDPOINT = os.getenv("FORGE_ENDPOINT", "http://localhost:11434/v1")
FORGE_MODEL = os.getenv("FORGE_MODEL", "llama3.2")
FORGE_API_KEY = os.getenv("FORGE_API_KEY", "ollama")
FORGE_TIMEOUT_SECONDS = float(os.getenv("FORGE_TIMEOUT_SECONDS", "4"))

APP_NAME = os.getenv("APP_NAME", "MyApp")
