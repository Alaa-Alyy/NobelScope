"""Shared fixture: run the whole Person 5 stage once into a temporary folder."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True  # never write __pycache__ into teammates' folders
P5_DIR = Path(__file__).resolve().parents[1]
# The folder that contains person5/ makes ``import person5`` work in both layouts;
# person5/__init__.py then adds the project root (with src/) itself.
if str(P5_DIR.parent) not in sys.path:
    sys.path.insert(0, str(P5_DIR.parent))

from person5 import PROJECT_ROOT  # noqa: E402

PERSON5_PREFIX = P5_DIR.relative_to(PROJECT_ROOT).as_posix() + "/"


def hash_outside_person5() -> dict[str, str]:
    out = {}
    for path in PROJECT_ROOT.rglob("*"):
        rel = path.relative_to(PROJECT_ROOT).as_posix()
        if not path.is_file() or rel.startswith(PERSON5_PREFIX) or "__pycache__" in rel or ".pytest_cache" in rel:
            continue
        out[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


@pytest.fixture(scope="session")
def p5(tmp_path_factory):
    from person5.run import run

    before = hash_outside_person5()
    out = tmp_path_factory.mktemp("person5_outputs")
    result = run(out)
    return {"result": result, "out": out, "before": before, "after": hash_outside_person5()}
