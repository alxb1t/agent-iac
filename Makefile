# The gate: the one list of the commands that say a change is done. Prose names
# `make gate` and never copies them. A new command lands through a change whose
# cut names this recipe in a task.
.PHONY: gate

# The gate also runs in a sandbox with no network and no write outside the tree, so Ansible keeps its
# state here and lint downloads nothing.
export ANSIBLE_HOME := $(CURDIR)/.ansible

# The playbooks resolve the collection's own FQCNs, so it is installed before lint and the syntax
# check; neither needs its dependencies.
COLLECTIONS = .ansible/collections
export ANSIBLE_COLLECTIONS_PATH := $(CURDIR)/$(COLLECTIONS)

gate:
	openspec validate --all --strict --no-interactive
	uv run yamllint .
	uv run ansible-galaxy collection install --force --no-deps -p $(COLLECTIONS) . >/dev/null
	uv run ansible-lint --offline
	uv run ansible-playbook --syntax-check playbooks/*.yml
	uv run pytest -q
