"""Tests for the shared global agent instructions and AI attribution guards."""

import json
import os
import stat
import subprocess
from pathlib import Path

import pytest

_CHEZMOI = Path(__file__).parent.parent / "chezmoi"
_COMMIT_MSG_HOOK = _CHEZMOI / "dot_config" / "git" / "hooks" / "executable_commit-msg"


def _render_template(rel_path: str) -> str:
    result = subprocess.run(
        [
            "chezmoi",
            f"--source={_CHEZMOI}",
            "execute-template",
            "--file",
            str(_CHEZMOI / rel_path),
        ],
        capture_output=True,
        check=True,
        text=True,
    )
    return result.stdout


@pytest.mark.parametrize("template", ["dot_codex/AGENTS.md.tmpl", "dot_gemini/GEMINI.md.tmpl"])
def test_global_agent_instructions_render(template: str) -> None:
    """Codex and Gemini instructions render the shared base including no-AI-coauthor rule."""
    rendered = _render_template(template)
    assert (_CHEZMOI / "dot_claude" / "CLAUDE.md").read_text().strip() in rendered
    assert "Co-authored-by" in rendered


def test_copilot_settings_disable_coauthor() -> None:
    """Copilot CLI user settings disable Co-authored-by trailers."""
    settings = json.loads(_render_template("private_dot_copilot/private_settings.json.tmpl"))
    assert settings["includeCoAuthoredBy"] is False


def test_vscode_settings_disable_ai_coauthor() -> None:
    """VS Code settings disable both Agent Host and Git AI co-authoring."""
    settings = json.loads(_render_template("dot_config/Code/User/settings.json.tmpl"))
    assert settings["chat.agentHost.copilot.includeCoAuthoredBy"] is False
    assert settings["git.addAICoAuthor"] == "off"
    profiles = settings.get("terminal.integrated.profiles.osx", {})
    for shell_name in ("bash", "zsh"):
        if shell_name in profiles:
            # Combined "-il" fails VS Code's shell-integration arg matcher (unsupportedArgs).
            assert profiles[shell_name]["args"] == ["-i", "-l"]


def test_claude_settings_disable_attribution() -> None:
    """Claude Code user settings clear commit and PR attribution."""
    settings = json.loads(_render_template("dot_claude/settings.json.tmpl"))
    assert settings["attribution"] == {"commit": "", "pr": "", "sessionUrl": False}


@pytest.mark.parametrize(
    "trailer",
    [
        "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>",
        "Co-authored-by: Claude Opus 4 <noreply@anthropic.com>",
        "Co-authored-by: Gemini Code Assist <gemini@google.com>",
        "Signed-off-by: Antigravity <antigravity@google.com>",
        "Generated with [Claude Code](https://claude.com/claude-code)",
    ],
)
def test_commit_msg_hook_blocks_ai_trailers(tmp_path: Path, trailer: str) -> None:
    """Global commit-msg hook rejects Copilot, Claude, and Gemini trailers."""
    msg = tmp_path / "COMMIT_EDITMSG"
    msg.write_text(f"feat: sample change\n\n{trailer}\n", encoding="utf-8")
    result = subprocess.run(
        ["sh", str(_COMMIT_MSG_HOOK), str(msg)],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "AI co-author" in result.stderr


def test_commit_msg_hook_allows_human_coauthor_and_delegates(tmp_path: Path) -> None:
    """Human Co-authored-by trailers pass and repo .githooks/commit-msg is delegated."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    repo_hooks = tmp_path / ".githooks"
    repo_hooks.mkdir()
    marker = tmp_path / "delegated"
    delegated = repo_hooks / "commit-msg"
    delegated.write_text(f'#!/bin/sh\necho "$1" > "{marker}"\n', encoding="utf-8")
    delegated.chmod(delegated.stat().st_mode | stat.S_IXUSR)

    msg = tmp_path / "COMMIT_EDITMSG"
    msg.write_text(
        "fix: pair programmed fix\n\nCo-authored-by: Jane Doe <jane@example.com>\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        ["sh", str(_COMMIT_MSG_HOOK), str(msg)],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert marker.read_text(encoding="utf-8").strip() == str(msg)
    assert os.access(_COMMIT_MSG_HOOK, os.R_OK)
