## ADDED Requirements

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
