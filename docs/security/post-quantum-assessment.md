# Ghostable post-quantum assessment

**Date:** 2026-12-03

**Baseline:** CLI v3.1.1 at `8283b0b7f51321a585b4e050660be6eaf2c6a891`. Desktop v1.0.6 with its bundled CLI v3.1.1.

Persistent Git history is the reason to prioritize key establishment. A future break of X25519 would let somebody holding archived public devices and grants recover an environment generation's wrapping key. A complete forward cutover renews both levels of keys, re-encrypts active values and notes, issues exclusively hybrid grants, and anchors the repository transition. For credentials that remain valuable independently of Ghostable, issuer rotation addresses the exposure of historical plaintext if a legacy grant is later decrypted.

The research supports moving ahead with a fixed hybrid suite prototype and migration rehearsal. Public results reviewed here provide no evidence of a practical break of Ghostable's cryptography or of deployed ML-KEM/ML-DSA. Use current Go for experiments. Confirm exact HPKE interoperability, signature semantics and checkpoint trust before committing a durable format.

| Review material | What it establishes |
| --- | --- |
| [Research summary](pq-research.md) | Primary-source AI cryptanalysis, government guidance, NIST standards, parameter sets and maintained Go implementations. |
| [CLI inventory and gap analysis](pq-cli-inventory.md) | Exact primitives, formats and source-level controls, including current and historical trust paths. |
| [Suite decision record](adr-hybrid-suite.md) | A single candidate suite, alternative constructions, authenticated context, and a minimum security floor. |
| [Released-client compatibility evidence](pq-release-compatibility.md) | Behavior of released binaries against synthetic newer metadata and changed layout, plus current-client handling of old records. |
| [Migration and implementation plan](pq-migration-plan.md) | Read-only preflight, identity and CI preparation, fresh keys, atomic cutover, recovery, phases and security testing. |
| [Desktop compatibility](pq-desktop.md) | Bundled CLI contracts, direct repository access, IPC, verified status reporting and independent license verification. |
| [Benchmark report](pq-benchmarks.md) | Measured primitive and legacy rotation timings and modeled Git growth and migration costs. |

## Risk decisions awaiting review

| Decision | Required evidence |
| --- | --- |
| Freeze the grant and signature formats | Interoperate with a separate implementation using pinned vectors. Settle the final HPKE profile, canonical transcript and exact suite metadata. Establish verifier limits and decide whether a detached envelope requires its own signature. |
| Bootstrap and recover project authority | Specify owner enrollment, proofs of possession, checkpoint distribution to new clones, CI-pinned trust, loss of signing authority, and forward recovery. Review protection against forks at the same epoch as well as rollback. |
| Enforce the cutover across clients and Git | Validate an isolated active layout and legacy refusal marker, plus required admission checks where Git has a shared write authority. Define the guarantee for clones offline and platforms with direct filesystem writers. |
| Fit secure identity backends | Prove compact encoding and durability on macOS, Linux, and the Windows credential blob limit. Include CI credential issuance, deployment, revocation, and log sanitation. |
| Prevent repository growth from hindering reads and review | Benchmark representative Git packs and Desktop workload limits after freezing the wire format. Check whether activity and value histories require batching or bounded presentation. |
| Establish legacy history provenance | Retain signer material from the verified archive. Distinguish valid signatures, unknown trust, and archives accepted at the checkpoint. Assess any early v0.1 layout requiring an offline import with the original trusted keys. |
| Review confidentiality and authenticity independently | HNDL applies to previously captured ciphertext. Hybrid signatures and checkpoints protect future authentication. The new symmetric record schema also needs a decision on publishing an equality-revealing HMAC. |

The narrow first implementation hardens legacy decoding at the XChaCha20-Poly1305 nonce and Ed25519 public-key length boundaries and adds negative fixture coverage. Legacy valid records retain their existing format and canonical bytes. Hybrid writing, migration activation and release work are subsequent phases.
