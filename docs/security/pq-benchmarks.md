# Cryptographic cost and repository growth

The benchmark compares v3.1.1 cryptographic code at `8283b0b7f51321a585b4e050660be6eaf2c6a891` with candidate primitives from Go 1.27.4. It uses synthetic inputs only. Results are medians of three runs on a single Go worker on an Apple M1 Ultra, macOS 27.0.1, arm64. All comparisons ran under the same Go version.

## Access envelopes

The current envelope benchmarks call Ghostable's `EncryptForDevice`, `DecryptEnvelope` and `VerifyEnvelope`. The HPKE runs use public Go APIs, a fresh sender or recipient context for each operation, a 32-byte DEK, 128 bytes of synthetic associated data, and HKDF-SHA256. The HPKE measurements exclude signature and JSON work. The legacy seal measurement includes one Ed25519 signature and envelope field construction. Grant creation and verification also use a separate outer signature. [CLI source](https://github.com/ghostable-dev/ghostable/blob/8283b0b7f51321a585b4e050660be6eaf2c6a891/internal/security/security.go#L311-L450), [Go HPKE](https://pkg.go.dev/crypto/hpke@go1.27.4), [PQ HPKE draft and vectors](https://datatracker.ietf.org/doc/html/draft-ietf-hpke-pq-05#appendix-A.5).

| Operation | Legacy envelope | X-Wing HPKE with ChaCha20-Poly1305 | X-Wing HPKE with AES-256-GCM | ML-KEM-1024/P-384 HPKE with ChaCha20-Poly1305 |
| --- | ---: | ---: | ---: | ---: |
| Seal, µs | 120.52 | 115.74 | 121.37 | 514.23 |
| Open, µs | 77.33 | 93.93 | 91.91 | 454.05 |
| Verify signature and open, µs | 122.13 | | | |
| Generate recipient key, µs | | 83.25 | 83.29 | 174.84 |
| Restore recipient key from seed, µs | | 78.77 | 78.11 | 170.21 |
| Recipient public key, raw bytes | 32 | 1,216 | 1,216 | 1,665 |
| Ephemeral public key or encapsulation, raw bytes | 32 | 1,120 | 1,120 | 1,665 |
| Encrypted 32-byte DEK, raw bytes | 48 | 48 | 48 | 48 |

Go's HPKE KEM serialized private seed was 32 bytes for both candidates. X-Wing with ChaCha20-Poly1305 allocated 8,560 B/op for seal and 5,472 B/op for open. X-Wing's encapsulation alone grows from 44 to 1,496 base64 characters relative to a legacy 32-byte ephemeral key. A v2 envelope can carry a recipient key ID and authenticate it in context, which avoids repeating a 1,216-byte public key in every grant.

The measured cost of the 1024/P-384 option was approximately 4.4× for seal and 4.8× for open relative to X-Wing with the same AEAD. This compares two complete KEM choices on this host, including the change of classical curve. It does not isolate the cost of increasing ML-KEM's parameter set.

## Signatures

The test uses 512-byte messages, randomized ML-DSA signing and already parsed public keys. It measures components independently. Approximate composite operation cost is the sum of the Ed25519 and ML-DSA calls, plus a SHA-512 prehash (0.505 µs in this run) and framing. The actual composite binding, parsing, policy checks and cross-implementation validation require separate tests. [Go ML-DSA](https://pkg.go.dev/crypto/mldsa@go1.27.4), [RFC 10073](https://www.rfc-editor.org/rfc/rfc10073.html).

| Algorithm | Key generation, µs | Sign, µs | Verify, µs | Public key, raw bytes | Signature, raw bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ed25519 | | 21.22 | 43.34 | 32 | 64 |
| ML-DSA-44 | 117.27 | 273.96 | 75.10 | 1,312 | 2,420 |
| ML-DSA-65 | 184.94 | 442.98 | 116.45 | 1,952 | 3,309 |
| ML-DSA-87 | 248.75 | 502.36 | 185.20 | 2,592 | 4,627 |

The Ed25519/ML-DSA-65 profile adds about 443 µs for each existing signature replaced with a composite signature, or about 116 µs of additional verification time with warm keys. A fixed 3,373-byte composite signature occupies 4,500 base64 characters, an increase of 4,412 over Ed25519. The Ed25519/ML-DSA-44 profile would add 3,224 characters. For 10,000 unique signed value revisions, those differences alone account for roughly 42.1 MiB and 30.7 MiB respectively before Git compression. ML-DSA-87's raw measurements inform future options. The RFC 10073 ML-DSA-87 profiles use other classical components.

## Synthetic Git history

The model builds three fresh, local repositories with seven commits apiece. Each starts with 1,000 values and 50 devices and grants for one environment. Five commits each change 100 distinct values. The final commit replaces the environment key, all values, and all grants. The migration case also updates device keys in that final commit. The script models one signature per value or device and two signatures per grant, matching the current inner and outer signature count. A single authenticated v2 grant would cut the projected growth. The fixture uses pseudorandom encoded fields of measured lengths and abbreviated JSON, excluding policy, notes, and activity. Synthetic commit dates are fixed, background Git maintenance is disabled, and all cases receive the same one-thread repack. Two independent runs of the final harness produced identical sizes.

| Scenario | Final tracked JSON | Pack payload for seven commits |
| --- | ---: | ---: |
| Legacy throughout | 560,759 B | 1,106,319 B |
| Hybrid in final commit | 5,913,059 B | 5,178,403 B |
| Hybrid throughout | 5,913,059 B | 10,572,507 B |

This migration scenario added about 3.88 MiB of Git pack payload over the entirely legacy case. Number of revisions, grant counts, signature count and inline versus detached metadata affect the result. Measure final record schemas with real repository structure and update churn before selecting storage targets.

## Migration CPU estimate

The benchmark reciphers synthetic 64-byte values using the existing CLI's key rotation, grant creation, value decrypt, value encrypt and signing functions, then marshals the replacement key, grants and secret bodies. It starts with the previously loaded environment key and omits signature validation of original data, filesystem writes, locking, policy publication, Git, CI credential transfer, activity and encrypted note processing.

| Environment | Measured legacy crypto and JSON | Projected new crypto and JSON |
| --- | ---: | ---: |
| 100 values, 10 grants | 8.68 ms | 57–62 ms |
| 1,000 values, 50 grants | 77.09 ms | 542–565 ms |

The estimate adds 0.443 ms per new ML-DSA-65 signature to the measured legacy work and assumes one or two signatures per grant. It approximates the existing wrapping, Ed25519 and JSON workload and omits candidate-specific overhead. Verifying the candidate signatures adds about 0.160 ms each with cached keys. These are CPU sizing estimates. End-to-end migration requires the frozen format and transaction, then measurement of cold and warm verification, filesystem synchronization, Git packaging, peak memory, interrupted recovery, and large and slow systems before a release gate can be set.

## Reproduction

The benchmark harness is available as [test-only Go source](benchmark-fixtures/pq_benchmark_test.go.txt) and a [synthetic Git model](benchmark-fixtures/git_growth.py). Run these commands from a disposable checkout of the audited revision, with the benchmark fixtures copied into its documentation directory. The measured tools were Go 1.27.4, Python 3.13.0 and Git 2.54.0.

```sh
cp docs/security/benchmark-fixtures/pq_benchmark_test.go.txt internal/security/pq_benchmark_test.go
GOTOOLCHAIN=go1.27.4 go test ./internal/security -run '^$' -bench '^BenchmarkPQ' -benchtime=200ms -count=3 -cpu=1 -benchmem
python3 docs/security/benchmark-fixtures/git_growth.py
```
