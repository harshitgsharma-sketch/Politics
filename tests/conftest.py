"""Shared helpers: run a repo script inside a throw-away copy of the repo layout, on fixture data only.

Every analysis script resolves its paths from its own location (ROOT = parents[1]), so copying the script into
tmp/<same relative path> and writing fixtures under tmp/ makes it read only the fixtures. No network is used.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "analysis"))


class Sandbox:
    def __init__(self, root):
        self.root = Path(root)

    def copy(self, *rels):
        """Copy repo files or folders (relative paths) into the sandbox."""
        for rel in rels:
            src, dst = REPO / rel, self.root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.is_dir():
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(src, dst)
        return self

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def run(self, rel, *args, check=True):
        r = subprocess.run([sys.executable, str(self.root / rel), *args], cwd=self.root, capture_output=True, text=True)
        if check and r.returncode != 0:
            raise AssertionError(f"{rel} exited {r.returncode}\nSTDOUT\n{r.stdout}\nSTDERR\n{r.stderr}")
        return r


@pytest.fixture
def sandbox(tmp_path):
    return Sandbox(tmp_path)
