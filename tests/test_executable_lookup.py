"""Tests for PATH-independent executable lookup in chezmoi templates."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

_ROOT = Path(__file__).parent.parent
_CHEZMOI = _ROOT / "chezmoi"


def _write_executable(path: Path) -> None:
    """Create an executable stub at a path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    path.chmod(0o755)


def test_templates_do_not_use_lookpath() -> None:
    """Templates must not resolve tools from the caller's PATH."""
    pattern = re.compile(r'\blookPath\s+"')
    offenders = [
        str(path.relative_to(_CHEZMOI))
        for path in _CHEZMOI.rglob("*.tmpl")
        if pattern.search(path.read_text(encoding="utf-8"))
    ]
    assert offenders == []


def test_code_ruff_path_ignores_project_path_and_prefers_koopa(tmp_path: Path) -> None:
    """A project venv and ~/.local/bin cannot override koopa's executable."""
    home = tmp_path / "home"
    koopa_prefix = tmp_path / "koopa"
    koopa_ruff = koopa_prefix / "bin" / "ruff"
    _write_executable(koopa_ruff)
    _write_executable(home / ".local" / "bin" / "ruff")

    project_bin = tmp_path / "project" / ".venv" / "bin"
    _write_executable(project_bin / "ruff")
    _write_executable(project_bin / "marimo")

    env = {
        **os.environ,
        "HOME": str(home),
        "KOOPA_PREFIX": str(koopa_prefix),
        "PATH": str(project_bin),
    }
    chezmoi = shutil.which("chezmoi")
    assert chezmoi is not None
    result = subprocess.run(
        [
            chezmoi,
            f"--source={_CHEZMOI}",
            "execute-template",
            "--file",
            str(_CHEZMOI / "dot_config" / "Code" / "User" / "settings.json.tmpl"),
        ],
        capture_output=True,
        check=True,
        env=env,
        text=True,
    )
    settings = json.loads(result.stdout)

    assert settings["ruff.path"] == [str(koopa_ruff)]
    assert "marimo.lsp.path" not in settings
    assert str(project_bin) not in result.stdout
