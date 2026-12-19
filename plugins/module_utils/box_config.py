"""Choose the config.yaml a box gets, on the machine running make.

Why pure functions: 0011-model-and-client design D1.
"""

from __future__ import annotations

import yaml


MODEL_VALUES = 16


def _mapping(text: str | bytes) -> dict | None:
    """Return the mapping a YAML text holds, or None where it does not parse or holds anything else."""
    try:
        value = yaml.safe_load(text)
    except Exception:  # why: a bad tag raises more than yaml.YAMLError, e.g. `!!timestamp x`
        return None
    return value if isinstance(value, dict) else None


def _merge(base: dict, own: dict) -> dict:
    merged = dict(base)
    for key, value in own.items():
        under = merged.get(key)
        if isinstance(under, dict) and value is None:
            continue  # why: a key left with no value must not take the base's mapping out
        merged[key] =_merge(under, value) if isinstance(under, dict) and isinstance(value, dict) else value
    return merged


def _dump(value: dict) -> str:
    return yaml.safe_dump(value, sort_keys=False, default_flow_style=False, allow_unicode=True)


def merged_config(base: str, own: str, where: str) -> str:
    """Return the deployment's config.yaml merged over the base: a mapping key by key, any other value whole.

    An empty value over a mapping of the base keeps that mapping.
    e.g."a: {b: 1, c: 2}" under "a: {c: 3}" → a.b 1, a.c 3
    """
    mine = _mapping(own)
    if mine is None:
        raise ValueError(f"{where} does not parse as a YAML mapping")
    return _dump(_merge(yaml.safe_load(base), mine))


def _plain_block(value: object) -> bool:
    """Return whether a model value is a mapping of at most MODEL_VALUES plain values under string keys."""
    return (
        isinstance(value, dict)
        and len(value) <= MODEL_VALUES
        and all(isinstance(k, str) and isinstance(v, (str, int, float, type(None))) for k, v in value.items())
    )


def kept_config(staged: bytes, copy: bytes, live: bytes) -> str:
    """Return the config.yaml the sync writes as the live file, or "" for the blueprint's file as it is.

    The live model block is kept unless the blueprint's changed since the copy: 0011-model-and-client design D2.
    """
    blueprint, last, saved = (_mapping(text) for text in (staged, copy, live))
    if blueprint is None or last is None or saved is None:
        return ""
    model = saved.get("model")
    if blueprint.get("model") != last.get("model") or not _plain_block(model) or model == blueprint.get("model"):
        return ""
    return _dump({**blueprint, "model": model})
