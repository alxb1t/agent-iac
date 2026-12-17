# pi-bootstrap Specification

## Purpose

The one hand-run step between "a Pi was flashed with Imager" and "a host exists on the tailnet": a script whoever
holds the Pi runs once from their own machine on the Pi's LAN.

## Requirements

### Requirement: The bootstrap script joins the tailnet and admits the operator
`bootstrap-pi.sh` SHALL take the operator's SSH public key as its one argument, read the Tailscale auth key from the
terminal without echoing it, run as root, and leave the Pi with `python3` and `tailscale` installed, the
`tailscaled` service enabled and up, the node joined with the given key, and the operator's key in root's
`authorized_keys`. The auth key SHALL NOT appear on any command line. The Tailscale signing key SHALL be checked
against its pinned hash before apt can trust it. It SHALL be safe to run twice.

#### Scenario: A fresh Pi
- **WHEN** the script runs on a Pi freshly flashed with Raspberry Pi OS Lite, with network
- **THEN** the Pi appears on the tailnet and the operator can `ssh root@<tailnet name>`

#### Scenario: A second run
- **WHEN** the script runs again on the same Pi
- **THEN** it changes nothing and exits zero

#### Scenario: Missing arguments
- **WHEN** the script is run without the SSH public key
- **THEN** it prints usage and exits non-zero before changing anything

#### Scenario: Not root
- **WHEN** the script is run by a user other than root
- **THEN** it says to run it with `sudo` and exits non-zero before changing anything

#### Scenario: A bad keyring download
- **WHEN** the download of Tailscale's signing key is cut short or does not match the pinned hash
- **THEN** nothing is written where apt reads keyrings, and the script exits non-zero

### Requirement: A failed package step is tried once more over IPv4
`bootstrap-pi.sh` SHALL run each `apt-get` step, `update` and `install`, once as `apt-get` runs it and, on a failure,
once more with `-o Acquire::ForceIPv4=true`. After a second failure it SHALL stop with a non-zero exit and a line
saying that the Pi cannot reach the package servers, that its network or DNS is the likely cause, and that the same
command is safe to run again. It SHALL leave no `apt.conf` file and no `Acquire::` setting on the host.

#### Scenario: A step that passes runs once
- **WHEN** `apt-get` succeeds on the first run
- **THEN** it is run once, with no `-o` option

#### Scenario: A step that fails once is tried over IPv4
- **WHEN** `apt-get` fails on the first run and succeeds on the second
- **THEN** the second run carries `-o Acquire::ForceIPv4=true`, and the script goes on

#### Scenario: A step that fails twice stops with an answer
- **WHEN** `apt-get` fails on both runs
- **THEN** the script exits non-zero, and its message says the Pi cannot reach the package servers, names the
  network or its DNS, and says the same command is safe to run again

### Requirement: The host checklist fetches the bootstrap of the collection's version
`docs/host.md` SHALL fetch `contrib/bootstrap-pi.sh` from the tag that equals the `version` of `galaxy.yml`, and its
section on the bootstrap SHALL name the network the script needs: a working DNS and IPv4 to the internet, and what
the script does when the network is missing.

#### Scenario: The tag follows the version
- **WHEN** the gate runs
- **THEN** the tag in the bootstrap's URL in `docs/host.md` is `v` followed by the `version` of `galaxy.yml`

#### Scenario: The precondition is named
- **WHEN** a holder reads the section on the bootstrap
- **THEN** it names the DNS and IPv4 the Pi needs, and says what the script does on a network that lacks them
