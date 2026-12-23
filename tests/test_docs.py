"""docs/ 가 --help 와 어긋나지 않는다. 저장소 밖(sdist)에서는 건너뛴다."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "tools" / "gen_commands_doc.py"
DOCS = ROOT / "docs"

pytestmark = pytest.mark.skipif(not GEN.exists(), reason="sdist — docs 없음")


def test_commands_md_matches_help():
    spec = importlib.util.spec_from_file_location("gen_cli_commands_doc", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main(["--check"]) == 0


def test_public_docs_set_complete():
    names = {p.name for p in DOCS.glob("*.md")}
    assert {"install.md", "auth.md", "commands.md", "examples.md"} <= names
    index = (ROOT / "README.md").read_text(encoding="utf-8")
    for n in ("install.md", "auth.md", "commands.md", "examples.md"):
        assert n in index
