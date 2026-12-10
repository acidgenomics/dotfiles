"""Tests for git include-file migration in the installer."""

import runpy
from pathlib import Path

_ROOT = Path(__file__).parent.parent
_INSTALL = runpy.run_path(str(_ROOT / "install"))


def test_migrate_git_config_names(tmp_path: Path) -> None:
    """Legacy names move to free new names; existing new files win."""
    git_dir = tmp_path / ".config" / "git"
    git_dir.mkdir(parents=True)
    (git_dir / "config-personal").write_text("personal\n")
    (git_dir / "config-work").write_text("legacy work\n")
    (git_dir / "config-identity-work").write_text("current work\n")
    (git_dir / "dracula-pro0-colorblind.gitconfig").write_text("[color]\n")
    _INSTALL["_migrate_git_config_names"](str(tmp_path))
    assert (git_dir / "config-identity-personal").read_text() == "personal\n"
    assert not (git_dir / "config-personal").exists()
    assert (git_dir / "config-identity-work").read_text() == "current work\n"
    assert (git_dir / "config-work").read_text() == "legacy work\n"
    assert not (git_dir / "config-identity-default").exists()
    assert not (git_dir / "dracula-pro-colorblind.gitconfig").exists()


def test_migrate_git_config_names_without_git_dir(tmp_path: Path) -> None:
    """A home without ~/.config/git is left untouched."""
    _INSTALL["_migrate_git_config_names"](str(tmp_path))
    assert not (tmp_path / ".config").exists()
