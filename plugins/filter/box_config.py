"""Give the config.yaml functions to the role's tasks as filters."""

from __future__ import annotations

import base64

from ansible.errors import AnsibleFilterError

from ansible_collections.alxb1t.agent_iac.plugins.module_utils.box_config import kept_config, merged_config


def box_merged_config(base: str, own: str, where: str) -> str:
    """Return merged_config, a refused file failing the task."""
    try:
        return merged_config(base, own, where)
    except ValueError as e:
        raise AnsibleFilterError(str(e)) from None


def box_kept_config(files: list[str]) -> str:
    """Return kept_config of the staged file, the copy and the live file, each given as a base64 string."""
    staged, copy, live = (base64.b64decode(text) for text in files)
    return kept_config(staged, copy, live)


class FilterModule:
    def filters(self):
        return {"box_merged_config": box_merged_config, "box_kept_config": box_kept_config}
