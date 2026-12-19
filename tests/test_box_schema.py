"""The box.yaml and manifest validators: each fault is named, and the valid input is its twin."""

import pytest

from box_schema import (
    BOX_KEYS,
    MANIFEST_KEYS,
    known_runtimes,
    missing_secrets,
    read_recipients,
    throwaway_recipients,
    validate_box,
    validate_manifest,
)
from conftest import EXAMPLE_RECIPIENT, ROOT, VALID_BOX


def test_valid_box_is_accepted():
    assert validate_box(dict(VALID_BOX)) == []


@pytest.mark.parametrize("key", BOX_KEYS)
def test_each_missing_key_is_named(key):
    box = {k: v for k, v in VALID_BOX.items() if k != key}
    assert validate_box(box) == [f"box.yaml: missing key {key}"]


def test_extra_key_is_named():
    assert validate_box({**VALID_BOX, "allowed_users": "1"}) == ["box.yaml: unknown key allowed_users"]


def test_every_fault_is_named_at_once():
    box = {k: v for k, v in VALID_BOX.items() if k != "backup"}
    box["allowed_users"] = "1"
    assert validate_box(box) == ["box.yaml: missing key backup", "box.yaml: unknown key allowed_users"]


def test_unknown_runtime_names_it_and_the_known_ones():
    errors = validate_box({**VALID_BOX, "runtime": "nope"})
    assert errors == ["box.yaml: unknown runtime nope; known: hermes"]


def test_known_runtimes_reads_the_shipped_manifests():
    assert known_runtimes() == ["hermes"]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("name", "Example"),
        ("name", "x"),
        ("version", ""),
        ("backup", "example-nas:/srv"),
        ("backup", "sftp:backup@example-nas:/srv/restic/example"),
        ("backup", "r2:0123456789ABCDEF0123456789ABCDEF/example-backups"),
        ("backup", "r2:0123456789abcdef/example-backups"),
        ("backup", "r2:0123456789abcdef0123456789abcdef/Example"),
        ("backup", "r2:0123456789abcdef0123456789abcdef/example-backups\n"),
        ("backup", "r2:0123456789abcdef0123456789abcdef.de/example-backups"),
        ("backup", "r2:0123456789abcdef0123456789abcdef.EU/example-backups"),
        ("backup", "r2:0123456789abcdef0123456789abcdef./example-backups"),
        ("target", 3),
        ("kb", "https://github.com/example/example-kb.git"),
        ("kb", "git@gitlab.com:example/example-kb.git"),
        ("kb", "git@github.com:example/example-kb.git\n"),
        ("kb", 3),
    ],
)
def test_bad_value_is_refused(key, value):
    errors = validate_box({**VALID_BOX, key: value})
    assert len(errors) == 1 and key in errors[0]


@pytest.mark.parametrize("jurisdiction", ["eu", "us", "fedramp"])
def test_a_box_with_a_jurisdiction_is_accepted(jurisdiction):
    backup = f"r2:0123456789abcdef0123456789abcdef.{jurisdiction}/example-backups"
    assert validate_box({**VALID_BOX, "backup": backup}) == []


def test_box_with_kb_is_accepted():
    assert validate_box({**VALID_BOX, "kb": "git@github.com:example/example-kb.git"}) == []


def test_hermes_manifest_is_valid(hermes):
    assert validate_manifest(hermes) == []
    assert hermes["state"] == ["/opt/data"]
    assert hermes["env"] == [
        "TELEGRAM_BOT_TOKEN",
        "TELEGRAM_ALLOWED_USERS",
        "OPENROUTER_API_KEY",
        "HERMES_DASHBOARD_BASIC_AUTH_USERNAME",
        "HERMES_DASHBOARD_BASIC_AUTH_PASSWORD_HASH",
        "HERMES_DASHBOARD_BASIC_AUTH_SECRET",
    ]
    assert hermes["optional_env"] == ["VOICE_TOOLS_OPENAI_KEY"]
    assert hermes["ports"] == [9119]
    assert hermes["backup"] == ["hermes", "backup", "-o", "{archive}"]
    assert hermes["restore"] == ["hermes", "import", "--force", "{archive}"]


