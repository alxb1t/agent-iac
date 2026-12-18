"""The config.yaml the machine running make writes: the deployment's merged over the base."""

import pytest
import yaml

from box_config import merged_config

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
