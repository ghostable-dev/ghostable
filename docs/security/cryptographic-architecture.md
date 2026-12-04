# Cryptographic Architecture

## Current value and access records

The Go CLI creates a project-local device identity with an Ed25519 signing key
and an X25519 grant key. It derives a device ID from the signing public key.
The private identity stays in Windows Credential Manager or a restricted local
identity file. macOS also supports reading legacy Keychain identities. A signed
public device record lives in `.ghostable/devices/`.

1. The CLI generates a random 32-byte environment key and a separate random
   32-byte wrapping key. It stores the environment key wrapped with
   XChaCha20-Poly1305 in the environment's `key.json`.
2. For each authorized device, it creates a signed grant. A fresh ephemeral
   X25519 key and the device's public encryption key establish the envelope
   secret. HKDF-SHA256 derives the envelope key, and XChaCha20-Poly1305
   encrypts the wrapping key for that device.
3. For current value records, the CLI uses HKDF-SHA256 to derive separate
   encryption and HMAC keys from the environment key, scoped to the project
   and environment. It encrypts values using XChaCha20-Poly1305 with a fresh
   nonce and authenticates the organization, project, environment, and value
   name as associated data. The value body includes a keyed HMAC-SHA256
   claim and an Ed25519 signature.
4. The CLI checks current policy, verifies the signed grant, recovers the
   wrapping key and environment key, and validates the expected fingerprint.
   Current value records also undergo signer, scope, and key-version checks
   before decryption.

Automation credentials carry scoped device identities and private keys outside
Git. Treat them as secrets throughout provisioning, execution, and revocation.
Encrypted key notes use a separate HKDF scope and associated data that binds
the note to its key. An environment-key rotation also re-encrypts these notes.

The architecture is implemented in [the security package](../../internal/security/security.go),
[identity storage](../../internal/security/identity_store.go), and
[repository access and verification](../../internal/store/repository.go).

## Requirements for evolving the format

The Go CLI owns suite selection, record verification, and migration. Desktop
should consume stable CLI output for security state and results. Desktop
entitlement verification is a separate trust boundary.

Use explicit, authenticated suite identifiers and versioned formats. The CLI
must use the project's authenticated minimum suite for live reads and writes.
It must reject unknown suites even when a record's other fields look familiar.
The suite fixes its algorithms, canonical bytes, field lengths, and signature
requirements. Domain separation and authenticated metadata must bind records
to their type and project and, where applicable, the environment, recipient,
and key epoch.

The local identity format must fit the native store's limits. Windows
Credential Manager caps the identity blob at 2,560 bytes. The proposed hybrid
public keys alone can exceed this cap, so storing the new identity as a single
JSON blob with every key expanded is unsuitable. Evaluate compact seed storage
and derivation of public keys, with native-store round trips in platform tests.
[Windows Credential Manager API](https://learn.microsoft.com/en-us/windows/win32/api/wincred/ns-wincred-credentialw).

A hybrid access-grant suite must use a published, reviewed KEM construction and
an established encryption protocol. A hybrid signature suite must verify both
components over the suite's prescribed message. Extending the classical format
with optional cryptographic fields would leave existing clients free to ignore
them. The cutover needs a storage boundary that verified old versions refuse
to use, plus enforcement where repository changes are accepted.

An authenticated migration checkpoint should bind the reviewed old state, the
new trust roots, and the new minimum suite. Preserve historical verification
against the checkpoint. Publish only a complete, verified generation with
fresh environment and wrapping keys, new grants for authorized recipients, and
values and encrypted notes re-encrypted under the new keys. Keep any generated
private key material inside the identity store. Test resuming after interruption
and recovery when local trust state and repository state advance separately.

See the [threat model](threat-model.md) for the limits of offline freshness and
the treatment of historical ciphertext and the [post-quantum assessment](post-quantum-assessment.md)
for the proposed suite and migration evidence.
