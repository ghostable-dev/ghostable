# Ghostable Threat Model

This threat model documents the current security design. It is not a
substitute for an external audit.

## Assets

- Plaintext environment values decrypted during local, CI, or deploy workflows.
- Local device identity material used for signatures and access grants.
- Environment keys and per-device access grants stored under `.ghostable/`.
- Signed policy, device, value, key metadata, suppression, and activity records.
- Repository history containing encrypted Ghostable state.

## Trust Boundaries

- The local machine holds private identities outside the repository. The CLI
  defaults to Windows Credential Manager on Windows and restrictive local
  files on macOS and Linux, with legacy Keychain reads on macOS.
- Repository boundary: `.ghostable/` records are intended to be committed and
  reviewed, but repository writers can propose policy, device, grant, and value
  changes.
- Automation boundary: `GHOSTABLE_CI_TOKEN` credentials are scoped automation
  secrets and are trusted only for their configured grants.
- Deploy-provider boundary: Forge, Vapor, Cloud, local `.env`, and process
  injection workflows receive plaintext values after Ghostable decrypts them.

## Attacker Model

Ghostable is designed to resist:

- Passive repository readers who can inspect committed `.ghostable/` files but
  do not have a valid local identity, environment key, or automation credential.
- Accidental or malicious modification of signed repository metadata, value
  records, device records, access grants, and policy records.
- Stale or revoked grants after environment key rotation when the repository
  state is reviewed and up to date.
- Non-interactive local use of protected production-like environments without a
  scoped automation credential.

Ghostable is not designed to fully resist:

- A compromised local device that can read local identity material or decrypted
  process memory.
- A compromised terminal, shell history, editor, deploy provider, CI runner, or
  local plaintext `.env` file after values are decrypted.
- Reviewers accepting malicious repository changes to policy, devices, grants,
  or encrypted records.
- Users placing secrets in plaintext metadata such as annotations, schema
  descriptions, comments, commit messages, or issue trackers.

## Entry Points

- CLI commands that write, read, inject, deploy, or review environment values.
- `.ghostable/` record changes submitted through git.
- Local identity store reads and writes.
- Automation credentials supplied through `GHOSTABLE_CI_TOKEN`.
- Provider deploy integrations that receive decrypted values.

## Controls

- Secret values are encrypted with XChaCha20-Poly1305 using keys derived with
  HKDF-SHA256 from per-environment material.
- Device identity uses Ed25519 signatures and X25519 access-grant envelopes.
- Signed records bind devices, policy, access grants, key metadata, activity,
  and value payloads to the signer.
- Production-like local-device operations require interactive OS user
  confirmation unless a scoped automation credential is used.
- Local plaintext cleanup, review scanning, validation, and hygiene commands
  help detect operational drift but do not replace code review.

## Residual Risks

- The project has not completed an external audit.
- Local plaintext can still exist during legitimate pull, run, deploy, and
  debugging workflows.
- Repository metadata is intentionally public to collaborators and can leak
  names, environments, device labels, change reasons, annotations, and timing.
  Current value records also expose plaintext byte length and a keyed tag.
  Equal tags under the same environment key epoch reveal repeated plaintext.
- Security depends on prompt revocation and key rotation after device or token
  compromise.

### Persistent repository history

A passive reader can keep copies of encrypted values, encrypted environment
keys, device public keys, and access grants from Git history, forks, or backups.
An access grant wraps the key used to unwrap the environment key. Ephemeral
X25519 protects that exchange under today's classical assumptions, but a
cryptographically relevant quantum computer could recover its shared secret
from the recorded public inputs. That would put the corresponding historical
values at risk even with XChaCha20-Poly1305 intact. This is a future threat
scenario. The current construction relies on the classical security of X25519.

Ed25519 also depends on a classical discrete-logarithm assumption. A future
ability to forge a legacy signature would weaken trust in records that have no
independently trusted historical checkpoint. Record timestamps are claims
made by the signer. A trusted checkpoint must bind the historical record bytes
or a reviewed snapshot to the migration boundary.

Key rotation can protect later values under fresh keys. Earlier copies remain
subject to the security of the original keys and grants. If a retained copy
could expose a credential that still grants access, rotate or revoke it at its
issuer and store a replacement under the new keys.

### Migration and rollback assumptions

The current policy reader checks signatures and compares policy versions with
the trusted version available to the identity. Automation credentials carry a
version at issuance and do not persist newly observed versions. A valid
signature proves who signed a snapshot under the relevant key assumptions.
Freshness requires evidence outside the checkout.

Design future migrations around a signed project security floor, an
authenticated checkpoint, and a locally persisted minimum state. A fresh
clone, reinstalled device, or ephemeral CI runner needs a trusted checkpoint
or credential provisioned through an independently trusted channel. An offline
client that sees only a stale clone and has no such anchor cannot determine
that a newer state exists. Review and enforce the accepted format on every
shared branch and workflow that can publish Ghostable state.

## Review Cadence

- Run `make security-check` before security-sensitive releases.
- Review this threat model when changing cryptographic formats, access control,
  local identity storage, CI token behavior, deploy integrations, or protected
  environment behavior.
- Revisit the model after an external audit and after any validated security
  vulnerability.
