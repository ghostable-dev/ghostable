# Desktop compatibility assessment

Ship a Desktop compatibility update before enabling hybrid project writes.
The Go CLI should own secret operations, project-format enforcement, and
verification results. Desktop v1.0.6 bundles CLI v3.1.1. The installed
v3.0.2 binary was also included in the released-client compatibility matrix.

## Changes required for cutover

| Area | Compatibility requirement |
| --- | --- |
| Repository discovery | Treat the CLI's verified project status as authoritative. Account for an upgraded layout, refusal markers, mixed state, and unreadable projects. |
| Values and notes | Keep decryption and migration in the CLI. Use a CLI projection for value and note metadata to decouple Desktop from the ciphertext schema. Keep ordinary plaintext editing workflows out of migration. |
| Identities and access grants | Use CLI-provided device and grant summaries with typed verification status, scope, generation, and eligibility. Preserve role and automation distinctions. |
| Signature status | Establish a versioned activity contract. Test the current bare-array CLI history response and require explicit CLI verification before displaying a verified status. |
| Project writes | Route changes to signed state and security-relevant repository settings through CLI write guards. Cover migration from older Desktop versions alongside standalone CLI versions. |
| Automation | Preserve scoped credential issuance through the CLI. Keep token values out of discovery, logs, migration previews, and verification results. |
| Bundled CLI | Pin the first compatible stable release and test the actual packaged executable on each supported platform. Use capability negotiation alongside the minimum supported version. |
| License entitlements | Keep independent Ed25519 entitlement verification in its existing trust boundary. The secrets migration applies across license tiers. |

## Status, migration and recovery

Expose typed security status, preview, apply and resume operations. The Desktop
main process should validate the project root, CLI arguments and response.
Preload should expose a narrow bridge to these operations. The renderer needs
the project mode, compatibility blockers, affected scope, progress and safe
recovery actions. Long-running migration should report progress through a
bounded contract. After an interrupted or timed-out request, use the CLI's
transaction status to determine whether it can resume.

Use the existing CLI access and variable commands where their output meets
these requirements. For status and signature reporting, distinguish verified,
unsupported, untrusted, missing and incomplete state. Keep the verified state
with its source and avoid deriving verification from repository display data.

## Validation

A focused Desktop run passed 185 tests across 39 files. The packaged macOS ARM64
smoke test executed CLI v3.1.1. A synthetic command probe confirmed the current
CLI history shape. Add contract tests for both parser input shapes during the
bridge and verify upgraded-project refusals, process interruption, resume, and
credential redaction. Packaged Windows and Linux testing and full migration
remain qualification gates.
