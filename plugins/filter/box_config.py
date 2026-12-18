"""Give the config.yaml functions to the role's tasks as filters."""

from __future__ import annotations

from ansible.errors import AnsibleFilterError

from ansible_collections.alxb1t.agent_iac.plugins.module_utils.box_config import merged_config


def box_merged_config(base: str, own: str, where: str) -> str:
    """Return merged_config, a refused file failing the task."""
    try:
        return merged_config(base, own, where)
    except ValueError as e:
        raise AnsibleFilterError(str(e)) from None


class FilterModule:
    def filters(self):
        return {"box_merged_config": box_merged_config}
