"""Person 5 — Dates & Transformation Lead (NobelScope, Project 4).

Works in two layouts (see settings.py): the handoff folder (``<handoff>/person5`` next to
``person1_to_3/`` and ``person4/``) or the team repository (``person5/`` at the repository root next to
``person4/``, ``data/`` and ``src/``). Teammates' files are only read.
"""
import sys
from pathlib import Path

# Importing teammates' ``src`` modules must not write ``__pycache__`` into their folders.
sys.dont_write_bytecode = True


def _project_root() -> Path:
    """Nearest ancestor that holds the stage code of Persons 1-3 (``src/``) and ``config.yaml``."""
    for parent in Path(__file__).resolve().parents:
        if (parent / "src" / "integration.py").exists() and (parent / "config.yaml").exists():
            return parent
    raise RuntimeError("Project root with src/ and config.yaml not found above person5/")


PROJECT_ROOT = _project_root()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