@pytest.mark.parametrize("key", ["backup", "restore"])
@pytest.mark.parametrize(
    "argv",
    [["hermes", "backup"], ["{archive}", "{archive}"], [], "hermes backup -o {archive}", ["hermes", 3, "{archive}"]],
)
def test_command_without_one_archive_is_refused(hermes, key, argv):
    assert validate_manifest({**hermes, key: argv}) == [
        f"manifest: {key} must be a non-empty list of strings holding {{archive}} exactly once"
    ]


# The variables that point the skills and the sync plugin at the KB; the role clones it to <blueprint_mount>/kb.
KB_VARIABLES = ("WIKI_PATH", "OBSIDIAN_VAULT_PATH", "GIT_HOOK_ROOTS")


def kb_path_errors(manifest):
    """Return each KB variable not set to <blueprint_mount>/kb, e.g. {"WIKI_PATH": "/x"} → ["WIKI_PATH"]."""
    kb = f"{manifest['blueprint_mount']}/kb"
    return [k for k in KB_VARIABLES if manifest["environment"].get(k) != kb]


def test_every_kb_path_is_the_cloned_path(hermes):
    assert kb_path_errors(hermes) == []


def test_kb_path_check_catches_a_drifted_path(hermes):
    manifest = {**hermes, "environment": {**hermes["environment"], "WIKI_PATH": "/opt/data/wiki"}}
    assert kb_path_errors(manifest) == ["WIKI_PATH"]


@pytest.mark.parametrize(
    "environment",
    [["HERMES_DASHBOARD=1"], {"hermes_dashboard": "1"}, {"HERMES_DASHBOARD": 1}, {"WIKI_PATH": None}],
)
def test_malformed_environment_is_refused(hermes, environment):
    assert validate_manifest({**hermes, "environment": environment}) == [
        "manifest: environment must map environment variable names to strings"
    ]


@pytest.mark.parametrize("ports", [[0], ["9119"], [65536], [True], 9119])
def test_malformed_ports_are_refused(hermes, ports):
    assert validate_manifest({**hermes, "ports": ports}) == [
        "manifest: ports must be a list of TCP ports from 1 to 65535"
    ]


@pytest.mark.parametrize(
    "names", ["VOICE_TOOLS_OPENAI_KEY", ["voice_key"], ["VOICE_TOOLS_OPENAI_KEY", 3], {"VOICE_KEY": "v"}, 3]
)
def test_a_malformed_optional_env_is_refused(hermes, names):
    assert validate_manifest({**hermes, "optional_env": names}) == [
        "manifest: optional_env must be a list of environment variable names"
    ]


def test_a_name_in_both_env_lists_is_refused(hermes):
    manifest = {**hermes, "optional_env": ["VOICE_TOOLS_OPENAI_KEY", "OPENROUTER_API_KEY"]}
    assert validate_manifest(manifest) == ["manifest: optional_env names OPENROUTER_API_KEY, which env lists"]
    # A malformed env is named alone: the lists are compared only when each is one.
    assert validate_manifest({**hermes, "env": 3}) == ["manifest: env must be a list of environment variable names"]


def test_an_optional_secret_is_not_required(hermes, sample_vars):
    manifest = {**hermes, "optional_env": ["EXAMPLE_OPTIONAL_KEY"]}
    assert missing_secrets(sample_vars["box_secrets"], manifest, VALID_BOX) == []


def test_empty_environment_and_ports_are_accepted(hermes):
    assert validate_manifest({**hermes, "environment": {}, "ports": []}) == []


@pytest.mark.parametrize("image", ["docker.io/nousresearch/hermes-agent:v1", "hermes-agent@sha256:abc"])
def test_tagged_image_is_refused(hermes, image):
    assert validate_manifest({**hermes, "image": image}) == [
        "manifest: image must be a reference without a tag or digest"
    ]


def test_registry_port_is_not_a_tag(hermes):
    assert validate_manifest({**hermes, "image": "registry.example:5000/agent"}) == []


@pytest.mark.parametrize("key", MANIFEST_KEYS)
def test_each_missing_manifest_key_is_named(hermes, key):
    manifest = {k: v for k, v in hermes.items() if k != key}
    assert validate_manifest(manifest) == [f"manifest: missing key {key}"]


def test_extra_manifest_key_is_named(hermes):
    assert validate_manifest({**hermes, "pre_backup": "x"}) == ["manifest: unknown key pre_backup"]


