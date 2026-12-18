"""The base blueprint: the plugins and the skill its config.yaml enables, and the words both SOUL.md files hold."""

import pytest
import yaml

from conftest import ROOT

CONFIG = ROOT / "blueprints" / "base" / "config.yaml"
SOULS = [ROOT / "blueprints" / "base" / "SOUL.md", ROOT / "examples" / "box" / "blueprint" / "SOUL.md"]
SKILL_DIR = "/opt/hermes/optional-skills/research/llm-wiki"
# What each SOUL.md must say of the KB (0008 design D5, 0009 design D10).
SOUL_WORDS = [
    "/opt/data/kb",
    "Markdown file",
    "before you say it is saved",
    "`llm-wiki`",
    "by themselves",
    "note, note down, write down",
    "remember, save or keep",
    "memory tool",
    "never the place",
]


def config_faults(config):
    """Return what a config lacks of the KB's setup, e.g. `{}` → ["plugins", "skill"]."""
    faults = []
    if config.get("plugins", {}).get("enabled", [])[:2] != ["git-hook", "kb-shell"]:
        faults.append("plugins")
    if SKILL_DIR not in config.get("skills", {}).get("external_dirs", []):
        faults.append("skill")
    return faults


def soul_faults(text):
    """Return the words a SOUL.md lacks, e.g. an empty text → every word of SOUL_WORDS."""
    return [word for word in SOUL_WORDS if word not in text]


def test_the_base_config_enables_git_hook_then_kb_shell_and_the_skill():
    assert config_faults(yaml.safe_load(CONFIG.read_text())) == []


def test_config_check_catches_a_missing_plugin_and_a_missing_skill():
    assert config_faults({"plugins": {"enabled": ["git-hook"]}}) == ["plugins", "skill"]
    assert config_faults({"plugins": {"enabled": ["kb-shell", "git-hook"]}, "skills": {"external_dirs": [SKILL_DIR]}}) == [
        "plugins"
    ]
    assert config_faults({"plugins": {"enabled": ["git-hook", "kb-shell"]}, "skills": {"external_dirs": []}}) == ["skill"]


@pytest.mark.parametrize("soul", SOULS, ids=lambda path: path.parent.parent.name)
def test_each_soul_says_where_a_note_goes(soul):
    assert soul_faults(soul.read_text()) == []


@pytest.mark.parametrize("word", SOUL_WORDS)
def test_soul_check_catches_each_missing_word(word):
    whole = " ".join(SOUL_WORDS)
    assert soul_faults(whole) == []
    assert soul_faults(whole.replace(word, "")) == [word]
