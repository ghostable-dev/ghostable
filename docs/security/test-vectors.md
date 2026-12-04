# Security Test Vectors

The fixture file `docs/security/test-vectors.json` contains deterministic
vectors for security-sensitive compatibility checks. These vectors are public
evidence for developers reviewing the security design; they are not an
external audit.

The vectors cover:

- Canonical JSON ordering and null-field omission before signing.
- HKDF-SHA256 value-key derivation for an environment scope.
- XChaCha20-Poly1305 decryption with explicit key, nonce, plaintext, and AAD.
- Ed25519 signatures over canonical Ghostable records.
- Rejection of incorrectly sized XChaCha20-Poly1305 nonces and Ed25519
  public keys at the CLI cryptographic boundaries.

The focused unit tests load this fixture and assert that the current
implementation still matches it. If a vector changes, the pull request should
explain whether the change is intentional compatibility movement, a bug fix, or
only fixture maintenance.

Run:

```sh
go test -cover ./internal/crypto ./internal/security ./internal/userpresence
make security-check
```

The fixture intentionally exercises deterministic decrypt and verify paths.
Normal value and envelope writes still use random nonces and fresh keys.

## Format changes

Keep the existing fixtures as compatibility vectors for the classical format.
Add versioned fixtures only after the new wire format is frozen. Each new
fixture must identify the exact standard or draft revision, algorithm suite,
and independent source of the expected bytes.

- Use upstream known-answer vectors for ML-KEM and ML-DSA parameter sets.
  Use synthetic keys and plaintext for Ghostable format vectors.
- Record the canonical bytes, authenticated metadata, encapsulated key and
  ciphertext, signatures, and expected outputs for each new record type.
- Include verification failures for a missing or invalid signature component,
  unsupported versions, mismatched suite or context, and tampered records.
- Preserve a historical classical fixture at a trusted migration checkpoint.
  Test its historical verification and its rejection as current state after
  the project's security floor advances.
