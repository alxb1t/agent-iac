"""The config.yaml the machine running make writes: the deployment's merged over the base, a saved model block kept."""

import pytest
import yaml

from box_config import kept_config, merged_config
from conftest import ROOT

BASE = """---
model:
  provider: openrouter
plugins:
  enabled:
    - git-hook
    - kb-shell
skills:
  external_dirs:
    - /opt/hermes/optional-skills/research/llm-wiki
"""
WHERE = "/example/blueprint/config.yaml"


def merged(own):
    return yaml.safe_load(merged_config(BASE, own, WHERE))


def test_a_deployments_mapping_is_merged_key_by_key():
    own = "model:\n  default: example/model\nterminal:\n  timeout: 60\n"
    assert merged(own) == {
        **yaml.safe_load(BASE),
        "model": {"provider": "openrouter", "default": "example/model"},
        "terminal": {"timeout": 60},
    }
    # The keys keep their order, in block style, as UTF-8 text.
    assert merged_config("b:\n  d: 1\n", "a: é\nb:\n  c: [2]\n", WHERE) == "b:\n  d: 1\n  c:\n  - 2\na: é\n"
    # A key left with no value keeps the base's mapping, at any depth: a base key is not taken out.
    assert merged("model:\nskills:\n") == yaml.safe_load(BASE)
    assert yaml.safe_load(merged_config("a: {b: {c: 1}}\n", "a:\n  b:\n", WHERE)) == {"a": {"b": {"c": 1}}}


def test_a_list_or_a_plain_value_replaces_the_bases_whole():
    own = "model: example/model\nplugins:\n  enabled: [example]\nskills:\n  external_dirs: []\n"
    assert merged(own) == {"model": "example/model", "plugins": {"enabled": ["example"]}, "skills": {"external_dirs": []}}
    assert yaml.safe_load(merged_config("a: 1\nb: [1]\n", "a: {c: 2}\nb: null\n", WHERE)) == {"a": {"c": 2}, "b": None}


@pytest.mark.parametrize(
    "own",
    ["- model\n", "", "model\n", "model: [\n", "model: !!timestamp x\n"],
    ids=["list", "empty", "plain", "broken", "bad-tag"],
)
def test_a_config_that_is_no_mapping_is_refused_naming_it(own):
    with pytest.raises(ValueError, match=WHERE):
        merged_config(BASE, own, WHERE)


# 0011-model-and-client design D8.
def test_the_examples_config_names_a_model_and_keeps_the_bases_rest():
    base = (ROOT / "blueprints" / "base" / "config.yaml").read_text()
    path = ROOT / "examples" / "box" / "blueprint" / "config.yaml"
    own = path.read_text()
    assert yaml.safe_load(own) == {"model": {"default": "anthropic/claude-haiku-5.5"}}
    expected = yaml.safe_load(base)
    expected["model"]["default"] = "anthropic/claude-haiku-5.5"
    assert yaml.safe_load(merged_config(base, own, str(path))) == expected


STAGED =b"model:\n  provider: openrouter\n  default: example/model\nplugins:\n  enabled:\n  - git-hook\n"
# The blueprint the last sync wrote: the same model block, its keys in another order, and another list.
COPY = b"model:\n  default: example/model\n  provider: openrouter\nplugins:\n  enabled: []\n"
LOGIN = "model:\n  provider: example-login\n  default: example/other\n  api_key: null\n  retries: 3\n  stream: true\n"
LIVE = f"_config_version: 5\n{LOGIN}onboarding: done\n".encode()


def block_of(size):
    return "model:\n" + "".join(f"  key{n}: value\n" for n in range(size))


# 0011-model-and-client design D2.
def test_a_saved_model_block_is_kept_while_the_blueprints_is_unchanged():
    assert kept_config(STAGED, COPY, LIVE) == f"{LOGIN}plugins:\n  enabled:\n  - git-hook\n"
    # A blueprint that names no model keeps a saved one too.
    assert kept_config(b"a: 1\n", b"a: 2\n", LIVE) == f"a: 1\n{LOGIN}"
    assert kept_config(STAGED, COPY, block_of(16).encode()) == f"{block_of(16)}plugins:\n  enabled:\n  - git-hook\n"


@pytest.mark.parametrize(
    ("staged", "copy"),
    [
        (STAGED, b"model:\n  provider: openrouter\nplugins:\n  enabled: []\n"),
        (STAGED, b"plugins:\n  enabled: []\n"),
        (b"plugins:\n  enabled:\n  - git-hook\n", COPY),
        (STAGED, b""),
        (STAGED, b"- model\n"),
        (STAGED, b"model: [\n"),
        (STAGED, b"model: !!timestamp x\n"),
        (b"", COPY),
        (b"- model\n", COPY),
    ],
    ids=["another block", "a block added", "a block dropped", "no copy", "copy a list", "copy broken", "copy bad-tag"]
    + ["nothing staged", "staged a list"],
)
def test_the_blueprints_block_wins(staged, copy):
    assert kept_config(staged, copy, LIVE) == ""


@pytest.mark.parametrize(
    "live",
    [
        b"",
        b"- model\n",
        b"model: [\n",
        b"model: !!timestamp x\n",
        b"model: \xff\n",
        b"onboarding: done\n",
        b"model: example/model\n",
        b"model:\n- example/model\n",
        block_of(17).encode(),
        b"model:\n  1: example\n",
        b"model:\n  nested:\n    provider: example\n",
        b"model:\n  listed:\n  - example\n",
        b"model:\n  dated: 2026-01-01\n",
    ],
    ids=["no file", "list", "broken", "bad-tag", "not text", "no block", "plain block", "listed block"]
    + ["17 values", "key no string", "value a mapping", "value a list", "value a date"],
)
def test_a_live_block_that_cannot_be_taken_counts_as_none(live):
    assert kept_config(STAGED, COPY, live) == ""


def test_a_live_block_equal_to_the_blueprints_leaves_its_file():
    live = b"onboarding: done\nmodel:\n  default: example/model\n  provider: openrouter\n"
    assert kept_config(STAGED, COPY, live) == ""