def test_secrets_complete_is_accepted(hermes, sample_vars):
    assert missing_secrets(sample_vars["box_secrets"], hermes, VALID_BOX) == []


def test_kb_requires_its_deploy_key(hermes, sample_vars):
    secrets = sample_vars["box_secrets"]
    box = {**VALID_BOX, "kb": "git@github.com:example/example-kb.git"}
    assert missing_secrets(secrets, hermes, box) == ["secrets.sops.yaml: missing KB_DEPLOY_KEY"]
    assert missing_secrets({**secrets, "KB_DEPLOY_KEY": "v"}, hermes, box) == []


def test_missing_secret_is_named_without_values(hermes):
    secrets = {n: "s3cr3t" for n in hermes["env"] + ["RESTIC_PASSWORD"] if n != "OPENROUTER_API_KEY"}
    errors = missing_secrets(secrets, hermes, VALID_BOX)
    assert errors == [
        "secrets.sops.yaml: missing OPENROUTER_API_KEY",
        "secrets.sops.yaml: missing TAILSCALE_AUTH_KEY",
        "secrets.sops.yaml: missing R2_ACCESS_KEY_ID",
        "secrets.sops.yaml: missing R2_SECRET_ACCESS_KEY",
    ]
    assert "s3cr3t" not in " ".join(errors)


def test_restic_password_is_not_required(hermes, sample_vars):
    secrets = {k: v for k, v in sample_vars["box_secrets"].items() if k != "RESTIC_PASSWORD"}
    assert missing_secrets(secrets, hermes, VALID_BOX) == []


OTHER_RECIPIENT = "age1" + "q" * 58


def _sops_config(age):
    return {"creation_rules": [{"path_regex": "secrets\\.sops\\.yaml$", "age": age}]}


@pytest.mark.parametrize(
    "age",
    [
        f"{EXAMPLE_RECIPIENT},{OTHER_RECIPIENT}",
        f"{EXAMPLE_RECIPIENT},\n  {OTHER_RECIPIENT}",
        [EXAMPLE_RECIPIENT, OTHER_RECIPIENT],
    ],
)
def test_recipients_are_read_from_a_string_or_a_list(age):
    assert read_recipients(_sops_config(age)) == ([EXAMPLE_RECIPIENT, OTHER_RECIPIENT], [])


def test_the_first_creation_rule_is_read():
    config = _sops_config(EXAMPLE_RECIPIENT)
    config["creation_rules"].append({"age": OTHER_RECIPIENT})
    assert read_recipients(config) == ([EXAMPLE_RECIPIENT], [])


@pytest.mark.parametrize(
    "config",
    [None, {}, {"creation_rules": []}, _sops_config(""), _sops_config([]), {"creation_rules": [{"pgp": "x"}]}],
)
def test_no_recipient_is_refused(config):
    assert read_recipients(config) == ([], [".sops.yaml: the first creation rule names no age recipient"])


@pytest.mark.parametrize("bad", ["age1short", f"{EXAMPLE_RECIPIENT}\n", EXAMPLE_RECIPIENT.upper(), 3])
def test_a_bad_recipient_is_named(bad):
    keys, errors = read_recipients(_sops_config([EXAMPLE_RECIPIENT, bad]))
    assert errors == [f".sops.yaml: {bad!r} is not an age public key"]


def throwaway_keys():
    """Return the public halves of tests/keys/*.age, read from each file's `# public key:` line."""
    lines = [line for p in sorted((ROOT / "tests" / "keys").glob("*.age")) for line in p.read_text().splitlines()]
    return [line.split(": ", 1)[1] for line in lines if line.startswith("# public key: ")]


# A deployment copied from the example, its own key swapped in beside the client's throwaway one: 0004 security S4.
def test_a_copied_box_refuses_the_committed_throwaway_keys():
    keys = throwaway_keys()
    assert len(keys) == 2
    assert throwaway_recipients([OTHER_RECIPIENT, keys[0]], "example-two") == [
        f".sops.yaml: {keys[0]} is a throwaway key whose private half is in this repo; replace it with your own"
    ]
    assert len(throwaway_recipients([OTHER_RECIPIENT, *keys], "example-two")) == 2


def test_the_example_box_keeps_its_throwaway_keys():
    assert throwaway_recipients(throwaway_keys(), "example") == []
    assert throwaway_recipients([OTHER_RECIPIENT], "example-two") == []
