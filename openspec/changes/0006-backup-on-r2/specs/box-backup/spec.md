## MODIFIED Requirements

### Requirement: Nightly backup by archive, encrypt, upload
At 04:00 host time the box SHALL run the manifest's `backup` command in the running container, encrypt the archive
to the recipients of `.sops.yaml` with `age` into a file in the box user's folder for the box on the host's disk, and
upload that file to the bucket named in `box.yaml` as `<name>-<UTC timestamp>.zip.age`. The agent SHALL keep running.
No unencrypted copy of the archive SHALL be written outside the state volume. The copy inside the volume and the
encrypted file SHALL both be removed when the script exits, whether the backup succeeded or failed. A failed backup
SHALL leave an error in the system log and exit non-zero; a failed encryption and a failed upload SHALL each be named
in it. A run started while another is running SHALL fail the same way and SHALL leave the other run's files alone.

#### Scenario: The nightly archive lands
- **WHEN** the cron line fires
- **THEN** the bucket holds a new `<name>-<timestamp>.zip.age`, and the service was never stopped
- **AND** no archive file of the run is left on the box

#### Scenario: An unreachable bucket fails loudly
- **WHEN** the bucket is unreachable at 04:00
- **THEN** the script exits non-zero, the upload's failure is logged, and the agent keeps running
- **AND** no archive file of the run is left on the box

#### Scenario: A failed encryption uploads nothing
- **WHEN** `age` fails
- **THEN** the script exits non-zero, the encryption's failure is logged, and nothing is uploaded

#### Scenario: A second run does not disturb the first
- **WHEN** `make backup` is run while another backup is running
- **THEN** it exits non-zero and logs it, and the first run's files are untouched

#### Scenario: The box cannot read its own archive
- **WHEN** someone holding the box's files tries to decrypt an archive
- **THEN** they cannot: the box holds only the recipients' public keys
