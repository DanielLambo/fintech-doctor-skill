"""Shared test helpers: load the skill's scripts without installing anything."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
FIXTURES = ROOT / "evals" / "fixtures"


def load(name: str):
    """Import scripts/<name>.py by path, the way the skill's own scripts do."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def sample_exam() -> dict:
    """The fictional exam shipped in examples/, as a dict."""
    import json
    return json.loads((ROOT / "examples" / "sample-findings.json").read_text(encoding="utf-8"))
